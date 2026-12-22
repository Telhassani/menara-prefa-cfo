"""Suite de tests automatisés — MVP Menara Préfa Global (CGNC v2, SQLite, RBAC, Imports, Exports)."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from fastapi import HTTPException

from backend.copilot import answer_copilot
from backend.db import UPLOADS_DIR, get_conn, init_db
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
        self._tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self._tmp.close()
        os.environ["MENARA_DB_PATH"] = self._tmp.name
        init_db()
        with get_conn() as conn:
            self.daf = dict(conn.execute("SELECT id, email, full_name, role FROM users WHERE role='DAF'").fetchone())
            self.cac = dict(conn.execute("SELECT id, email, full_name, role FROM users WHERE role='LECTURE'").fetchone())

    def tearDown(self) -> None:
        os.environ.pop("MENARA_DB_PATH", None)
        Path(self._tmp.name).unlink(missing_ok=True)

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


if __name__ == "__main__":
    unittest.main()
