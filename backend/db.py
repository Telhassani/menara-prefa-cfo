"""Couche SQLite persistante, authentification/RBAC et piste d'audit pour Menara Préfa Global."""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

from backend.engine import (
    BASE_AP_PROFILE,
    BASE_AR_PROFILE,
    BASE_BUDGET_2026,
    BASE_H13S,
    BASE_PILOTES,
    BASE_RECONCIL,
    SCENARIO_PRESETS,
    compute_60m,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "menara_prefa.db"
UPLOADS_DIR = BASE_DIR / "data" / "uploads"


def get_db_path() -> Path:
    return Path(os.environ.get("MENARA_DB_PATH", str(DEFAULT_DB_PATH)))


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, _ = stored.split("$", 1)
    except ValueError:
        return False
    return secrets.compare_digest(hash_password(password, salt), stored)


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Crée les tables et initialise les données de référence Menara Préfa Global si vide."""
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('DAF','TRESORIER','COMPTABLE','LECTURE')),
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS scenarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 0,
                is_preset INTEGER NOT NULL DEFAULT 0,
                pilotes_json TEXT NOT NULL,
                h13s_json TEXT NOT NULL,
                ar_profile_json TEXT NOT NULL,
                ap_profile_json TEXT NOT NULL,
                budget_2026_json TEXT NOT NULL,
                reconcil_json TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                updated_by TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS daily_cash (
                id INTEGER PRIMARY KEY CHECK(id = 1),
                position_date TEXT NOT NULL,
                awb_matin REAL NOT NULL,
                bcp_matin REAL NOT NULL,
                caisse_matin REAL NOT NULL,
                lcn_remise_jour REAL NOT NULL,
                virements_attente REAL NOT NULL,
                updated_at TEXT NOT NULL,
                updated_by TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS week_schedule (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                due_date TEXT NOT NULL,
                tiers TEXT NOT NULL,
                ice TEXT NOT NULL DEFAULT '—',
                anciennete TEXT NOT NULL DEFAULT '—',
                nature TEXT NOT NULL,
                banque TEXT NOT NULL,
                montant REAL NOT NULL,
                is_in INTEGER NOT NULL DEFAULT 0,
                is_loi69 INTEGER NOT NULL DEFAULT 0,
                is_paid INTEGER NOT NULL DEFAULT 0,
                paid_at TEXT,
                paid_by TEXT
            );

            CREATE TABLE IF NOT EXISTS org_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cadence TEXT NOT NULL CHECK(cadence IN ('journalier','mensuel','trimestriel','annuel')),
                echeance TEXT NOT NULL,
                pole TEXT NOT NULL,
                tache TEXT NOT NULL,
                responsable TEXT NOT NULL,
                statut TEXT NOT NULL CHECK(statut IN ('À faire','En cours','Validé')),
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS recu_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                module TEXT NOT NULL CHECK(module IN ('tva','paie','is')),
                year INTEGER NOT NULL,
                period_index INTEGER NOT NULL,
                amount_mad REAL,
                updated_at TEXT NOT NULL,
                updated_by TEXT NOT NULL,
                UNIQUE(module, year, period_index)
            );

            CREATE TABLE IF NOT EXISTS ras_vendors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                ice TEXT NOT NULL,
                attestation_status TEXT NOT NULL,
                ras_rate TEXT NOT NULL CHECK(ras_rate IN ('75%','100%'))
            );

            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                stored_path TEXT,
                doc_type TEXT NOT NULL,
                fiscal_year TEXT NOT NULL,
                file_size TEXT NOT NULL,
                status TEXT NOT NULL,
                detected_convention TEXT,
                metadata_json TEXT,
                uploaded_by TEXT NOT NULL,
                uploaded_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS trial_balance_lines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER REFERENCES documents(id) ON DELETE CASCADE,
                fiscal_year INTEGER NOT NULL,
                raw_account TEXT NOT NULL,
                mapped_cgnc TEXT NOT NULL,
                label TEXT NOT NULL,
                debit REAL NOT NULL DEFAULT 0,
                credit REAL NOT NULL DEFAULT 0,
                net_balance REAL NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS account_mappings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                internal_code TEXT UNIQUE NOT NULL,
                label TEXT NOT NULL,
                official_cgnc TEXT NOT NULL,
                audit_note TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                user_name TEXT NOT NULL,
                user_role TEXT NOT NULL,
                action TEXT NOT NULL,
                entity_type TEXT NOT NULL,
                details_json TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS monthly_closes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL,
                month_index INTEGER NOT NULL CHECK(month_index BETWEEN 0 AND 11),
                status TEXT NOT NULL CHECK(status IN ('OPEN','CLOSED')),
                comment TEXT NOT NULL DEFAULT '',
                snapshot_json TEXT NOT NULL DEFAULT '{}',
                closed_by TEXT,
                closed_at TEXT,
                UNIQUE(year, month_index)
            );
            """
        )
        _seed_if_empty(conn)


