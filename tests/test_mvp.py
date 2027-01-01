"""Suite de tests automatisés — MVP Menara Préfa Global (CGNC v2, SQLite, RBAC, Imports, Exports)."""
from __future__ import annotations

import asyncio
import os
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException, Response
from starlette.requests import Request

from backend.copilot import answer_copilot
from backend.db import UPLOADS_DIR, get_conn, hash_password, init_db
from backend.engine import BASE_H13S, BASE_PILOTES, YEARS, compute_13s, compute_60m
from backend.exporters import export_cgnc_csv, export_loi6921_csv, export_pack_conseil_html, export_simpl_tva_csv
from backend.importers import parse_csv_balance, parse_pdf_file, parse_xlsx_file
from backend.main import (
    CopilotReq,
    DailyPatchReq,
    MappingCreateReq,
    RecuUpsertReq,
    RoleSwitchReq,
    ScenarioCloneReq,
    ScenarioPatchReq,
    app,
    clone_scenario,
    copilot_chat,
    get_workspace,
    patch_active_scenario,
    patch_daily,
    require_write,
    reset_active_scenario,
    switch_role,
    sync_bundled_excel,
    toggle_schedule,
    upsert_recu,
)


class TestMenaraPrefaMVP(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self._db_path = Path(self._tmpdir.name) / "test_menara.db"
        os.environ["MENARA_DB_PATH"] = str(self._db_path)
        init_db()
        with get_conn() as conn:
            self.daf = dict(conn.execute("SELECT id, email, full_name, role, must_change_password FROM users WHERE role='DAF'").fetchone())
            self.cac = dict(conn.execute("SELECT id, email, full_name, role, must_change_password FROM users WHERE role='LECTURE'").fetchone())

    def tearDown(self) -> None:
        os.environ.pop("MENARA_DB_PATH", None)
        self._tmpdir.cleanup()

    def test_engine_balance_and_tfr_invariants(self) -> None:
        for overrides in ({}, {"dso": 85, "a61211": 28.0}, {"dio": 42, "dpo": 35, "growth": 10.0}):
            model = compute_60m({**BASE_PILOTES, **overrides})
            for yr in YEARS:
                t = model[str(yr)]["totals"]
                self.assertAlmostEqual(t["eqCheck"], 0.0, places=4, msg=f"Actif != Passif en {yr}")
                self.assertAlmostEqual(t["tfrCheck"], 0.0, places=4, msg=f"FR-BFG != TN en {yr}")

    def test_13s_rollforward_and_stress_combined(self) -> None:
        model = compute_60m(BASE_PILOTES)
        daily = {"awb_matin": 31400000.0, "bcp_matin": 22800000.0}
        ref = compute_13s(model, daily, BASE_H13S, "ref")
        comb = compute_13s(model, daily, BASE_H13S, "comb")
        self.assertAlmostEqual(ref["rfMaxErr"], 0.0, places=4)
        self.assertAlmostEqual(comb["rfMaxErr"], 0.0, places=4)
        self.assertLess(comb["lowCash"], ref["lowCash"])
        self.assertGreater(comb["maxBesoin"], 0.0)

    def test_real_excel_cgnc_v2_parser(self) -> None:
        excel_path = UPLOADS_DIR / "Modele-Marocain-CGNC-v2.xlsx"
        self.assertTrue(excel_path.exists(), "Modele-Marocain-CGNC-v2.xlsx manquant")
        parsed = parse_xlsx_file(excel_path.read_bytes())
        self.assertEqual(parsed["sheet_count"], 30)
        self.assertGreater(parsed["formula_count"], 10000)
        self.assertIn("a61211", parsed["extracted_pilotes"])
        self.assertAlmostEqual(parsed["extracted_pilotes"]["a61211"], 25.2, places=1)

    def test_csv_balance_and_pdf_parsers(self) -> None:
        csv_data = (
            "Compte;Libelle;Debit;Credit\n"
            "712100;Ventes prefa;0;651200000\n"
            "61211;Ciment et granulats;164102400;0\n"
            "3456;TVA recup immos;12000000;0\n"
            "514110;Banque AWB;475097600;0\n"
        ).encode("utf-8")
        res = parse_csv_balance(csv_data, {"3456": "34551"})
        self.assertTrue(res["balanced"])
        self.assertEqual(res["status"], "IMPORT VALIDE")
        self.assertEqual(res["convention"], "Cumul depuis ouverture")
        self.assertEqual(res["mapped_count"], 1)

        pdf_bytes = b"%PDF-1.4\n1 0 obj<< /Type /Page >>endobj\nLiasse Fiscale Bilan CPC 2025 AWB\n%%EOF"
        pdf_res = parse_pdf_file(pdf_bytes)
        self.assertEqual(pdf_res["pages"], 1)
        self.assertIn("Bilan", pdf_res["keywords"])

    def test_persistence_rbac_and_audit_trail(self) -> None:
        # RBAC: LECTURE must be rejected on write
        with self.assertRaises(HTTPException) as ctx:
            require_write(self.cac)
        self.assertEqual(ctx.exception.status_code, 403)

        # DAF mutates pilot & clones scenario
        ws = patch_active_scenario(ScenarioPatchReq(pilotes={"a61211": 28.0, "dso": 85}), stress_id="ref", user=self.daf)
        self.assertAlmostEqual(ws["active_scenario"]["pilotes"]["a61211"], 28.0)
        self.assertEqual(round(ws["model"]["2026"]["ratios"]["ccc"]), 72)

        ws_cloned = clone_scenario(ScenarioCloneReq(name="Forecast T2"), stress_id="ref", user=self.daf)
        self.assertEqual(ws_cloned["active_scenario"]["name"], "Forecast T2")
        self.assertTrue(any(s["name"] == "Forecast T2" for s in ws_cloned["scenarios"]))

        # Pointing Loi 69-21 decrements open count 4 -> 3 and persists
        ws_toggled = toggle_schedule(1, user=self.daf)
        open69 = sum(1 for w in ws_toggled["week_schedule"] if w["is_loi69"] and not w["is_paid"])
        self.assertEqual(open69, 3)

        # Upsert SIMPL-TVA recu persists
        ws_recu = upsert_recu(RecuUpsertReq(module="tva", year=2026, period_index=5, amount_mad=5400000), user=self.daf)
        self.assertEqual(ws_recu["recu"]["tva"][5], 5400000)

        # Sync bundled Excel & Copilot & Reset
        ws_sync = sync_bundled_excel(user=self.daf)
        self.assertEqual(ws_sync["import_report"]["sheet_count"], 30)
        cop = copilot_chat(CopilotReq(question="Impact ciment +2%"), user=self.daf)
        self.assertIn("61211", cop["reply"])

        ws_reset = reset_active_scenario(stress_id="ref", user=self.daf)
        self.assertEqual(ws_reset["active_scenario"]["slug"], "central")
        self.assertGreaterEqual(len(ws_reset["audit_logs"]), 5)

    def test_exporters(self) -> None:
        ws = get_workspace(stress_id="ref", user=self.daf)
        c1 = export_cgnc_csv(ws["model"], "Central")
        c2 = export_simpl_tva_csv(ws["model"], ws["recu"]["tva"])
        c3 = export_loi6921_csv(ws["week_schedule"])
        comb = compute_13s(ws["model"], ws["daily"], ws["active_scenario"]["h13s"], "comb")
        h = export_pack_conseil_html(ws["model"], ws["plan13_ref"], comb, "Central")
        self.assertIn("Chiffre d'affaires HT", c1)
        self.assertIn("SIMPL-TVA", c2)
        self.assertIn("Ciments du Sud SA", c3)
        self.assertIn("Menara Holding", h)

    def test_monthly_closes_alerts_and_enriched_pack_conseil(self) -> None:
        from backend.main import CloseLockReq, lock_month, unlock_month

        with get_conn() as conn:
            compta = dict(conn.execute("SELECT id, email, full_name, role FROM users WHERE role='COMPTABLE'").fetchone())

        ws0 = get_workspace(stress_id="ref", user=self.daf)
        self.assertEqual(len(ws0["monthly_closes"]), 12)
        self.assertEqual(sum(1 for c in ws0["monthly_closes"] if c["status"] == "CLOSED"), 5)
        self.assertEqual(len(ws0["morning_alerts"]), 3)

        # Verrouiller Juin 2026 (index 5) avec un commentaire DAF
        ws_locked = lock_month(2026, 5, CloseLockReq(comment="Test Juin — rapprochement OK"), user=self.daf)
        self.assertEqual(ws_locked["monthly_closes"][5]["status"], "CLOSED")
        june_ebe_before = ws_locked["model"]["2026"]["months"][5]["ebe"]
        july_ebe_before = ws_locked["model"]["2026"]["months"][6]["ebe"]

        # Muter le pilote ciment : Juin reste gelé, Juillet bouge, équilibres = 0
        ws_mut = patch_active_scenario(ScenarioPatchReq(pilotes={"a61211": 30.0}), stress_id="ref", user=self.daf)
        self.assertAlmostEqual(ws_mut["model"]["2026"]["months"][5]["ebe"], june_ebe_before, places=4)
        self.assertNotAlmostEqual(ws_mut["model"]["2026"]["months"][6]["ebe"], july_ebe_before, places=2)
        self.assertAlmostEqual(ws_mut["model"]["2026"]["totals"]["eqCheck"], 0.0, places=4)
        self.assertAlmostEqual(ws_mut["model"]["2026"]["totals"]["tfrCheck"], 0.0, places=4)

        # Tentative Reçu TVA sur Juin clôturé -> HTTP 409
        with self.assertRaises(HTTPException) as ctx409:
            upsert_recu(RecuUpsertReq(module="tva", year=2026, period_index=5, amount_mad=5000000), user=self.daf)
        self.assertEqual(ctx409.exception.status_code, 409)

        # Tentative réouverture par un non-DAF -> HTTP 403
        with self.assertRaises(HTTPException) as ctx403:
            unlock_month(2026, 5, user=compta)
        self.assertEqual(ctx403.exception.status_code, 403)

        # Pack Conseil enrichi avec ratios sélectionnés + Base 100 + commentaire clôture
        comb = compute_13s(ws_mut["model"], ws_mut["daily"], ws_mut["active_scenario"]["h13s"], "comb")
        html = export_pack_conseil_html(
            ws_mut["model"],
            ws_mut["plan13_ref"],
            comb,
            "Central",
            selected_ratios=["dso", "ccc", "levier"],
            compare_mode="base100",
            scenario_ratios=ws_mut["scenario_ratios"],
            monthly_closes=ws_mut["monthly_closes"],
            morning_alerts=ws_mut["morning_alerts"],
            selected_year=2026,
        )
        self.assertIn("<svg", html)
        self.assertIn("Cycle Conversion Cash", html)
        self.assertIn("Formule CGNC", html)
        self.assertIn("Test Juin — rapprochement OK", html)

        # Réouverture par le DAF -> OPEN
        ws_reopen = unlock_month(2026, 5, user=self.daf)
        self.assertEqual(ws_reopen["monthly_closes"][5]["status"], "OPEN")

    def _make_req(self, cookie_token: str | None = None) -> Request:
        headers = []
        if cookie_token:
            headers.append((b"cookie", f"menara_session={cookie_token}".encode("latin-1")))
        return Request({"type": "http", "method": "GET", "path": "/", "headers": headers})

    def test_auth_required_login_change_password_and_logout(self) -> None:
        from backend.main import (
            ChangePasswordReq,
            CreateUserReq,
            LoginReq,
            change_password,
            create_user,
            download_sqlite_backup,
            get_current_user,
            login,
            logout,
            require_daf,
        )

        # Sans authentification : get_current_user -> 401
        with self.assertRaises(HTTPException) as ctx_no_auth:
            get_current_user(self._make_req(), x_auth_token=None)
        self.assertEqual(ctx_no_auth.exception.status_code, 401)

        # Mauvais mot de passe -> 401
        with self.assertRaises(HTTPException) as ctx_bad:
            login(LoginReq(email="elhassani.tariq@gmail.com", password="wrong"), Response())
        self.assertEqual(ctx_bad.exception.status_code, 401)

        # Connexion DAF avec email personnel -> cookie HttpOnly + must_change_password=True
        resp = Response()
        body = login(LoginReq(email="elhassani.tariq@gmail.com", password="Menara2026!"), resp)
        self.assertEqual(body["user"]["role"], "DAF")
        self.assertTrue(body["user"]["must_change_password"])
        self.assertIn("menara_session=", resp.headers.get("set-cookie", ""))
        self.assertIn("HttpOnly", resp.headers.get("set-cookie", ""))
        token = body["token"]

        # Authentification via cookie HttpOnly
        authed_user = get_current_user(self._make_req(cookie_token=token), x_auth_token=None)
        self.assertEqual(authed_user["email"], "elhassani.tariq@gmail.com")
        ws = get_workspace(stress_id="ref", user=authed_user)
        self.assertEqual(len(ws["test_kit"]), 4)

        # Changement de mot de passe -> must_change_password=False
        cp = change_password(
            ChangePasswordReq(current_password="Menara2026!", new_password="NewSecurePassword2027!"),
            user=authed_user,
        )
        self.assertFalse(cp["user"]["must_change_password"])

        # Ancien mot de passe refusé
        with self.assertRaises(HTTPException) as ctx_old:
            login(LoginReq(email="elhassani.tariq@gmail.com", password="Menara2026!"), Response())
        self.assertEqual(ctx_old.exception.status_code, 401)

        # Création d'un compte via DAF
        cu = create_user(
            CreateUserReq(email="nouveau@menaraprefa.ma", full_name="Test Lecteur", role="LECTURE", password="TempPass2026!"),
            user=authed_user,
        )
        self.assertTrue(any(u["email"] == "nouveau@menaraprefa.ma" for u in cu["users"]))

        # Logout invalide la session
        lo_resp = Response()
        logout(self._make_req(cookie_token=token), lo_resp, x_auth_token=None)
        with self.assertRaises(HTTPException) as ctx_after:
            get_current_user(self._make_req(cookie_token=token), x_auth_token=token)
        self.assertEqual(ctx_after.exception.status_code, 401)

        # RBAC non-DAF -> 403 sur require_daf (backups/download, reset-demo, switch-role)
        with get_conn() as conn:
            compta = dict(conn.execute("SELECT id, email, full_name, role, must_change_password FROM users WHERE role='COMPTABLE'").fetchone())
        with self.assertRaises(HTTPException) as ctx_403:
            require_daf(compta)
        self.assertEqual(ctx_403.exception.status_code, 403)
        # DAF peut télécharger la base SQLite
        dl = download_sqlite_backup(user=authed_user)
        self.assertTrue(dl.body.startswith(b"SQLite format 3"))

    def test_guided_import_wizard_and_test_kit(self) -> None:
        from backend.main import CommitImportReq, download_test_kit_file, import_commit, import_preview

        generated_csv = UPLOADS_DIR / "Balance_Generale_MenaraPrefa_2025R.csv"
        staging_dir = UPLOADS_DIR / "_staging"
        try:
            # 1) Balance 2025R réaliste : équilibrée (0 DH) + 3 comptes ERP non mappés
            pv25 = asyncio.run(import_preview(file=None, test_kit_id="balance_2025_realiste", fiscal_year="2025", user=self.daf))
            parsed25 = pv25["parsed"]
            self.assertTrue(parsed25["balanced"])
            self.assertAlmostEqual(parsed25["balance_diff"], 0.0, places=2)
            self.assertAlmostEqual(parsed25["cgnc_summary"]["ca_ht"], 651_200_000.0, places=1)
            self.assertAlmostEqual(parsed25["cgnc_summary"]["achats_612"], 222_700_000.0, places=1)
            unmapped_codes = {u["raw_account"] for u in parsed25["unmapped_accounts"]}
            self.assertEqual(unmapped_codes, {"612900", "345600", "441800"})

            # Commit avec validation des 3 mappings -> snapshot auto + lignes en base
            new_mappings = [
                MappingCreateReq(internal_code=u["raw_account"], label=u["label"], official_cgnc=u["suggested_cgnc"], audit_note=u["reason"])
                for u in parsed25["unmapped_accounts"]
            ]
            cm25 = import_commit(
                CommitImportReq(
                    preview_id=pv25["preview_id"],
                    fiscal_year="2025",
                    apply_pilotes=True,
                    new_mappings=new_mappings,
                    allow_unbalanced=False,
                ),
                user=self.daf,
            )
            self.assertGreater(cm25["tb_count"], 40)
            self.assertEqual(cm25["import_report"]["new_mappings_saved"], 3)
            self.assertIsNotNone(cm25.get("auto_snapshot"))
            self.assertTrue(any(m["internal_code"] == "612900" and m["official_cgnc"] == "61219" for m in cm25["mappings"]))

            # 2) Balance 2024R réaliste : équilibrée, CA 604.6 MDH
            pv24 = asyncio.run(import_preview(file=None, test_kit_id="balance_2024_realiste", fiscal_year="2024", user=self.daf))
            self.assertTrue(pv24["parsed"]["balanced"])
            self.assertAlmostEqual(pv24["parsed"]["cgnc_summary"]["ca_ht"], 604_600_000.0, places=1)

            # 3) Balance anomalie déséquilibrée -> bloquée HTTP 422
            pv_bad = asyncio.run(import_preview(file=None, test_kit_id="balance_anomalie_test", fiscal_year="2026", user=self.daf))
            self.assertFalse(pv_bad["parsed"]["balanced"])
            self.assertAlmostEqual(pv_bad["parsed"]["balance_diff"], 1_250_000.0, places=1)
            with self.assertRaises(HTTPException) as ctx_422:
                import_commit(
                    CommitImportReq(preview_id=pv_bad["preview_id"], fiscal_year="2026", allow_unbalanced=False),
                    user=self.daf,
                )
            self.assertEqual(ctx_422.exception.status_code, 422)

            # 4) Liasse fiscale 2025 PDF valide
            pv_pdf = asyncio.run(import_preview(file=None, test_kit_id="liasse_fiscale_2025_pdf", fiscal_year="2025", user=self.daf))
            self.assertIn("Liasse", pv_pdf["parsed"]["keywords"])

            # Téléchargement direct Kit Test
            dl = download_test_kit_file("balance_2025_realiste", user=self.daf)
            self.assertIn("Balance_Generale_MenaraPrefa_2025R.csv", dl.headers.get("content-disposition", ""))
        finally:
            generated_csv.unlink(missing_ok=True)
            if staging_dir.exists():
                shutil.rmtree(staging_dir, ignore_errors=True)

    def test_sqlite_backup_and_restore(self) -> None:
        from backend.main import (
            ChangePasswordReq,
            LoginReq,
            SnapshotCreateReq,
            change_password,
            create_snapshot_endpoint,
            download_sqlite_backup,
            get_current_user,
            login,
            reset_demo_endpoint,
            restore_snapshot_endpoint,
        )

        body = login(LoginReq(email="elhassani.tariq@gmail.com", password="Menara2026!"), Response())
        tok = body["token"]
        user = body["user"]

        # État 1 : pilote a61211 = 29.0
        patch_active_scenario(ScenarioPatchReq(pilotes={"a61211": 29.0}), stress_id="ref", user=user)

        # Snapshot manuel
        sn = create_snapshot_endpoint(SnapshotCreateReq(name="Avant test ciment", reason="Manuel"), user=user)
        snap_id = sn["snapshot"]["id"]

        # État 2 : pilote a61211 = 35.0 + changement de mot de passe
        ws2 = patch_active_scenario(ScenarioPatchReq(pilotes={"a61211": 35.0}), stress_id="ref", user=user)
        self.assertAlmostEqual(ws2["active_scenario"]["pilotes"]["a61211"], 35.0)
        change_password(
            ChangePasswordReq(current_password="Menara2026!", new_password="KeptPassword2027!"),
            user=user,
        )

        # Téléchargement binaire SQLite valide
        dl = download_sqlite_backup(user=user)
        self.assertTrue(dl.body.startswith(b"SQLite format 3"))

        # Restauration : pilote revient à 29.0, session active ET mot de passe changés préservés
        rest = restore_snapshot_endpoint(snap_id, self._make_req(cookie_token=tok), x_auth_token=tok, user=user)
        self.assertAlmostEqual(rest["active_scenario"]["pilotes"]["a61211"], 29.0)
        self.assertTrue(any(s["id"] == snap_id for s in rest["snapshots"]))
        me_after = get_current_user(self._make_req(cookie_token=tok), x_auth_token=None)
        self.assertFalse(me_after["must_change_password"])

        # Reset démo : snapshot auto créé, rétention stricte 1 seul fallback (ancien purgé du disque)
        from backend.db import get_snapshots_dir

        rst = reset_demo_endpoint(self._make_req(cookie_token=tok), x_auth_token=tok, user=me_after)
        self.assertAlmostEqual(rst["active_scenario"]["pilotes"]["a61211"], BASE_PILOTES["a61211"])
        self.assertEqual(len(rst["snapshots"]), 1)
        self.assertEqual(len(list(get_snapshots_dir().glob("*.db"))), 1)
        self.assertEqual(rst["max_snapshots"], 1)
        self.assertIsNotNone(login(LoginReq(email="elhassani.tariq@gmail.com", password="KeptPassword2027!"), Response())["token"])

    def test_legacy_db_migration_to_tariq_email(self) -> None:
        from backend.main import LoginReq, get_current_user, login

        legacy_dir = tempfile.TemporaryDirectory()
        try:
            legacy_db = Path(legacy_dir.name) / "legacy.db"
            conn = sqlite3.connect(str(legacy_db))
            conn.executescript(
                """
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE sessions (
                    token TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    expires_at TEXT NOT NULL
                );
                """
            )
            conn.execute(
                "INSERT INTO users(email, full_name, role, password_hash, created_at) VALUES (?,?,?,?,?)",
                ("daf@menaraprefa.ma", "M. Tazi", "DAF", hash_password("menara2026"), "2026-01-01T00:00:00Z"),
            )
            conn.execute(
                "INSERT INTO sessions(token, user_id, expires_at) VALUES ('old_tok', 1, '2099-01-01T00:00:00Z')"
            )
            conn.commit()
            conn.close()

            os.environ["MENARA_DB_PATH"] = str(legacy_db)
            init_db()

            # Ancien token révoqué
            with self.assertRaises(HTTPException) as ctx:
                get_current_user(self._make_req(), x_auth_token="old_tok")
            self.assertEqual(ctx.exception.status_code, 401)
            # Nouvel email DAF migré avec Menara2026! et must_change_password=True
            res = login(LoginReq(email="elhassani.tariq@gmail.com", password="Menara2026!"), Response())
            self.assertTrue(res["user"]["must_change_password"])
            self.assertEqual(res["user"]["full_name"], "Tariq El Hassani")
        finally:
            os.environ["MENARA_DB_PATH"] = str(self._db_path)
            legacy_dir.cleanup()

    def test_copilot_rbac_daf_only_and_encrypted_settings(self) -> None:
        from backend.db import decrypt_secret, resolve_gemini_api_key
        from backend.main import (
            CopilotSettingsReq,
            get_copilot_settings_endpoint,
            require_daf,
            reset_demo_endpoint,
            update_copilot_settings_endpoint,
        )

        # Non-DAF bloqué avec HTTP 403 par la dépendance FastAPI require_daf
        with get_conn() as conn:
            compta = dict(conn.execute("SELECT id, email, full_name, role, must_change_password FROM users WHERE role='COMPTABLE'").fetchone())
        with self.assertRaises(HTTPException) as ctx_compta:
            require_daf(compta)
        self.assertEqual(ctx_compta.exception.status_code, 403)
        with self.assertRaises(HTTPException) as ctx_cac:
            require_daf(self.cac)
        self.assertEqual(ctx_cac.exception.status_code, 403)

        # DAF sauvegarde une clé API Gemini -> chiffrée en SQLite (jamais en clair)
        plain_key = "AIzaSyTestSecretKey_1234567890"
        saved = update_copilot_settings_endpoint(
            CopilotSettingsReq(model="gemini-3.8-flash", daily_limit=40, api_key=plain_key),
            user=self.daf,
        )["settings"]
        self.assertTrue(saved["has_api_key"])
        self.assertEqual(saved["model"], "gemini-3.8-flash")
        self.assertEqual(saved["key_source"], "ui")
        self.assertEqual(saved["daily_limit"], 40)
        self.assertNotIn(plain_key, saved["key_masked"])

        # Migration automatique des anciens IDs Gemini 2.0 / 2.5 -> Gemini 3.x
        migrated_20 = update_copilot_settings_endpoint(
            CopilotSettingsReq(model="gemini-2.0-flash", daily_limit=40),
            user=self.daf,
        )["settings"]
        self.assertEqual(migrated_20["model"], "gemini-3.8-flash")
        migrated_25 = update_copilot_settings_endpoint(
            CopilotSettingsReq(model="gemini-2.5-flash", daily_limit=40),
            user=self.daf,
        )["settings"]
        self.assertEqual(migrated_25["model"], "gemini-3.5-flash-lite")

        with get_conn() as conn:
            raw_enc = conn.execute("SELECT api_key_enc FROM copilot_settings WHERE id = 1").fetchone()["api_key_enc"]
            self.assertTrue(raw_enc.startswith("v1:"))
            self.assertNotIn(plain_key, raw_enc)
            self.assertEqual(decrypt_secret(raw_enc), plain_key)
            key_resolved, src = resolve_gemini_api_key(conn)
            self.assertEqual(key_resolved, plain_key)
            self.assertEqual(src, "ui")

        # Reset démo préserve la clé API Gemini chiffrée du DAF
        reset_demo_endpoint(self._make_req(), x_auth_token=None, user=self.daf)
        after_reset = get_copilot_settings_endpoint(user=self.daf)["settings"]
        self.assertTrue(after_reset["has_api_key"])
        self.assertEqual(after_reset["daily_limit"], 40)

        # Suppression de la clé
        cleared = update_copilot_settings_endpoint(
            CopilotSettingsReq(model="gemini-3.8-flash", daily_limit=40, clear_key=True),
            user=self.daf,
        )["settings"]
        self.assertFalse(cleared["has_api_key"])

    def test_copilot_zero_leak_anonymized_context(self) -> None:
        import json as _json
        from backend.copilot import build_anonymized_context

        ws = get_workspace(stress_id="ref", user=self.daf)
        ctx = build_anonymized_context(ws, active_context="treso")
        ctx_str = _json.dumps(ctx, ensure_ascii=False).lower()

        # Agrégats attendus présents
        self.assertIn("annual_2024_2028", ctx)
        self.assertIn("fiscal_2026", ctx)
        self.assertEqual(ctx["fiscal_2026"]["open_loi69_count"], 4)
        # Zéro fuite : aucun nom de tiers, ICE, banque individuelle ni e-mail
        for forbidden in ("ciments du sud", "transhaouz", "sgtm", "acier maghreb", "001548291000042", "elhassani.tariq", "attijariwafa", "bcp", "awb"):
            self.assertNotIn(forbidden, ctx_str, f"Fuite détectée dans le contexte anonymisé : {forbidden}")

    def test_copilot_mocked_gemini_tool_calling_and_action_apply(self) -> None:
        from unittest.mock import patch
        from backend.db import create_copilot_thread
        from backend.main import (
            CopilotApplyActionReq,
            CopilotSettingsReq,
            apply_copilot_action,
            list_copilot_threads_endpoint,
            update_copilot_settings_endpoint,
        )

        update_copilot_settings_endpoint(
            CopilotSettingsReq(model="gemini-3.8-flash", daily_limit=50, api_key="AIzaSyMockKey_0000000001"),
            user=self.daf,
        )

        # Simuler 2 tours Gemini 3.8 : tour 1 appelle simulate_what_if + propose_action (avec id), tour 2 inclut un bloc thought + synthèse Markdown
        responses = [
            {
                "usageMetadata": {"promptTokenCount": 120, "candidatesTokenCount": 40},
                "candidates": [{
                    "content": {
                        "parts": [
                            {"functionCall": {"id": "call_sim_1", "name": "simulate_what_if", "args": {"pilotes_overrides": {"dso": 82}, "stress_id": "ref"}}},
                            {
                                "functionCall": {
                                    "id": "call_act_2",
                                    "name": "propose_action",
                                    "args": {
                                        "action_type": "update_pilotes",
                                        "title": "Tester DSO 82 jours",
                                        "rationale": "Mesure de prudence sur le cycle BFR.",
                                        "payload": {"pilotes": {"dso": 82}},
                                    },
                                }
                            },
                        ]
                    }
                }],
            },
            {
                "usageMetadata": {"promptTokenCount": 210, "candidatesTokenCount": 65},
                "candidates": [{
                    "content": {
                        "parts": [
                            {"thought": True, "text": "INTERNAL_THOUGHT_DO_NOT_LEAK"},
                            {"text": "Simulation exacte terminée : cliquez sur **Appliquer** ci-dessous pour passer le DSO à **82 j**."},
                        ]
                    }
                }],
            },
        ]

        captured_bodies = []

        def fake_gemini(api_key, model, body, timeout=30):
            captured_bodies.append(body)
            return responses[len(captured_bodies) - 1]

        with patch("backend.copilot._call_gemini_rest", side_effect=fake_gemini) as mock_call:
            res = copilot_chat(CopilotReq(question="Simule un DSO à 82 jours et propose la modification", context_tag="treso"), user=self.daf)
            self.assertEqual(mock_call.call_count, 2)
            # Vérifie Gemini 3.x config (thinkingConfig, pas de temperature dépréciée)
            gen_cfg = captured_bodies[0]["generationConfig"]
            self.assertNotIn("temperature", gen_cfg)
            self.assertEqual(gen_cfg["thinkingConfig"]["thinkingLevel"], "medium")
            # Vérifie que les functionResponse renvoient exactement les id des functionCall
            fr_parts = captured_bodies[1]["contents"][-1]["parts"]
            self.assertEqual(fr_parts[0]["functionResponse"]["id"], "call_sim_1")
            self.assertEqual(fr_parts[1]["functionResponse"]["id"], "call_act_2")
            # Vérifie que le bloc de réflexion interne n'est pas exposé
            self.assertNotIn("INTERNAL_THOUGHT_DO_NOT_LEAK", res["reply"])
            self.assertEqual(res["mode"], "gemini")
            self.assertEqual(res["model"], "gemini-3.8-flash")
            self.assertEqual(len(res["simulations"]), 1)
            self.assertEqual(len(res["proposed_actions"]), 1)
            self.assertIsNotNone(res["proposed_actions"][0]["impact_preview"])
            self.assertEqual(res["usage"]["input_tokens"], 330)
            self.assertEqual(res["settings"]["usage_today"]["requests"], 1)

        # Appliquer l'action confirmée par le DAF -> DSO persisté à 82 + tracé dans audit_logs
        ws_after = apply_copilot_action(
            CopilotApplyActionReq(
                action_type="update_pilotes",
                title="Tester DSO 82 jours",
                payload={"pilotes": {"dso": 82}},
            ),
            stress_id="ref",
            user=self.daf,
        )
        self.assertEqual(ws_after["active_scenario"]["pilotes"]["dso"], 82.0)
        self.assertTrue(any(a["action"] == "COPILOT_APPLY_ACTION" for a in ws_after["audit_logs"]))

        # Vérification purge bornée <= 5 fils
        with get_conn() as conn:
            for i in range(6):
                create_copilot_thread(conn, self.daf["id"], f"Fil test {i}")
        threads = list_copilot_threads_endpoint(user=self.daf)["threads"]
        self.assertEqual(len(threads), 5)

    def test_copilot_offline_fallback_and_daily_quota(self) -> None:
        from backend.db import record_copilot_usage
        from backend.main import CopilotSettingsReq, update_copilot_settings_endpoint

        # 1) Sans clé -> mode offline propre
        res_off = copilot_chat(CopilotReq(question="Impact ciment +2%"), user=self.daf)
        self.assertEqual(res_off["mode"], "offline")
        self.assertIn("61211", res_off["reply"])

        # 2) Avec clé mais plafond journalier atteint (1/1) -> bascule offline sans appeler Gemini
        update_copilot_settings_endpoint(
            CopilotSettingsReq(model="gemini-3.8-flash", daily_limit=1, api_key="AIzaSyQuotaTest_999999"),
            user=self.daf,
        )
        with get_conn() as conn:
            record_copilot_usage(conn, 50, 20)
        res_quota = copilot_chat(CopilotReq(question="Seuil IS 100 MDH"), user=self.daf)
        self.assertEqual(res_quota["mode"], "offline")
        self.assertIn("plafond journalier atteint", res_quota["reply"])

    def test_copilot_automatic_failover_on_503_and_no_failover_on_401(self) -> None:
        from unittest.mock import patch
        from backend.copilot import GeminiAPIError, test_gemini_connection
        from backend.main import CopilotSettingsReq, get_copilot_settings_endpoint, update_copilot_settings_endpoint

        update_copilot_settings_endpoint(
            CopilotSettingsReq(model="gemini-3.8-flash", daily_limit=50, api_key="AIzaSyFailoverTest_123456"),
            user=self.daf,
        )

        # 1) 503 sur 3.8 (2 tentatives) + 503 sur 3.6 -> succès sur gemini-3.5-flash-lite
        calls_503: list[str] = []

        def fake_503_then_lite(api_key, model, body, timeout=30):
            calls_503.append(model)
            if model in ("gemini-3.8-flash", "gemini-3.6-flash"):
                raise GeminiAPIError("Erreur API Gemini (503) : high demand", status_code=503)
            return {
                "usageMetadata": {"promptTokenCount": 50, "candidatesTokenCount": 20},
                "candidates": [{"content": {"parts": [{"text": "Réponse OK via repli auto 3.5-flash-lite."}]}}],
            }

        with patch("backend.copilot.time.sleep"), patch("backend.copilot._call_gemini_rest", side_effect=fake_503_then_lite):
            res = copilot_chat(CopilotReq(question="Synthèse rapide 2026P"), user=self.daf)

        self.assertEqual(calls_503, ["gemini-3.8-flash", "gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"])
        self.assertEqual(res["mode"], "gemini")
        self.assertEqual(res["model"], "gemini-3.5-flash-lite")
        self.assertEqual(res["requested_model"], "gemini-3.8-flash")
        self.assertTrue(res["failover_used"])
        self.assertEqual(res["message"]["meta"]["requested_model"], "gemini-3.8-flash")
        self.assertTrue(res["message"]["meta"]["failover_used"])
        self.assertEqual(res["settings"]["usage_today"]["requests"], 1)
        # La préférence enregistrée en base reste intacte (gemini-3.8-flash)
        saved_after = get_copilot_settings_endpoint(user=self.daf)["settings"]
        self.assertEqual(saved_after["model"], "gemini-3.8-flash")

        # 2) Erreur 401 -> aucun retry ni repli sur les autres modèles
        calls_401: list[str] = []

        def fake_401(api_key, model, body, timeout=30):
            calls_401.append(model)
            raise GeminiAPIError("Erreur API Gemini (401) : invalid key", status_code=401)

        with patch("backend.copilot.time.sleep"), patch("backend.copilot._call_gemini_rest", side_effect=fake_401):
            res_401 = copilot_chat(CopilotReq(question="Bonjour"), user=self.daf)

        self.assertEqual(calls_401, ["gemini-3.8-flash"])
        self.assertEqual(res_401["mode"], "offline")
        self.assertFalse(res_401["failover_used"])
        # Toujours 1 seule requête réussie comptabilisée
        self.assertEqual(res_401["settings"]["usage_today"]["requests"], 1)

        # 3) test_gemini_connection avec 503 sur 3.8 puis OK sur 3.6
        calls_test: list[str] = []

        def fake_test_failover(api_key, model, body, timeout=20):
            calls_test.append(model)
            if model == "gemini-3.8-flash":
                raise GeminiAPIError("Erreur API Gemini (503) : high demand", status_code=503)
            return {"candidates": [{"content": {"parts": [{"text": "OK"}]}}]}

        with patch("backend.copilot.time.sleep"), patch("backend.copilot._call_gemini_rest", side_effect=fake_test_failover):
            t_res = test_gemini_connection("AIzaSyFailoverTest_123456", model="gemini-3.8-flash")

        self.assertEqual(calls_test, ["gemini-3.8-flash", "gemini-3.8-flash", "gemini-3.6-flash"])
        self.assertTrue(t_res["ok"])
        self.assertEqual(t_res["model"], "gemini-3.6-flash")
        self.assertEqual(t_res["requested_model"], "gemini-3.8-flash")
        self.assertTrue(t_res["failover_used"])
        self.assertIn("repli auto", t_res["message"])

    def test_copilot_local_llm_detection_ssrf_tools_and_privacy(self) -> None:
        from unittest.mock import patch
        from backend.copilot import LocalLLMError, build_anonymized_context, validate_local_base_url
        from backend.db import decrypt_secret, resolve_local_api_key
        from backend.main import (
            CopilotLocalDetectReq,
            CopilotSettingsReq,
            CopilotTestReq,
            detect_copilot_local_models_endpoint,
            require_daf,
            reset_demo_endpoint,
            test_copilot_settings_endpoint,
            update_copilot_settings_endpoint,
        )

        # 1) Anti-SSRF : bloque public / metadata / identifiants, autorise Tailscale & LAN
        for bad_url in (
            "https://evil.example.com",
            "http://8.8.8.8:11434",
            "http://169.254.169.254/latest/meta-data",
            "http://user:pass@100.80.12.34:11434",
            "ftp://100.80.12.34:11434",
        ):
            with self.assertRaises(ValueError, msg=f"SSRF non bloquée : {bad_url}"):
                validate_local_base_url(bad_url)
        for good_url in (
            "http://100.80.12.34:11434",
            "http://macbook.tail1234.ts.net:11434",
            "http://192.168.1.20:1234",
            "http://localhost:11434",
        ):
            self.assertTrue(validate_local_base_url(good_url).startswith("http"))

        # Rejet HTTP 400 sur /api/copilot/local/models si URL publique
        with self.assertRaises(HTTPException) as ctx_ssrf:
            detect_copilot_local_models_endpoint(
                CopilotLocalDetectReq(local_base_url="http://8.8.8.8:11434"),
                user=self.daf,
            )
        self.assertEqual(ctx_ssrf.exception.status_code, 400)

        # RBAC non-DAF -> 403
        with self.assertRaises(HTTPException) as ctx_cac:
            require_daf(self.cac)
        self.assertEqual(ctx_cac.exception.status_code, 403)

        # 2) Détection universelle : Ollama natif (/api/tags) puis fallback OpenAI (/v1/models)
        with patch(
            "backend.copilot._http_get_json",
            return_value={
                "models": [
                    {"name": "qwen3.5:9b", "size": int(6.5 * 1024 ** 3), "details": {"parameter_size": "9B", "family": "qwen3"}},
                    {"name": "ministral-3:14b", "size": int(9.5 * 1024 ** 3), "details": {"parameter_size": "14B", "family": "mistral"}},
                ]
            },
        ):
            det_ollama = detect_copilot_local_models_endpoint(
                CopilotLocalDetectReq(local_base_url="http://100.80.12.34:11434"),
                user=self.daf,
            )
        self.assertTrue(det_ollama["ok"])
        self.assertEqual(det_ollama["runtime"], "ollama")
        self.assertEqual(len(det_ollama["models"]), 2)
        by_id = {m["id"]: m for m in det_ollama["models"]}
        self.assertEqual(by_id["qwen3.5:9b"]["size_gb"], 6.5)

        def fake_get_lmstudio(url, local_api_key="", timeout=8):
            if url.endswith("/api/tags"):
                raise RuntimeError("404 not found")
            return {"data": [{"id": "qwen3.5-9b-mlx", "owned_by": "lmstudio"}]}

        with patch("backend.copilot._http_get_json", side_effect=fake_get_lmstudio):
            det_lms = detect_copilot_local_models_endpoint(
                CopilotLocalDetectReq(local_base_url="http://100.80.12.34:1234"),
                user=self.daf,
            )
        self.assertEqual(det_lms["runtime"], "openai-compatible")
        self.assertEqual(det_lms["models"][0]["id"], "qwen3.5-9b-mlx")

        # 3) Persistance chiffrée du jeton Bearer local & conservation après reset_demo
        secret_tok = "lm-local-secret-token-9876"
        saved = update_copilot_settings_endpoint(
            CopilotSettingsReq(
                provider="local",
                local_base_url="http://100.80.12.34:11434",
                local_model="qwen3.5:9b",
                local_api_key=secret_tok,
                local_private_context=True,
                api_key="AIzaSyCloudKeyKept_00000",
            ),
            user=self.daf,
        )["settings"]
        self.assertEqual(saved["provider"], "local")
        self.assertTrue(saved["has_local_config"])
        self.assertTrue(saved["has_local_api_key"])
        self.assertTrue(saved["local_private_context"])
        self.assertNotIn(secret_tok, saved["local_key_masked"])

        with get_conn() as conn:
            raw_local_enc = conn.execute("SELECT local_api_key_enc FROM copilot_settings WHERE id = 1").fetchone()["local_api_key_enc"]
            self.assertTrue(raw_local_enc.startswith("v1:"))
            self.assertEqual(decrypt_secret(raw_local_enc), secret_tok)
            resolved_tok, src = resolve_local_api_key(conn)
            self.assertEqual(resolved_tok, secret_tok)
            self.assertEqual(src, "ui")

        reset_demo_endpoint(self._make_req(), x_auth_token=None, user=self.daf)
        with get_conn() as conn:
            self.assertEqual(resolve_local_api_key(conn)[0], secret_tok)

        # 4) Tool calling OpenAI + <think> stripping + Mode Privé Local (ne consomme PAS le quota Gemini)
        captured_payloads = []
        tool_responses = [
            {
                "usage": {"prompt_tokens": 100, "completion_tokens": 30},
                "choices": [{
                    "message": {
                        "role": "assistant",
                        "content": "",
                        "tool_calls": [{
                            "id": "call_local_1",
                            "type": "function",
                            "function": {"name": "simulate_what_if", "arguments": '{"pilotes_overrides":{"dso":75},"stress_id":"ref"}'},
                        }],
                    }
                }],
            },
            {
                "usage": {"prompt_tokens": 180, "completion_tokens": 45},
                "choices": [{
                    "message": {
                        "role": "assistant",
                        "content": "<think>INTERNAL_LOCAL_THOUGHT</think>\nSimulation locale terminée : DSO à **75 j**.",
                    }
                }],
            },
        ]

        def fake_local_chat(base_url, payload, local_api_key="", timeout=95):
            captured_payloads.append(payload)
            return tool_responses[len(captured_payloads) - 1]

        with patch("backend.copilot._call_local_openai_chat", side_effect=fake_local_chat):
            res_loc = copilot_chat(CopilotReq(question="Simule DSO 75j et rappelle les factures Loi 69-21"), user=self.daf)

        self.assertEqual(res_loc["mode"], "local")
        self.assertEqual(res_loc["provider"], "local")
        self.assertEqual(res_loc["privacy_mode"], "private_local")
        self.assertFalse(res_loc["tools_unsupported"])
        self.assertEqual(len(res_loc["simulations"]), 1)
        self.assertNotIn("INTERNAL_LOCAL_THOUGHT", res_loc["reply"])
        # Mode Privé Local inclut bien les tiers/banques dans le system prompt local
        sys_txt = captured_payloads[0]["messages"][0]["content"]
        self.assertIn("private_local_details", sys_txt)
        self.assertIn("attijariwafa_bank", sys_txt)
        # Quota quotidien Gemini NON consommé par un appel local
        self.assertEqual(res_loc["settings"]["usage_today"]["requests"], 0)

        # 5) Repli gracieux si un modèle local ne supporte pas les outils
        no_tools_calls = []

        def fake_no_tools(base_url, payload, local_api_key="", timeout=95):
            no_tools_calls.append("tools" in payload)
            if "tools" in payload:
                raise LocalLLMError("HTTP 400: model does not support tools", status_code=400, raw_message="model does not support tools")
            return {"choices": [{"message": {"content": "Réponse texte sans outils."}}]}

        with patch("backend.copilot._call_local_openai_chat", side_effect=fake_no_tools):
            res_nt = copilot_chat(CopilotReq(question="Synthèse"), user=self.daf)
        self.assertEqual(no_tools_calls, [True, False])
        self.assertEqual(res_nt["mode"], "local")
        self.assertTrue(res_nt["tools_unsupported"])

        # 6) Mac éteint / injoignable -> bascule offline uniquement (JAMAIS vers Gemini Cloud)
        with patch("backend.copilot._call_local_openai_chat", side_effect=LocalLLMError("Connection refused", status_code=None)), \
             patch("backend.copilot._call_gemini_rest") as mock_gemini_cloud:
            res_down = copilot_chat(CopilotReq(question="Impact ciment +2%"), user=self.daf)
        mock_gemini_cloud.assert_not_called()
        self.assertEqual(res_down["mode"], "offline")
        self.assertIn("aucun envoi cloud", res_down["reply"])

        # 7) Test connexion locale + isolation stricte au retour sur Gemini Cloud
        with patch("backend.copilot._call_local_openai_chat", return_value={"choices": [{"message": {"content": "<think>x</think>OK"}}]}):
            t_loc = test_copilot_settings_endpoint(
                CopilotTestReq(provider="local", local_base_url="http://100.80.12.34:11434", local_model="qwen3.5:9b"),
                user=self.daf,
            )
        self.assertTrue(t_loc["ok"])
        self.assertEqual(t_loc["provider"], "local")
        self.assertIn("OK", t_loc["message"])

        # Retour sur Gemini -> contexte strictement anonymisé sans private_local_details
        ws = get_workspace(stress_id="ref", user=self.daf)
        self.assertNotIn("private_local_details", build_anonymized_context(ws))

    def test_copilot_ollama_pull_and_local_cloud_sorting(self) -> None:
        import io
        import time as _time
        from unittest.mock import patch
        from backend.main import (
            CopilotLocalDetectReq,
            CopilotLocalPullReq,
            detect_copilot_local_models_endpoint,
            pull_copilot_local_model_endpoint,
            pull_copilot_local_status_endpoint,
        )

        # 1) Tri automatique : modèles 100 % locaux en tête, modèles :cloud ensuite
        with patch(
            "backend.copilot._http_get_json",
            return_value={
                "models": [
                    {"name": "kimi-k3:cloud", "size": 0},
                    {"name": "gemma4:31b-cloud", "size": 0},
                    {"name": "qwen3.5:9b", "size": int(6.5 * 1024 ** 3)},
                ]
            },
        ):
            det = detect_copilot_local_models_endpoint(
                CopilotLocalDetectReq(local_base_url="http://100.82.80.22:11434"),
                user=self.daf,
            )
        self.assertEqual(det["local_count"], 1)
        self.assertEqual(det["cloud_count"], 2)
        self.assertEqual(det["models"][0]["id"], "qwen3.5:9b")
        self.assertFalse(det["models"][0]["is_cloud"])
        self.assertTrue(det["models"][1]["is_cloud"])

        # 2) Anti-SSRF & validation nom de modèle sur /api/copilot/local/pull
        with self.assertRaises(HTTPException) as ctx_bad_url:
            pull_copilot_local_model_endpoint(
                CopilotLocalPullReq(local_base_url="https://evil.example.com", model="qwen3.5:9b"),
                user=self.daf,
            )
        self.assertEqual(ctx_bad_url.exception.status_code, 400)
        with self.assertRaises(HTTPException) as ctx_bad_name:
            pull_copilot_local_model_endpoint(
                CopilotLocalPullReq(local_base_url="http://100.82.80.22:11434", model="; rm -rf /"),
                user=self.daf,
            )
        self.assertEqual(ctx_bad_name.exception.status_code, 400)

        # 3) Pull asynchrone NDJSON -> progression jusqu'à 100% / success
        ndjson = b"\n".join([
            b'{"status":"pulling manifest"}',
            b'{"status":"pulling layer","total":1000,"completed":500}',
            b'{"status":"success","total":1000,"completed":1000}',
        ]) + b"\n"

        class _FakeStream(io.BytesIO):
            def __enter__(self):
                return self
            def __exit__(self, *args):
                self.close()

        with patch("backend.copilot._open_ollama_pull_stream", return_value=_FakeStream(ndjson)):
            st0 = pull_copilot_local_model_endpoint(
                CopilotLocalPullReq(local_base_url="http://100.82.80.22:11434", model="qwen3.5:9b"),
                user=self.daf,
            )
            self.assertIn(st0["status"], ("running", "success"))
            for _ in range(30):
                st = pull_copilot_local_status_endpoint(user=self.daf)
                if st["status"] == "success":
                    break
                _time.sleep(0.05)
        self.assertEqual(st["status"], "success")
        self.assertEqual(st["percent"], 100)
        self.assertEqual(st["model"], "qwen3.5:9b")

    def test_banks_import_dedup_assisted_reconciliation_and_rbac(self) -> None:
        """PR #4 : Import relevés AWB (CSV) & BCP (MT940 + OFX), dédup, rapprochement S1/Loi 69-21, position matinale & RBAC."""
        import asyncio
        from fastapi import HTTPException
        from backend.banks import parse_bank_statement
        from backend.main import (
            BankBulkReconcileReq,
            BankReconcileReq,
            apply_bank_morning_position_api,
            delete_bank_statement_api,
            import_bank_statement_api,
            reconcile_bank_bulk_api,
            reconcile_bank_tx_api,
            require_treasury_write,
        )

        # 1) RBAC : COMPTABLE et LECTURE bloqués en écriture bancaire (403) ; DAF et TRESORIER autorisés
        for role_u in ({"role": "COMPTABLE", "full_name": "H. Berrada"}, {"role": "LECTURE", "full_name": "Cabinet CAC"}):
            with self.assertRaises(HTTPException) as ctx:
                require_treasury_write(role_u)
            self.assertEqual(ctx.exception.status_code, 403)
        tres = {"id": 2, "email": "tresorerie@menaraprefa.ma", "full_name": "S. Benali", "role": "TRESORIER"}
        self.assertEqual(require_treasury_write(tres)["role"], "TRESORIER")

        # 2) Import Kit Test AWB (CSV : 5 lignes dont 1 doublon interne -> 4 importées, 1 doublon)
        r_awb = asyncio.run(import_bank_statement_api(file=None, test_kit_id="awb_s1_csv", bank="AUTO", user=tres))
        self.assertEqual(r_awb["bank"], "AWB")
        self.assertEqual(r_awb["format"], "CSV")
        self.assertEqual(r_awb["imported_count"], 4)
        self.assertEqual(r_awb["duplicate_count"], 1)
        self.assertAlmostEqual(r_awb["closing_balance"], 29505150.0, places=2)

        # Re-import identique -> 0 nouvelles écritures, 5 doublons ignorés
        r_awb_dup = asyncio.run(import_bank_statement_api(file=None, test_kit_id="awb_s1_csv", bank="AUTO", user=tres))
        self.assertEqual(r_awb_dup["imported_count"], 0)
        self.assertEqual(r_awb_dup["duplicate_count"], 5)

        # 3) Import Kit Test BCP (SWIFT MT940 -> 3 écritures, solde 20 066 800 DH)
        r_bcp = asyncio.run(import_bank_statement_api(file=None, test_kit_id="bcp_s1_mt940", bank="AUTO", user=self.daf))
        self.assertEqual(r_bcp["bank"], "BCP")
        self.assertEqual(r_bcp["format"], "MT940")
        self.assertEqual(r_bcp["imported_count"], 3)
        self.assertAlmostEqual(r_bcp["closing_balance"], 20066800.0, places=2)

        # 4) Parser OFX unitaire
        ofx_sample = b"<OFX><STMTTRN><DTPOSTED>20261224<TRNAMT>-12500.50<FITID>OFX-1<NAME>FRAIS BCP</STMTTRN><LEDGERBAL><BALAMT>20054299.50</LEDGERBAL></OFX>"
        parsed_ofx = parse_bank_statement("releve_bcp.ofx", ofx_sample)
        self.assertEqual(parsed_ofx["format"], "OFX")
        self.assertEqual(parsed_ofx["bank"], "BCP")
        self.assertEqual(len(parsed_ofx["transactions"]), 1)
        self.assertEqual(parsed_ofx["transactions"][0]["direction"], "OUT")

        # 5) Suggestions assistées >= 90 % : 5 écritures (Ciments, DGI TVA, SGTM, Acier Maghreb, TransHaouz)
        ws = r_bcp["workspace"]
        suggs = ws["bank_match_suggestions"]
        high_conf = [v for v in suggs.values() if v["score"] >= 90]
        self.assertGreaterEqual(len(high_conf), 5)

        # 6) Validation en masse >= 90 % -> solde les factures Loi 69-21 dans week_schedule
        bulk_res = reconcile_bank_bulk_api(BankBulkReconcileReq(min_score=90), user=self.daf)
        self.assertGreaterEqual(bulk_res["matched_count"], 5)
        ws2 = bulk_res["workspace"]
        unpaid_loi69 = [w for w in ws2["week_schedule"] if w["is_loi69"] and not w["is_paid"]]
        # Seul Carrières de l'Atlas reste non payé sur les 4 initiales
        self.assertEqual(len(unpaid_loi69), 1)
        self.assertIn("Carrières", unpaid_loi69[0]["tiers"])

        # 7) Ignorer les frais bancaires non rapprochés puis vérifier délier
        unmatched = [t for t in ws2["bank_transactions"] if t["status"] == "UNMATCHED"]
        self.assertGreaterEqual(len(unmatched), 2)
        ws3 = reconcile_bank_tx_api(BankReconcileReq(transaction_id=unmatched[0]["id"], action="ignore"), user=self.daf)
        self.assertEqual(ws3["bank_13s_actuals"]["ignored_count"], 1)

        # 8) Synchronisation position matinale AWB & BCP depuis les derniers relevés
        pos_res = apply_bank_morning_position_api(user=tres)
        self.assertAlmostEqual(pos_res["workspace"]["daily"]["awb_matin"], 29505150.0, places=2)
        self.assertAlmostEqual(pos_res["workspace"]["daily"]["bcp_matin"], 20066800.0, places=2)

        # 9) Suppression d'un relevé dupliqué vide
        ws4 = delete_bank_statement_api(r_awb_dup["statement_id"], user=self.daf)
        self.assertEqual(len(ws4["bank_statements"]), 2)

    def test_executive_exports_xlsx_formulas_and_pptx_8_slides(self) -> None:
        """PR #5 : Exports exécutifs .xlsx (7 onglets + formules dynamiques) et .pptx (8 slides + synthèse DAF)."""
        import io
        from openpyxl import load_workbook
        from pptx import Presentation
        from backend.main import (
            ConseilPptxReq,
            download_cgnc_xlsx,
            download_conseil_pptx_get,
            download_conseil_pptx_post,
            draft_conseil_summary_api,
        )

        # 1) Classeur Excel CGNC (.xlsx) -> 7 onglets et vraies formules (=SUM, =CPC!..., =Bilan!...)
        res_x = download_cgnc_xlsx(stress_id="ref", user=self.daf)
        self.assertEqual(res_x.status_code, 200)
        self.assertTrue(res_x.body.startswith(b"PK\x03\x04"))
        wb = load_workbook(io.BytesIO(res_x.body), data_only=False)
        self.assertEqual(
            wb.sheetnames,
            ["Synthèse", "CPC", "Bilan", "ESG & TFR", "Trésorerie 13S", "Ratios", "Postes à Suivre"],
        )
        self.assertEqual(wb["Synthèse"]["C4"].value, "=CPC!D4")
        self.assertEqual(wb["CPC"]["G4"].value, "=SUM(B4:F4)")
        self.assertEqual(wb["CPC"]["B7"].value, "=B4-B5-B6")
        self.assertEqual(wb["Bilan"]["B8"].value, "=SUM(B4:B7)")
        self.assertEqual(wb["ESG & TFR"]["B6"].value, "=B4-B5")
        self.assertEqual(wb["Ratios"]["B12"].value, "=B9+B10-B11")
        self.assertEqual(wb["Postes à Suivre"]["B16"].value, "=SUM(B4:B15)")

        # 2) Synthèse exécutive DAF (déterministe hors-ligne sans clé)
        draft = draft_conseil_summary_api(stress_id="ref", user=self.daf)
        self.assertIn("2026P", draft["summary"])
        self.assertEqual(draft["source"], "deterministe")

        # 3) Présentation Conseil (.pptx) GET et POST avec synthèse personnalisée -> exactement 8 slides
        res_p_get = download_conseil_pptx_get(stress_id="ref", user=self.daf)
        self.assertEqual(res_p_get.status_code, 200)
        self.assertTrue(res_p_get.body.startswith(b"PK\x03\x04"))
        prs_get = Presentation(io.BytesIO(res_p_get.body))
        self.assertEqual(len(prs_get.slides), 8)

        custom_note = "• Priorité Q1 : sécuriser 25 MDH d'escompte LCN AWB.\n• Solder 100 % des factures Loi 69-21."
        res_p_post = download_conseil_pptx_post(
            ConseilPptxReq(executive_summary=custom_note, stress_id="comb"),
            user=self.daf,
        )
        self.assertEqual(res_p_post.status_code, 200)
        prs_post = Presentation(io.BytesIO(res_p_post.body))
        self.assertEqual(len(prs_post.slides), 8)
        slide8_text = "\n".join(
            shp.text for shp in prs_post.slides[7].shapes if getattr(shp, "has_text_frame", False)
        )
        self.assertIn("25 MDH d'escompte LCN AWB", slide8_text)

    def test_document_vault_hybrid_ocr_quota_apply_recu_and_zip(self) -> None:
        """PR #6 : Coffre documentaire, extraction PDF TVA/CNSS/IS, validation 1-clic Reçus, quota 150 Mo et export ZIP."""
        import asyncio
        import io
        import zipfile
        from unittest.mock import patch
        from fastapi import HTTPException
        from backend.main import (
            apply_vault_to_recu_api,
            delete_vault_doc_api,
            download_vault_doc_api,
            export_vault_zip_api,
            upload_vault_document_api,
        )

        # 1) Upload Kit Test Quittance SIMPL-TVA Juin 2026 (index mois 5, 5 420 000 MAD)
        r_tva = asyncio.run(
            upload_vault_document_api(file=None, test_kit_id="quittance_tva_jun26", pole="AUTO", use_ai=False, user=self.daf)
        )
        self.assertEqual(r_tva["extracted"]["pole"], "TVA")
        self.assertAlmostEqual(r_tva["extracted"]["amount_mad"], 5420000.0, places=2)
        self.assertEqual(r_tva["extracted"]["ice"], "001524891000012")
        self.assertEqual(r_tva["extracted"]["target_recu_module"], "tva")
        self.assertEqual(r_tva["extracted"]["target_period_index"], 5)

        # 2) Validation 1-clic vers Reçus TVA Juin 2026
        ws_after_tva = apply_vault_to_recu_api(r_tva["doc_id"], user=self.daf)
        self.assertAlmostEqual(ws_after_tva["recu"]["tva"][5], 5420000.0, places=2)
        doc_row = next(d for d in ws_after_tva["vault_documents"] if d["id"] == r_tva["doc_id"])
        self.assertEqual(doc_row["status"], "VALIDE")
        self.assertEqual(doc_row["applied_module"], "tva")

        # 3) Upload Kit Test CNSS & IS + validation 1-clic IS T3 (index 2)
        r_cnss = asyncio.run(
            upload_vault_document_api(file=None, test_kit_id="bordereau_cnss_jun26", pole="AUTO", use_ai=False, user=self.daf)
        )
        self.assertEqual(r_cnss["extracted"]["pole"], "CNSS")
        self.assertAlmostEqual(r_cnss["extracted"]["amount_mad"], 4360000.0, places=2)

        r_is = asyncio.run(
            upload_vault_document_api(file=None, test_kit_id="acompte_is_t3_26", pole="AUTO", use_ai=False, user=self.daf)
        )
        self.assertEqual(r_is["extracted"]["pole"], "IS")
        self.assertEqual(r_is["extracted"]["target_period_index"], 2)
        ws_after_is = apply_vault_to_recu_api(r_is["doc_id"], user=self.daf)
        self.assertAlmostEqual(ws_after_is["recu"]["is"][2], 7250000.0, places=2)

        # 4) Téléchargement PDF unitaire et export archive ZIP structurée
        dl = download_vault_doc_api(r_tva["doc_id"], user=self.daf)
        self.assertEqual(dl.status_code, 200)
        self.assertTrue(dl.body.startswith(b"%PDF-1.4"))

        zres = export_vault_zip_api(user=self.daf)
        self.assertEqual(zres.status_code, 200)
        with zipfile.ZipFile(io.BytesIO(zres.body), "r") as zf:
            names = zf.namelist()
            self.assertEqual(len(names), 3)
            self.assertTrue(any("2026/TVA/Quittance_SIMPL_TVA_Juin2026.pdf" in n for n in names))

        # 5) Quota dépassé -> HTTP 413
        with patch("backend.main.VAULT_QUOTA_BYTES", 500):
            with self.assertRaises(HTTPException) as ctx_q:
                asyncio.run(
                    upload_vault_document_api(file=None, test_kit_id="quittance_tva_jun26", pole="AUTO", use_ai=False, user=self.daf)
                )
            self.assertEqual(ctx_q.exception.status_code, 413)

        # 6) Suppression sélective (DAF) libère le fichier et la ligne SQLite
        ws_del = delete_vault_doc_api(r_cnss["doc_id"], user=self.daf)
        self.assertEqual(len(ws_del["vault_documents"]), 2)

    def test_erp_webhook_x_erp_key_aged_dso_dpo_and_precast_analytics(self) -> None:
        """PR #7 : Connecteur ERP (X-ERP-Key, révocation), webhook /api/erp/ingest, DSO/DPO réels et 4 familles béton."""
        import asyncio
        from fastapi import HTTPException
        from backend.main import (
            ErpIngestReq,
            ErpKeyCreateReq,
            create_erp_key_api,
            erp_import_file_api,
            erp_webhook_ingest_api,
            revoke_erp_key_api,
        )

        # 1) Webhook sans X-ERP-Key ou clé invalide -> 401
        for bad_key in (None, "", "mp_erp_invalide"):
            with self.assertRaises(HTTPException) as ctx:
                erp_webhook_ingest_api(ErpIngestReq(aged_balances=[]), x_erp_key=bad_key)
            self.assertEqual(ctx.exception.status_code, 401)

        # 2) Génération d'une clé X-ERP-Key par le DAF
        created = create_erp_key_api(ErpKeyCreateReq(label="ERP Marrakech Sage"), user=self.daf)
        raw_key = created["api_key"]
        self.assertTrue(raw_key.startswith("mp_erp_"))
        self.assertEqual(len(created["workspace"]["erp_keys"]), 1)

        # 3) Ingestion webhook ERP authentifiée via X-ERP-Key (balance âgée + 4 familles béton)
        ing = erp_webhook_ingest_api(
            ErpIngestReq(
                source="Sage X3 Menara",
                aged_balances=[
                    {"side": "AR", "tiers": "SGTM", "ice": "001521004000018", "bucket_0_30": 40000000, "bucket_31_60": 20000000, "bucket_61_90": 10000000, "bucket_90_plus": 5000000},
                    {"side": "AP", "tiers": "Ciments du Sud", "ice": "001548291000042", "bucket_0_30": 35000000, "bucket_31_60": 15000000, "bucket_61_90": 5000000, "bucket_90_plus": 0},
                ],
                analytics_families=[
                    {"family": "Poutrelles / Hourdis", "ca_budget": 265000000, "ca_reel": 280000000, "cout_budget": 175000000, "cout_reel": 182000000},
                ],
            ),
            x_erp_key=raw_key,
        )
        self.assertEqual(ing["status"], "ok")
        self.assertEqual(ing["ingested"]["aged_balances"], 2)
        self.assertEqual(ing["ingested"]["analytics_families"], 1)

        # 4) Import CSV Kit Test ERP (balance âgée 8 tiers + analytique 4 familles)
        r_aged = asyncio.run(erp_import_file_api(file=None, test_kit_id="erp_aged_ar_ap_csv", dataset="aged_balances", user=self.daf))
        self.assertEqual(r_aged["ingested"]["aged_balances"], 8)
        aged_sum = r_aged["workspace"]["erp_aged_summary"]
        self.assertGreater(aged_sum["dso_real"], 20.0)
        self.assertGreater(aged_sum["dpo_real"], 20.0)
        self.assertGreater(aged_sum["ar"]["overdue_60_plus"], 0)

        r_fam = asyncio.run(erp_import_file_api(file=None, test_kit_id="erp_families_beton_csv", dataset="analytics_families", user=self.daf))
        self.assertEqual(r_fam["ingested"]["analytics_families"], 4)
        fam_an = r_fam["workspace"]["erp_analytics_families"]
        self.assertEqual(len(fam_an["items"]), 4)
        self.assertGreater(fam_an["totals"]["ca_reel"], 700_000_000)

        # 5) Révocation de la clé -> webhook immédiatement rejeté en 401
        ws_rev = revoke_erp_key_api(created["id"], user=self.daf)
        self.assertIsNotNone(ws_rev["erp_keys"][0]["revoked_at"])
        with self.assertRaises(HTTPException) as ctx_rev:
            erp_webhook_ingest_api(
                ErpIngestReq(aged_balances=[{"side": "AR", "tiers": "Test", "bucket_0_30": 1000}]),
                x_erp_key=raw_key,
            )
        self.assertEqual(ctx_rev.exception.status_code, 401)

    def test_sprint_a_security_ai_draft_and_closed_month_guard(self) -> None:
        """PR #8 (Sprint A) : En-têtes sécurité, RBAC durci, IA draft-summary mockée, garde mois clôturé (409) & SSRF redirect."""
        import asyncio
        import io
        from unittest.mock import patch
        from fastapi import HTTPException, Response
        from pptx import Presentation
        from backend.copilot import _NoRedirectHandler
        from backend.main import (
            CloseLockReq,
            apply_vault_to_recu_api,
            download_conseil_pptx_get,
            draft_conseil_summary_api,
            get_workspace,
            lock_month,
            require_daf,
            _security_headers_middleware,
            upload_vault_document_api,
        )

        # 1) En-têtes HTTP de sécurité via le middleware ASGI
        async def _fake_next(_req):
            return Response(content="ok", status_code=200)

        h_res = asyncio.run(_security_headers_middleware(None, _fake_next))
        self.assertEqual(h_res.status_code, 200)
        self.assertEqual(h_res.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(h_res.headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(h_res.headers.get("Referrer-Policy"), "strict-origin-when-cross-origin")

        # 2) RBAC durci : snapshot réservé DAF, users masqués aux non-DAF, audit_logs masqués à LECTURE
        comptable = {"id": 3, "email": "compta@menaraprefa.ma", "full_name": "Comptable", "role": "COMPTABLE"}
        lecture = {"id": 4, "email": "cac@menaraprefa.ma", "full_name": "CAC", "role": "LECTURE"}
        with self.assertRaises(HTTPException) as ctx_snap:
            require_daf(comptable)
        self.assertEqual(ctx_snap.exception.status_code, 403)

        ws_compta = get_workspace(stress_id="ref", user=comptable)
        self.assertEqual([u["email"] for u in ws_compta["users"]], [comptable["email"]])
        ws_lect = get_workspace(stress_id="ref", user=lecture)
        self.assertEqual([u["email"] for u in ws_lect["users"]], [lecture["email"]])
        self.assertEqual(ws_lect["audit_logs"], [])

        # 3) Synthèse IA Slide 8 mockée (vérifie la signature exacte + lecture res["reply"])
        with patch("backend.main.run_copilot_turn", return_value={"reply": "• Synthèse IA validée 2026P.\n• Cash sécurisé.", "mode": "gemini", "model": "gemini-3.0"}):
            with patch("backend.main.resolve_gemini_api_key", return_value=("fake-key", "db")):
                res_ai = draft_conseil_summary_api(stress_id="ref", user=self.daf)
                self.assertIn("gemini", res_ai["source"])
                self.assertIn("Synthèse IA validée 2026P", res_ai["summary"])

        # 4) Slide 7 PPTX affiche les contrôles passed (jamais 0/88)
        res_p = download_conseil_pptx_get(stress_id="ref", user=self.daf)
        prs = Presentation(io.BytesIO(res_p.body))
        slide7_text = "\n".join(
            shp.text for shp in prs.slides[6].shapes if getattr(shp, "has_text_frame", False)
        )
        self.assertNotIn("0 / 88", slide7_text)

        # 5) Garde mois clôturé (409 Conflict) sur apply_vault_to_recu_api
        lock_month(2026, 5, CloseLockReq(comment="Clôture Juin 2026"), user=self.daf)
        r_tva = asyncio.run(
            upload_vault_document_api(file=None, test_kit_id="quittance_tva_jun26", pole="AUTO", use_ai=False, user=self.daf)
        )
        with self.assertRaises(HTTPException) as ctx_closed:
            apply_vault_to_recu_api(r_tva["doc_id"], user=self.daf)
        self.assertEqual(ctx_closed.exception.status_code, 409)

        # 6) _NoRedirectHandler bloque toute redirection 3xx (protection SSRF)
        handler = _NoRedirectHandler()
        with self.assertRaises(Exception):
            handler.redirect_request(None, None, 302, "Found", {}, "http://169.254.169.254/latest/meta-data/")

    def test_sprint_b_morocco_tax_rules_bank_facilities_ras_and_copilot_erp(self) -> None:
        """PR #9 (Sprint B) : CM HT, CNSS plafonné 6000 DH, IR 2026, Crédit TVA 3456, 13S glissant, Banques & RAS CRUD, Copilot ERP."""
        from backend.copilot import build_anonymized_context
        from backend.engine import BASE_PILOTES, compute_13s, compute_60m, compute_controls
        from backend.main import (
            BankFacilityReq,
            RasVendorReq,
            create_bank_facility_api,
            create_ras_vendor_api,
            delete_bank_facility_api,
            delete_ras_vendor_api,
            get_workspace,
        )

        # 1) CM sur CA HT (art. 144 CGI = 0.25% CA HT, pas TTC)
        m_enc = compute_60m(BASE_PILOTES)
        t26 = m_enc["2026"]["totals"]
        self.assertAlmostEqual(t26["cm"], t26["ca"] * 0.0025, delta=1.0)

        # 2) Plafond CNSS 6 000 DH : le taux patronal sur un salaire > 6000 DH est strictement inférieur à 19.49%
        pat_rate_eff = t26["s6174"] / t26["brut"]
        self.assertLess(pat_rate_eff, 0.1949)
        self.assertGreater(pat_rate_eff, 0.13)

        # 3) Régime TVA Encaissement vs Débit & report Crédit TVA (3456)
        m_deb = compute_60m({**BASE_PILOTES, "tvaRegime": "Débit"})
        self.assertNotAlmostEqual(m_enc["2026"]["months"][1]["tvaColl"], m_deb["2026"]["months"][1]["tvaColl"], delta=100.0)
        m_cred = compute_60m({**BASE_PILOTES, "capexMensuel": 35_000_000.0})
        self.assertGreater(m_cred["2026"]["months"][0]["tvaCreditOut"], 0.0)
        self.assertAlmostEqual(m_cred["2026"]["months"][1]["tvaCreditIn"], m_cred["2026"]["months"][0]["tvaCreditOut"], delta=1.0)

        # 4) 13S glissant depuis position_date + CNSS le 10 (S2) distincte de TVA le 20 (S3)
        p13 = compute_13s(m_enc, {"awb_matin": 30e6, "bcp_matin": 20e6, "position_date": "2026-06-15"})
        self.assertEqual(p13["rows"][0]["d"], "15/06–21/06")
        self.assertLess(p13["rows"][1]["cnssIr"], 0.0)
        self.assertEqual(p13["rows"][1]["tvaDec"], 0.0)
        self.assertEqual(p13["rows"][2]["cnssIr"], 0.0)
        self.assertLess(p13["rows"][2]["tvaDec"], 0.0)

        # 5) Contrôles CGNC honnêtes (total == len(items), plus de faux 88)
        ctrls = compute_controls(m_enc, p13, {"m0": 20, "m1": 50, "m2": 20, "m3": 8, "loss": 2}, {"m0": 25, "m1": 50, "m2": 20, "m3": 5, "loss": 0}, {"a": "1"})
        self.assertEqual(ctrls["total"], len(ctrls["items"]))
        self.assertNotEqual(ctrls["total"], 88)

        # 6) CRUD Lignes bancaires dynamiques (BOA) + CRUD Prestataires RAS (0%)
        ws_bf = create_bank_facility_api(
            BankFacilityReq(bank_code="BOA", bank_name="Bank Of Africa", cgnc_code="514103", fc_cap=15e6, lcn_cap=12e6, rate_pct=5.5),
            user=self.daf,
        )
        boa = next(b for b in ws_bf["bank_facilities"] if b["bank_code"] == "BOA")
        self.assertEqual(boa["bank_name"], "Bank Of Africa")
        ws_bf_del = delete_bank_facility_api(boa["id"], user=self.daf)
        self.assertFalse(any(b["id"] == boa["id"] for b in ws_bf_del["bank_facilities"]))

        ws_ras = create_ras_vendor_api(
            RasVendorReq(name="Transport Atlas SARL", ice="001234567000089", attestation_status="Valide (< 6 mois)", ras_rate="0%"),
            user=self.daf,
        )
        rv = next(v for v in ws_ras["ras_vendors"] if v["name"] == "Transport Atlas SARL")
        self.assertEqual(rv["ras_rate"], "0%")
        ws_ras_del = delete_ras_vendor_api(rv["id"], user=self.daf)
        self.assertFalse(any(v["id"] == rv["id"] for v in ws_ras_del["ras_vendors"]))

        # 7) Contexte Copilot enrichi ERP + Familles Béton + Banques (sans fuite de noms tiers)
        ws_cur = get_workspace(stress_id="ref", user=self.daf)
        ctx = build_anonymized_context(ws_cur, "treso")
        self.assertIn("erp_aged_aggregates", ctx)
        self.assertIn("precast_families_aggregates", ctx)
        self.assertEqual(len(ctx["precast_families_aggregates"]), 4)
        self.assertGreaterEqual(ctx["banking_aggregates"]["facilities_count"], 2)

    def test_sprint_c_btp_contracts_lcn_fixed_assets_etic_and_xml(self) -> None:
        """PR #10 (Sprint C) : Marchés BTP 3423 + Mainlevée, LCN + Agios, Immobilisations + DEA, ETIC dynamiques & XML DGI."""
        import xml.etree.ElementTree as ET
        from backend.main import (
            BtpContractReq,
            FixedAssetReq,
            LcnCreateReq,
            LcnStatusReq,
            create_btp_contract_api,
            create_fixed_asset_api,
            create_lcn_api,
            delete_btp_contract_api,
            delete_fixed_asset_api,
            delete_lcn_api,
            export_loi6921_xml_api,
            export_simpl_tva_xml_api,
            release_btp_retention_api,
            update_lcn_status_api,
        )

        # 1) Marché BTP + Retenue 3423 + Mainlevée 1-clic
        ws_btp = create_btp_contract_api(
            BtpContractReq(code_marche="MP-2026-99", client="Bymaro", projet="Tramway Marrakech", montant_ht=20_000_000.0, avancement_pct=50.0, retenue_pct=10.0, caution_mad=1_000_000.0),
            user=self.daf,
        )
        c = next(x for x in ws_btp["btp_contracts"] if x["code_marche"] == "MP-2026-99")
        self.assertAlmostEqual(c["retenue_mad"], 1_000_000.0, places=2)
        ws_rel = release_btp_retention_api(c["id"], user=self.daf)
        c_rel = next(x for x in ws_rel["btp_contracts"] if x["id"] == c["id"])
        self.assertEqual(c_rel["statut"], "MAINLEVEE")
        self.assertEqual(c_rel["retenue_mad"], 0.0)
        delete_btp_contract_api(c["id"], user=self.daf)

        # 2) Portefeuille LCN + calcul agios (montant * taux * jours / 360) + changement statut
        ws_lcn = create_lcn_api(
            LcnCreateReq(ref_effet="LCN-TEST-01", tireur="SGTM Maroc", banque="AWB", montant_mad=3_600_000.0, echeance="2026-09-30", taux_escompte_pct=6.0, jours_escompte=60),
            user=self.daf,
        )
        ef = next(x for x in ws_lcn["lcn_portfolio"] if x["ref_effet"] == "LCN-TEST-01")
        self.assertAlmostEqual(ef["agios_mad"], 36_000.0, places=2)
        ws_st = update_lcn_status_api(ef["id"], LcnStatusReq(statut="ESCOMPTE"), user=self.daf)
        self.assertEqual(next(x for x in ws_st["lcn_portfolio"] if x["id"] == ef["id"])["statut"], "ESCOMPTE")
        delete_lcn_api(ef["id"], user=self.daf)

        # 3) Immobilisations + DEA + tableaux ETIC dynamiques (B2, B5, B6, B9, B14, C5)
        ws_ast = create_fixed_asset_api(
            FixedAssetReq(code_cgnc="2332", designation="Presse Vibrante Test", valeur_brute=10_000_000.0, duree_ans=10, cumul_amort=2_000_000.0),
            user=self.daf,
        )
        ast = next(x for x in ws_ast["fixed_assets"] if x["designation"] == "Presse Vibrante Test")
        self.assertAlmostEqual(ast["dea_annuelle"], 1_000_000.0, places=2)
        self.assertAlmostEqual(ast["vna"], 8_000_000.0, places=2)
        for etic_key in ("B2", "B5", "B6", "B9", "B14", "C5"):
            self.assertIn(etic_key, ws_ast["etic_tables"])
            self.assertGreater(len(ws_ast["etic_tables"][etic_key]["rows"]), 0)
        delete_fixed_asset_api(ast["id"], user=self.daf)

        # 4) Exports XML SIMPL-TVA et Loi 69-21 bien formés
        xml_tva = export_simpl_tva_xml_api(user=self.daf)
        self.assertEqual(xml_tva.status_code, 200)
        root_tva = ET.fromstring(xml_tva.body)
        self.assertEqual(root_tva.tag, "DeclarationTVA")
        self.assertEqual(len(root_tva.findall(".//Periode")), 12)

        xml_l69 = export_loi6921_xml_api(user=self.daf)
        self.assertEqual(xml_l69.status_code, 200)
        root_l69 = ET.fromstring(xml_l69.body)
        self.assertEqual(root_l69.tag, "DeclarationDelaisPaiement")

    def test_phase2_scenarios_compare_stress_presets_and_save_simulation(self):
        """PR #12 (Phase 2) : GET /api/scenarios/compare, stress presets 1-clic & save-simulation."""
        from backend.main import (
            ScenarioPresetReq,
            ScenarioSimulateSaveReq,
            compare_scenarios,
            create_stress_preset_scenario,
            save_simulation_scenario,
        )

        # 1) Création des 3 scénarios de stress prédéfinis
        w1 = create_stress_preset_scenario(ScenarioPresetReq(preset_id="choc_intrants"), user=self.daf)
        self.assertEqual(w1["created_slug"], "stress-choc-intrants")
        w2 = create_stress_preset_scenario(ScenarioPresetReq(preset_id="retard_clients"), user=self.daf)
        self.assertEqual(w2["created_slug"], "stress-retard-clients")
        w3 = create_stress_preset_scenario(ScenarioPresetReq(preset_id="croissance_12"), user=self.daf)
        self.assertEqual(w3["created_slug"], "stress-croissance-12")

        # 2) Comparateur côte à côte (3 scénarios max)
        cmp = compare_scenarios(slugs="central,stress-choc-intrants,stress-retard-clients", user=self.daf)
        self.assertEqual(len(cmp["items"]), 3)
        by_slug = {x["slug"]: x for x in cmp["items"]}
        self.assertLess(by_slug["stress-choc-intrants"]["ebe_2026"], by_slug["central"]["ebe_2026"])
        self.assertGreater(by_slug["stress-retard-clients"]["dso"], by_slug["central"]["dso"] + 15.0)
        self.assertGreater(by_slug["stress-retard-clients"]["bfr_days"], by_slug["central"]["bfr_days"])
        for it in cmp["items"]:
            self.assertIn("seuil_is_100m_crossed", it)
            self.assertIn("covenants_ok", it)
            self.assertIn("cash_s13", it)
            self.assertIn("low_cash_13s", it)

        # 3) Sauvegarde depuis Simulateur Industriel
        ws_sim = save_simulation_scenario(
            ScenarioSimulateSaveReq(
                name="Stress Ciment +8% & DSO +10j",
                sim_ciment=8.0,
                sim_acier=5.0,
                sim_gasoil=4.0,
                sim_vol_prix=2.0,
                sim_dso_delta=10.0,
                sim_dpo_delta=-5.0,
            ),
            user=self.daf,
        )
        self.assertEqual(ws_sim["active_scenario"]["name"], "Stress Ciment +8% & DSO +10j")
        self.assertGreater(ws_sim["active_scenario"]["pilotes"]["dso"], 80.0)

    def test_phase3_onboarding_quick_init_dossier_banque_pptx_and_briefing_slide8(self):
        """PR #13 (Phase 3) : POST /api/onboarding/quick-init, Dossier Banques .pptx & Briefing Slide 8."""
        import io
        from pptx import Presentation
        from backend.main import (
            ConseilPptxReq,
            OnboardingQuickInitReq,
            download_conseil_pptx_post,
            download_dossier_banque_pptx,
            draft_conseil_summary_api,
            onboarding_quick_init,
        )

        # 1) Onboarding Jour 1 Prise de Poste (10 agrégats + auto-snapshot)
        ws_ob = onboarding_quick_init(
            OnboardingQuickInitReq(
                ca_annuel=740_000_000.0,
                marge_matieres_pct=60.0,
                masse_salariale_mensuelle=4_800_000.0,
                awb_matin=38_000_000.0,
                bcp_matin=26_000_000.0,
                lignes_autorisees=55_000_000.0,
                dso=68.0,
                dio=30.0,
                dpo=48.0,
                dette_init=90_000_000.0,
            ),
            user=self.daf,
        )
        self.assertIn("snapshot", ws_ob)
        self.assertAlmostEqual(ws_ob["daily"]["awb_matin"], 38_000_000.0, places=1)
        self.assertAlmostEqual(ws_ob["daily"]["bcp_matin"], 26_000_000.0, places=1)
        self.assertAlmostEqual(ws_ob["active_scenario"]["pilotes"]["dso"], 68.0, places=1)
        self.assertAlmostEqual(ws_ob["active_scenario"]["h13s"]["ligneBancaire"], 55_000_000.0, places=1)

        # 2) Dossier Banques AWB / BCP (.pptx 6 slides)
        resp_bq = download_dossier_banque_pptx(stress_id="comb", user=self.daf)
        self.assertEqual(resp_bq.status_code, 200)
        prs_bq = Presentation(io.BytesIO(resp_bq.body))
        self.assertEqual(len(prs_bq.slides), 6)
        full_bq_text = "\n".join(
            sh.text for sl in prs_bq.slides for sh in sl.shapes if getattr(sh, "has_text_frame", False)
        )
        self.assertIn("AWB", full_bq_text)
        self.assertIn("Covenants", full_bq_text)
        self.assertIn("LCN", full_bq_text)

        # 3) Briefing IA Comité Mensuel injectable en Slide 8 du Pack DG
        draft = draft_conseil_summary_api(stress_id="ref", user=self.daf)
        self.assertIn("Faits marquants", draft["summary"])
        self.assertIn("Risques cash", draft["summary"])
        self.assertIn("Arbitrage", draft["summary"])

        resp_dg = download_conseil_pptx_post(
            ConseilPptxReq(executive_summary=draft["summary"], stress_id="ref"),
            user=self.daf,
        )
        self.assertEqual(resp_dg.status_code, 200)
        prs_dg = Presentation(io.BytesIO(resp_dg.body))
        self.assertEqual(len(prs_dg.slides), 8)
        s8_text = "\n".join(
            sh.text for sh in prs_dg.slides[7].shapes if getattr(sh, "has_text_frame", False)
        )
        self.assertIn("Faits marquants", s8_text)


if __name__ == "__main__":
    unittest.main()