def _seed_if_empty(conn: sqlite3.Connection) -> None:
    ts = now_iso()
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        users = [
            ("daf@menaraprefa.ma", "M. Tazi", "DAF", hash_password("menara2026"), ts),
            ("tresorerie@menaraprefa.ma", "S. Benali", "TRESORIER", hash_password("menara2026"), ts),
            ("compta@menaraprefa.ma", "H. Berrada", "COMPTABLE", hash_password("menara2026"), ts),
            ("cac@audit-maroc.ma", "Cabinet CAC", "LECTURE", hash_password("menara2026"), ts),
        ]
        conn.executemany(
            "INSERT INTO users(email, full_name, role, password_hash, created_at) VALUES (?,?,?,?,?)",
            users,
        )

    if conn.execute("SELECT COUNT(*) FROM scenarios").fetchone()[0] == 0:
        for slug, preset in SCENARIO_PRESETS.items():
            pil = {**BASE_PILOTES, **{k: preset[k] for k in ("growth", "coefMat", "coefExt", "salaryGrowth", "debtRate")}}
            conn.execute(
                """INSERT INTO scenarios(
                    slug, name, is_active, is_preset, pilotes_json, h13s_json,
                    ar_profile_json, ap_profile_json, budget_2026_json, reconcil_json,
                    updated_at, updated_by
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    slug,
                    preset["label"],
                    1 if slug == "central" else 0,
                    1,
                    json.dumps(pil),
                    json.dumps(BASE_H13S),
                    json.dumps(BASE_AR_PROFILE),
                    json.dumps(BASE_AP_PROFILE),
                    json.dumps(BASE_BUDGET_2026),
                    json.dumps(BASE_RECONCIL),
                    ts,
                    "M. Tazi",
                ),
            )

    if conn.execute("SELECT COUNT(*) FROM daily_cash").fetchone()[0] == 0:
        conn.execute(
            """INSERT INTO daily_cash(
                id, position_date, awb_matin, bcp_matin, caisse_matin,
                lcn_remise_jour, virements_attente, updated_at, updated_by
            ) VALUES (1, '2026-12-20', 31400000, 22800000, 380000, 2450000, 1820000, ?, 'S. Benali')""",
            (ts,),
        )

    if conn.execute("SELECT COUNT(*) FROM week_schedule").fetchone()[0] == 0:
        sched = [
            ("Lun 21/12", "Ciments du Sud SA", "001548291000042", "J+58", "Matières (Loi 69-21)", "AWB", 2450000, 0, 1, 0),
            ("Mar 22/12", "Acier Maghreb Négoce", "002193448000018", "J+55", "Armatures (Loi 69-21)", "BCP", 1820000, 0, 1, 0),
            ("Mar 22/12", "DGI — SIMPL-TVA (Nov)", "—", "J-0", "TVA nette (éch. 20)", "AWB", 4120000, 0, 0, 0),
            ("Mer 23/12", "TransHaouz Logistique", "001874502000067", "J+53", "Fret (Loi 69-21)", "BCP", 910000, 0, 1, 0),
            ("Jeu 24/12", "SGTM (Chantier Haouz)", "—", "—", "Règlement LCN client", "AWB", 4680000, 1, 0, 0),
            ("Ven 25/12", "Carrières de l'Atlas", "000984112000095", "J+52", "Granulats (Loi 69-21)", "AWB", 620000, 0, 1, 0),
        ]
        conn.executemany(
            """INSERT INTO week_schedule(
                due_date, tiers, ice, anciennete, nature, banque, montant, is_in, is_loi69, is_paid
            ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            sched,
        )

    if conn.execute("SELECT COUNT(*) FROM org_tasks").fetchone()[0] == 0:
        tasks = [
            ("journalier", "08h30", "Banques", "Relever soldes AWB & BCP + rapprochement veille", "S. Benali", "Validé", ts),
            ("journalier", "09h30", "Trésorerie", "Valider les remises LCN & effets à échoir du jour", "S. Benali", "En cours", ts),
            ("journalier", "11h00", "Recouvrement", "Relancer clients BTP échus (> 60j) & retenues libérables", "A. Ouhadi", "À faire", ts),
            ("journalier", "15h00", "Loi 69-21", "Contrôler virements urgents avant cut-off bancaire", "Y. Chraibi", "À faire", ts),
            ("mensuel", "J+5", "Banques", "Rapprochement bancaire complet AWB & BCP", "S. Benali", "Validé", ts),
            ("mensuel", "J+10", "CNSS", "Télédéclaration Damancom + saisie Reçu Paie", "N. Amrani", "Validé", ts),
            ("mensuel", "J+15", "Compta", "Import Balance CGNC + Contrôles Import (Classes 6–7)", "K. Idrissi", "En cours", ts),
            ("mensuel", "J+20", "TVA", "Contrôle Attestations fiscales (RAS) & SIMPL-TVA", "H. Berrada", "En cours", ts),
            ("mensuel", "J+30", "IR/Flash", "SIMPL-IR (barème 2026) & flash Menara Holding", "N. Amrani", "À faire", ts),
            ("trimestriel", "M+1 fin", "69-21", "Déclaration trimestrielle SIMPL-Délais + visa CAC", "H. Berrada", "En cours", ts),
            ("trimestriel", "31/03..", "IS", "Acompte provisionnel IS (25% IS N-1)", "H. Berrada", "Validé", ts),
            ("trimestriel", "J+15", "Holding", "Pack Conseil, Ratios & Stress Tests 13S", "M. Tazi", "À faire", ts),
            ("annuel", "31 déc", "Stocks", "Inventaire physique parcs préfa & matières Marrakech", "K. Idrissi", "En cours", ts),
            ("annuel", "31 mars", "Liasse", "Arrêté CGNC, 16 tableaux ETIC & liquidation IS/CSS", "H. Berrada", "À faire", ts),
            ("annuel", "T2 N+1", "CAC", "Réconciliation états officiels & AGO Menara Holding", "M. Tazi", "À faire", ts),
        ]
        conn.executemany(
            "INSERT INTO org_tasks(cadence, echeance, pole, tache, responsable, statut, updated_at) VALUES (?,?,?,?,?,?,?)",
            tasks,
        )

    if conn.execute("SELECT COUNT(*) FROM recu_entries").fetchone()[0] == 0:
        tva_init = [4150000, 4280000, 4920000, 5110000, 5290000]
        paie_init = [4280000, 4280000, 4310000, 4295000, 4320000]
        is_init = [7250000, 7250000]
        rows = []
        for idx, val in enumerate(tva_init):
            rows.append(("tva", 2026, idx, val, ts, "H. Berrada"))
        for idx, val in enumerate(paie_init):
            rows.append(("paie", 2026, idx, val, ts, "N. Amrani"))
        for idx, val in enumerate(is_init):
            rows.append(("is", 2026, idx, val, ts, "H. Berrada"))
        conn.executemany(
            "INSERT INTO recu_entries(module, year, period_index, amount_mad, updated_at, updated_by) VALUES (?,?,?,?,?,?)",
            rows,
        )

    if conn.execute("SELECT COUNT(*) FROM ras_vendors").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO ras_vendors(name, ice, attestation_status, ras_rate) VALUES (?,?,?,?)",
            [
                ("TransHaouz Logistique", "001874502000067", "Valide (Mars 2027)", "75%"),
                ("Maintenance Électro-Sud", "002641098000033", "Expirée (Oct 2026)", "100%"),
                ("Cabinet Conseil Kech", "002914552000074", "Attestation manquante", "100%"),
                ("Location Engins Tensift", "001745210000059", "Valide (Fév 2027)", "75%"),
            ],
        )

    if conn.execute("SELECT COUNT(*) FROM account_mappings").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO account_mappings(internal_code, label, official_cgnc, audit_note) VALUES (?,?,?,?)",
            [
                ("3456", "TVA récup. immos", "34551", "3456 officiel = crédit TVA"),
                ("3455", "TVA récup. charges", "34552", "Ventilé récup. / immos"),
                ("4415", "Retenues garantie fourn.", "4413", "4415 officiel = effets à payer"),
                ("3425", "Clients douteux", "3424", "3425 officiel = effets à recevoir"),
                ("3427", "Clients retenues BTP", "3423", "Isolé dans AR & ETIC B5"),
                ("4452", "État impôts & taxes", "4452/4455", "Harmonisé TVA / IS"),
                ("613200", "Location engins (PCG)", "6131/6132", "Harmonisé CGNC"),
                ("622600", "Honoraires (PCG)", "61365", "Reclassé charges externes"),
            ],
        )

    if conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0] == 0:
        excel_path = UPLOADS_DIR / "Modele-Marocain-CGNC-v2.xlsx"
        docs = [
            ("Modele-Marocain-CGNC-v2.xlsx", str(excel_path) if excel_path.exists() else None, "Moteur Excel", "2026", "612 KB", "Actif", "CGNC v2 (30 onglets)", "{}", "M. Tazi", ts),
            ("Liasse_Fiscale_2025_MenaraPrefa.pdf", None, "Liasse PDF", "2025", "6.4 MB", "Certifié", "PDF Archivé", "{}", "H. Berrada", ts),
            ("Balance_Generale_CGNC_Nov26.csv", None, "Balance", "2026", "3.1 MB", "Mappé", "Cumul depuis ouverture", "{}", "K. Idrissi", ts),
            ("Releve_AWB_BCP_Dec26.pdf", None, "Banque", "2026", "1.8 MB", "Vérifié", "MT940 / PDF", "{}", "S. Benali", ts),
            ("Attestations_Fiscales_Batch.pdf", None, "TVA / RAS", "2026", "2.9 MB", "Alerte", "2 attestations à renouveler", "{}", "H. Berrada", ts),
            ("Liasse_Fiscale_2024_MenaraPrefa.pdf", None, "Liasse PDF", "2024", "5.8 MB", "Certifié", "PDF Archivé", "{}", "H. Berrada", ts),
        ]
        conn.executemany(
            """INSERT INTO documents(
                filename, stored_path, doc_type, fiscal_year, file_size, status,
                detected_convention, metadata_json, uploaded_by, uploaded_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            docs,
        )

    if conn.execute("SELECT COUNT(*) FROM audit_logs").fetchone()[0] == 0:
        conn.execute(
            "INSERT INTO audit_logs(timestamp, user_name, user_role, action, entity_type, details_json) VALUES (?,?,?,?,?,?)",
            (ts, "M. Tazi", "DAF", "INIT_WORKSPACE", "SYSTEM", json.dumps({"entity": "Menara Préfa Global", "model": "CGNC v2"})),
        )

    if conn.execute("SELECT COUNT(*) FROM monthly_closes").fetchone()[0] == 0:
        base_model = compute_60m(BASE_PILOTES)
        comments_seed = {
            0: "Clôture Janvier 2026 validée · Rapprochement bancaire AWB/BCP OK, CNSS Damancom payé.",
            1: "Arrêté Février 2026 figé · SIMPL-TVA et paie rapprochés sans écart significatif.",
            2: "Clôture Mars 2026 (T1) · 1er acompte IS 2026 réglé et déclaration Loi 69-21 visée.",
            3: "Arrêté Avril 2026 validé · Hausse saisonnière chantiers Marrakech-Safi confirmée.",
            4: "Arrêté Mai 2026 validé · SIMPL-TVA et CNSS Damancom rapprochés, 0 écart bancaire AWB/BCP.",
        }
        rows_mc = []
        for m in range(12):
            if m <= 4:
                snap = base_model["2026"]["months"][m]
                rows_mc.append((2026, m, "CLOSED", comments_seed[m], json.dumps(snap), "M. Tazi", ts))
            else:
                rows_mc.append((2026, m, "OPEN", "", "{}", None, None))
        conn.executemany(
            """INSERT INTO monthly_closes(
                year, month_index, status, comment, snapshot_json, closed_by, closed_at
            ) VALUES (?,?,?,?,?,?,?)""",
            rows_mc,
        )


def log_audit(conn: sqlite3.Connection, user: dict[str, Any], action: str, entity_type: str, details: dict[str, Any]) -> None:
    conn.execute(
        "INSERT INTO audit_logs(timestamp, user_name, user_role, action, entity_type, details_json) VALUES (?,?,?,?,?,?)",
        (now_iso(), user["full_name"], user["role"], action, entity_type, json.dumps(details, ensure_ascii=False)),
    )


def create_session(conn: sqlite3.Connection, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    exp = (datetime.now(timezone.utc) + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn.execute("INSERT INTO sessions(token, user_id, expires_at) VALUES (?,?,?)", (token, user_id, exp))
    return token


def get_user_by_token(conn: sqlite3.Connection, token: str | None) -> dict[str, Any] | None:
    if not token:
        return None
    row = conn.execute(
        """SELECT u.id, u.email, u.full_name, u.role
           FROM sessions s JOIN users u ON u.id = s.user_id
           WHERE s.token = ? AND s.expires_at > ?""",
        (token, now_iso()),
    ).fetchone()
    return dict(row) if row else None


def get_default_daf_user(conn: sqlite3.Connection) -> dict[str, Any]:
    row = conn.execute("SELECT id, email, full_name, role FROM users WHERE role = 'DAF' ORDER BY id LIMIT 1").fetchone()
    return dict(row)
