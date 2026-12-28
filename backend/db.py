"""Couche SQLite persistante, authentification/RBAC et piste d'audit pour Menara Préfa Global."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import tempfile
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


def get_snapshots_dir() -> Path:
    return get_db_path().parent / "snapshots"


def get_max_snapshots() -> int:
    """Nombre maximal de snapshots de secours conservés sur disque (1 par défaut = 1 seul fallback)."""
    raw = os.environ.get("MENARA_MAX_SNAPSHOTS", "1").strip()
    try:
        val = int(raw)
    except ValueError:
        val = 1
    return max(1, val)


def _cleanup_staging_dir(max_age_seconds: int = 3600) -> None:
    """Purge les fichiers de staging expirés (> 1h) et supprime le dossier s'il est vide."""
    staging = UPLOADS_DIR / "_staging"
    if not staging.exists():
        return
    cutoff = datetime.now(timezone.utc).timestamp() - max_age_seconds
    for child in staging.iterdir():
        try:
            if child.is_file() and child.stat().st_mtime < cutoff:
                child.unlink(missing_ok=True)
        except OSError:
            pass
    try:
        if staging.exists() and not any(staging.iterdir()):
            staging.rmdir()
    except OSError:
        pass


def _checkpoint_wal() -> None:
    """Compacte le journal SQLite WAL (TRUNCATE) pour éviter qu'il ne grossisse sur le VPS."""
    db_path = get_db_path()
    if not db_path.exists():
        return
    try:
        conn = sqlite3.connect(str(db_path), timeout=10.0)
        try:
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        finally:
            conn.close()
    except sqlite3.OperationalError:
        pass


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
    conn.execute("PRAGMA busy_timeout = 15000;")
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
    get_snapshots_dir().mkdir(parents=True, exist_ok=True)
    with get_conn() as conn:
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('DAF','TRESORIER','COMPTABLE','LECTURE')),
                password_hash TEXT NOT NULL,
                must_change_password INTEGER NOT NULL DEFAULT 0,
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
                ras_rate TEXT NOT NULL CHECK(ras_rate IN ('0%','75%','100%'))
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

            CREATE TABLE IF NOT EXISTS db_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                reason TEXT NOT NULL DEFAULT 'Manuel',
                file_path TEXT NOT NULL,
                size_bytes INTEGER NOT NULL DEFAULT 0,
                created_by TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS copilot_settings (
                id INTEGER PRIMARY KEY CHECK(id = 1),
                api_key_enc TEXT NOT NULL DEFAULT '',
                model TEXT NOT NULL DEFAULT 'gemini-3.8-flash',
                daily_limit INTEGER NOT NULL DEFAULT 50,
                provider TEXT NOT NULL DEFAULT 'gemini',
                local_base_url TEXT NOT NULL DEFAULT '',
                local_model TEXT NOT NULL DEFAULT '',
                local_api_key_enc TEXT NOT NULL DEFAULT '',
                local_private_context INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL,
                updated_by TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS copilot_threads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                context_tag TEXT NOT NULL DEFAULT 'general',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS copilot_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                thread_id INTEGER NOT NULL REFERENCES copilot_threads(id) ON DELETE CASCADE,
                role TEXT NOT NULL CHECK(role IN ('user','assistant')),
                content TEXT NOT NULL,
                meta_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS copilot_usage (
                usage_date TEXT PRIMARY KEY,
                request_count INTEGER NOT NULL DEFAULT 0,
                input_tokens INTEGER NOT NULL DEFAULT 0,
                output_tokens INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS bank_statements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bank TEXT NOT NULL CHECK(bank IN ('AWB','BCP')),
                filename TEXT NOT NULL,
                fmt TEXT NOT NULL,
                period_start TEXT NOT NULL,
                period_end TEXT NOT NULL,
                opening_balance REAL,
                closing_balance REAL,
                tx_count INTEGER NOT NULL DEFAULT 0,
                dup_count INTEGER NOT NULL DEFAULT 0,
                imported_by TEXT NOT NULL,
                imported_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS bank_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                statement_id INTEGER NOT NULL REFERENCES bank_statements(id) ON DELETE CASCADE,
                bank TEXT NOT NULL CHECK(bank IN ('AWB','BCP')),
                tx_date TEXT NOT NULL,
                value_date TEXT NOT NULL,
                label TEXT NOT NULL,
                reference TEXT NOT NULL DEFAULT '',
                amount_mad REAL NOT NULL,
                direction TEXT NOT NULL CHECK(direction IN ('IN','OUT')),
                dedup_hash TEXT UNIQUE NOT NULL,
                status TEXT NOT NULL DEFAULT 'UNMATCHED' CHECK(status IN ('UNMATCHED','MATCHED','IGNORED')),
                matched_schedule_id INTEGER REFERENCES week_schedule(id) ON DELETE SET NULL,
                match_score INTEGER NOT NULL DEFAULT 0,
                matched_by TEXT,
                matched_at TEXT
            );

            CREATE TABLE IF NOT EXISTS vault_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                filename TEXT NOT NULL,
                stored_path TEXT NOT NULL,
                mime_type TEXT NOT NULL DEFAULT 'application/pdf',
                size_bytes INTEGER NOT NULL DEFAULT 0,
                fiscal_year INTEGER NOT NULL DEFAULT 2026,
                period_month INTEGER NOT NULL DEFAULT 0,
                pole TEXT NOT NULL CHECK(pole IN ('TVA','CNSS','IS','BANQUE','LIASSE','FACTURE')),
                extracted_json TEXT NOT NULL DEFAULT '{}',
                ai_enriched INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'INDEXE' CHECK(status IN ('INDEXE','VALIDE')),
                applied_module TEXT,
                uploaded_by TEXT NOT NULL,
                uploaded_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS erp_api_keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                label TEXT NOT NULL,
                key_hash TEXT UNIQUE NOT NULL,
                key_prefix TEXT NOT NULL,
                created_by TEXT NOT NULL,
                created_at TEXT NOT NULL,
                revoked_at TEXT,
                last_used_at TEXT
            );

            CREATE TABLE IF NOT EXISTS aged_balances (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                side TEXT NOT NULL CHECK(side IN ('AR','AP')),
                tiers TEXT NOT NULL,
                ice TEXT NOT NULL DEFAULT '—',
                bucket_0_30 REAL NOT NULL DEFAULT 0,
                bucket_31_60 REAL NOT NULL DEFAULT 0,
                bucket_61_90 REAL NOT NULL DEFAULT 0,
                bucket_90_plus REAL NOT NULL DEFAULT 0,
                total_mad REAL NOT NULL DEFAULT 0,
                source TEXT NOT NULL DEFAULT 'Seed',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS analytics_families (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fiscal_year INTEGER NOT NULL DEFAULT 2026,
                family TEXT UNIQUE NOT NULL,
                ca_budget REAL NOT NULL DEFAULT 0,
                ca_reel REAL NOT NULL DEFAULT 0,
                cout_budget REAL NOT NULL DEFAULT 0,
                cout_reel REAL NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );
            """
        )
        _ensure_schema_migrations(conn)
        _seed_if_empty(conn)
    _checkpoint_wal()


def _ensure_schema_migrations(conn: sqlite3.Connection, prune_files: bool = True) -> None:
    """Migrations idempotentes pour les bases SQLite déjà déployées."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
    if "must_change_password" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN must_change_password INTEGER NOT NULL DEFAULT 0")

    conn.execute(
        """CREATE TABLE IF NOT EXISTS db_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            reason TEXT NOT NULL DEFAULT 'Manuel',
            file_path TEXT NOT NULL,
            size_bytes INTEGER NOT NULL DEFAULT 0,
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL
        )"""
    )

    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS copilot_settings (
            id INTEGER PRIMARY KEY CHECK(id = 1),
            api_key_enc TEXT NOT NULL DEFAULT '',
            model TEXT NOT NULL DEFAULT 'gemini-3.8-flash',
            daily_limit INTEGER NOT NULL DEFAULT 50,
            provider TEXT NOT NULL DEFAULT 'gemini',
            local_base_url TEXT NOT NULL DEFAULT '',
            local_model TEXT NOT NULL DEFAULT '',
            local_api_key_enc TEXT NOT NULL DEFAULT '',
            local_private_context INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL,
            updated_by TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS copilot_threads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            context_tag TEXT NOT NULL DEFAULT 'general',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS copilot_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            thread_id INTEGER NOT NULL REFERENCES copilot_threads(id) ON DELETE CASCADE,
            role TEXT NOT NULL CHECK(role IN ('user','assistant')),
            content TEXT NOT NULL,
            meta_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS copilot_usage (
            usage_date TEXT PRIMARY KEY,
            request_count INTEGER NOT NULL DEFAULT 0,
            input_tokens INTEGER NOT NULL DEFAULT 0,
            output_tokens INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS bank_statements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bank TEXT NOT NULL CHECK(bank IN ('AWB','BCP')),
            filename TEXT NOT NULL,
            fmt TEXT NOT NULL,
            period_start TEXT NOT NULL,
            period_end TEXT NOT NULL,
            opening_balance REAL,
            closing_balance REAL,
            tx_count INTEGER NOT NULL DEFAULT 0,
            dup_count INTEGER NOT NULL DEFAULT 0,
            imported_by TEXT NOT NULL,
            imported_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS bank_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_id INTEGER NOT NULL REFERENCES bank_statements(id) ON DELETE CASCADE,
            bank TEXT NOT NULL CHECK(bank IN ('AWB','BCP')),
            tx_date TEXT NOT NULL,
            value_date TEXT NOT NULL,
            label TEXT NOT NULL,
            reference TEXT NOT NULL DEFAULT '',
            amount_mad REAL NOT NULL,
            direction TEXT NOT NULL CHECK(direction IN ('IN','OUT')),
            dedup_hash TEXT UNIQUE NOT NULL,
            status TEXT NOT NULL DEFAULT 'UNMATCHED' CHECK(status IN ('UNMATCHED','MATCHED','IGNORED')),
            matched_schedule_id INTEGER REFERENCES week_schedule(id) ON DELETE SET NULL,
            match_score INTEGER NOT NULL DEFAULT 0,
            matched_by TEXT,
            matched_at TEXT
        );

        CREATE TABLE IF NOT EXISTS vault_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            filename TEXT NOT NULL,
            stored_path TEXT NOT NULL,
            mime_type TEXT NOT NULL DEFAULT 'application/pdf',
            size_bytes INTEGER NOT NULL DEFAULT 0,
            fiscal_year INTEGER NOT NULL DEFAULT 2026,
            period_month INTEGER NOT NULL DEFAULT 0,
            pole TEXT NOT NULL CHECK(pole IN ('TVA','CNSS','IS','BANQUE','LIASSE','FACTURE')),
            extracted_json TEXT NOT NULL DEFAULT '{}',
            ai_enriched INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'INDEXE' CHECK(status IN ('INDEXE','VALIDE')),
            applied_module TEXT,
            uploaded_by TEXT NOT NULL,
            uploaded_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS erp_api_keys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT NOT NULL,
            key_hash TEXT UNIQUE NOT NULL,
            key_prefix TEXT NOT NULL,
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL,
            revoked_at TEXT,
            last_used_at TEXT
        );

        CREATE TABLE IF NOT EXISTS aged_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            side TEXT NOT NULL CHECK(side IN ('AR','AP')),
            tiers TEXT NOT NULL,
            ice TEXT NOT NULL DEFAULT '—',
            bucket_0_30 REAL NOT NULL DEFAULT 0,
            bucket_31_60 REAL NOT NULL DEFAULT 0,
            bucket_61_90 REAL NOT NULL DEFAULT 0,
            bucket_90_plus REAL NOT NULL DEFAULT 0,
            total_mad REAL NOT NULL DEFAULT 0,
            source TEXT NOT NULL DEFAULT 'Seed',
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS analytics_families (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL DEFAULT 2026,
            family TEXT UNIQUE NOT NULL,
            ca_budget REAL NOT NULL DEFAULT 0,
            ca_reel REAL NOT NULL DEFAULT 0,
            cout_budget REAL NOT NULL DEFAULT 0,
            cout_reel REAL NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS bank_facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bank_code TEXT NOT NULL,
            bank_name TEXT NOT NULL,
            cgnc_code TEXT NOT NULL DEFAULT '514100',
            fc_used REAL NOT NULL DEFAULT 0,
            fc_cap REAL NOT NULL DEFAULT 0,
            lcn_used REAL NOT NULL DEFAULT 0,
            lcn_cap REAL NOT NULL DEFAULT 0,
            cautions REAL NOT NULL DEFAULT 0,
            rate_pct REAL NOT NULL DEFAULT 5.4,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS btp_contracts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code_marche TEXT NOT NULL,
            client TEXT NOT NULL,
            projet TEXT NOT NULL,
            montant_ht REAL NOT NULL DEFAULT 0,
            avancement_pct REAL NOT NULL DEFAULT 0,
            retenue_pct REAL NOT NULL DEFAULT 10,
            retenue_mad REAL NOT NULL DEFAULT 0,
            caution_type TEXT NOT NULL DEFAULT 'Caution Définitive AWB',
            caution_mad REAL NOT NULL DEFAULT 0,
            date_reception_def TEXT NOT NULL DEFAULT '',
            statut TEXT NOT NULL DEFAULT 'EN_COURS' CHECK(statut IN ('EN_COURS','RECEPTION_PROVISOIRE','MAINLEVEE')),
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS lcn_portfolio (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ref_effet TEXT NOT NULL,
            tireur TEXT NOT NULL,
            banque TEXT NOT NULL DEFAULT 'AWB',
            montant_mad REAL NOT NULL DEFAULT 0,
            echeance TEXT NOT NULL DEFAULT '',
            taux_escompte_pct REAL NOT NULL DEFAULT 5.25,
            jours_escompte INTEGER NOT NULL DEFAULT 45,
            agios_mad REAL NOT NULL DEFAULT 0,
            statut TEXT NOT NULL DEFAULT 'EN_PORTEFEUILLE' CHECK(statut IN ('EN_PORTEFEUILLE','ESCOMPTE','ENCAISSE','IMPAYE')),
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS fixed_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code_cgnc TEXT NOT NULL DEFAULT '2332',
            designation TEXT NOT NULL,
            categorie TEXT NOT NULL DEFAULT 'Matériel & outillage',
            valeur_brute REAL NOT NULL DEFAULT 0,
            date_acquisition TEXT NOT NULL DEFAULT '',
            duree_ans INTEGER NOT NULL DEFAULT 10,
            cumul_amort REAL NOT NULL DEFAULT 0,
            dea_annuelle REAL NOT NULL DEFAULT 0,
            vna REAL NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL
        );
        """
    )

    # Migration douce ras_vendors : autoriser '0%' (art. 117 CGI personnes morales avec attestation valide)
    ras_sql_row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='ras_vendors'"
    ).fetchone()
    if ras_sql_row and "'0%'" not in (ras_sql_row["sql"] or ""):
        conn.executescript(
            """
            CREATE TABLE ras_vendors_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                ice TEXT NOT NULL,
                attestation_status TEXT NOT NULL,
                ras_rate TEXT NOT NULL CHECK(ras_rate IN ('0%','75%','100%'))
            );
            INSERT INTO ras_vendors_new(id, name, ice, attestation_status, ras_rate)
            SELECT id, name, ice, attestation_status, ras_rate FROM ras_vendors;
            DROP TABLE ras_vendors;
            ALTER TABLE ras_vendors_new RENAME TO ras_vendors;
            """
        )

    _seed_erp_if_empty(conn)
    if conn.execute("SELECT COUNT(*) FROM bank_facilities").fetchone()[0] == 0:
        ts_bf = now_iso()
        conn.executemany(
            """
            INSERT INTO bank_facilities(bank_code, bank_name, cgnc_code, fc_used, fc_cap, lcn_used, lcn_cap, cautions, rate_pct, updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            [
                ("AWB", "Attijariwafa Bank", "514101", 8000000.0, 25000000.0, 12000000.0, 30000000.0, 18500000.0, 5.25, ts_bf),
                ("BCP", "Banque Centrale Populaire", "514102", 4000000.0, 20000000.0, 6000000.0, 15000000.0, 9200000.0, 5.45, ts_bf),
            ],
        )
    from backend.btp import seed_sprint_c_if_empty
    seed_sprint_c_if_empty(conn, now_iso())

    cs_cols = {r["name"] for r in conn.execute("PRAGMA table_info(copilot_settings)").fetchall()}
    for col_name, col_def in (
        ("provider", "TEXT NOT NULL DEFAULT 'gemini'"),
        ("local_base_url", "TEXT NOT NULL DEFAULT ''"),
        ("local_model", "TEXT NOT NULL DEFAULT ''"),
        ("local_api_key_enc", "TEXT NOT NULL DEFAULT ''"),
        ("local_private_context", "INTEGER NOT NULL DEFAULT 0"),
    ):
        if col_name not in cs_cols:
            conn.execute(f"ALTER TABLE copilot_settings ADD COLUMN {col_name} {col_def}")

    # Migration automatique des modèles Gemini 2.0 / 2.5 dépréciés vers Gemini 3.x (clé chiffrée conservée)
    for old_model, new_model in LEGACY_GEMINI_MODEL_MAP.items():
        conn.execute(
            "UPDATE copilot_settings SET model = ? WHERE model = ?",
            (new_model, old_model),
        )

    # Migration de l'ancien compte DAF démo vers elhassani.tariq@gmail.com
    new_daf = conn.execute(
        "SELECT id FROM users WHERE lower(email) = 'elhassani.tariq@gmail.com'"
    ).fetchone()
    if not new_daf:
        old_daf = conn.execute(
            "SELECT id FROM users WHERE lower(email) = 'daf@menaraprefa.ma'"
        ).fetchone()
        if old_daf:
            conn.execute(
                """UPDATE users
                   SET email = 'elhassani.tariq@gmail.com',
                       full_name = 'Tariq El Hassani',
                       password_hash = ?,
                       must_change_password = 1
                   WHERE id = ?""",
                (hash_password("Menara2026!"), old_daf["id"]),
            )
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (old_daf["id"],))
        else:
            existing_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            if existing_users > 0:
                conn.execute(
                    """INSERT INTO users(email, full_name, role, password_hash, must_change_password, created_at)
                       VALUES ('elhassani.tariq@gmail.com', 'Tariq El Hassani', 'DAF', ?, 1, ?)""",
                    (hash_password("Menara2026!"), now_iso()),
                )

    # Optimisation espace disque VPS : 1 seul fallback + purge fichiers staging/orphelins
    if prune_files:
        _prune_snapshots(conn)
        _cleanup_staging_dir()


def _seed_erp_if_empty(conn: sqlite3.Connection) -> None:
    ts = now_iso()
    if conn.execute("SELECT COUNT(*) FROM aged_balances").fetchone()[0] == 0:
        aged_seed = [
            ("AR", "SGTM — Chantiers Haouz", "001521004000018", 22800000, 10500000, 4200000, 1200000, 38700000, "Référence", ts),
            ("AR", "TGCC — Marrakech Centre", "001598221000034", 18400000, 8200000, 3100000, 850000, 30550000, "Référence", ts),
            ("AR", "Jet Contractors", "001644009000022", 13600000, 5800000, 2600000, 1650000, 23650000, "Référence", ts),
            ("AR", "Retenues Garantie BTP (3427)", "—", 16200000, 3900000, 2100000, 3200000, 25400000, "Référence", ts),
            ("AP", "Ciments du Sud SA", "001548291000042", 26800000, 8900000, 2450000, 0, 38150000, "Référence", ts),
            ("AP", "Acier Maghreb Négoce", "002193448000018", 15400000, 6400000, 1820000, 0, 23620000, "Référence", ts),
            ("AP", "Carrières de l'Atlas", "000984112000095", 8900000, 2800000, 620000, 0, 12320000, "Référence", ts),
        ]
        conn.executemany(
            """INSERT INTO aged_balances(
                side, tiers, ice, bucket_0_30, bucket_31_60, bucket_61_90, bucket_90_plus, total_mad, source, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            aged_seed,
        )

    if conn.execute("SELECT COUNT(*) FROM analytics_families").fetchone()[0] == 0:
        fam_seed = [
            (2026, "Poutrelles / Hourdis", 265000000, 274200000, 174900000, 178500000, ts),
            (2026, "Bordures / Pavés", 168000000, 163800000, 112560000, 111200000, ts),
            (2026, "Agglos", 112000000, 116400000, 79520000, 81900000, ts),
            (2026, "BPE", 155000000, 161500000, 113150000, 116800000, ts),
        ]
        conn.executemany(
            """INSERT INTO analytics_families(
                fiscal_year, family, ca_budget, ca_reel, cout_budget, cout_reel, updated_at
            ) VALUES (?,?,?,?,?,?,?)""",
            fam_seed,
        )


def _seed_if_empty(conn: sqlite3.Connection) -> None:
    ts = now_iso()
    _seed_erp_if_empty(conn)
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        users = [
            ("elhassani.tariq@gmail.com", "Tariq El Hassani", "DAF", hash_password("Menara2026!"), 1, ts),
            ("tresorerie@menaraprefa.ma", "S. Benali", "TRESORIER", hash_password("Menara2026!"), 0, ts),
            ("compta@menaraprefa.ma", "H. Berrada", "COMPTABLE", hash_password("Menara2026!"), 0, ts),
            ("cac@audit-maroc.ma", "Cabinet CAC", "LECTURE", hash_password("Menara2026!"), 0, ts),
        ]
        conn.executemany(
            "INSERT INTO users(email, full_name, role, password_hash, must_change_password, created_at) VALUES (?,?,?,?,?,?)",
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
                ("TransHaouz Logistique SARL", "001874502000067", "Valide (< 6 mois — Mars 2027)", "0%"),
                ("Maintenance Électro-Sud", "002641098000033", "Expirée (Oct 2026)", "100%"),
                ("Cabinet Conseil Kech (PP)", "002914552000074", "Valide (Personne Physique)", "75%"),
                ("Location Engins Tensift SARL", "001745210000059", "Attestation manquante", "100%"),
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


def delete_session(conn: sqlite3.Connection, token: str | None) -> None:
    if token:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


def update_user_password(conn: sqlite3.Connection, user_id: int, new_password: str, must_change: int = 0) -> None:
    conn.execute(
        "UPDATE users SET password_hash = ?, must_change_password = ? WHERE id = ?",
        (hash_password(new_password), int(must_change), user_id),
    )


def get_user_by_token(conn: sqlite3.Connection, token: str | None) -> dict[str, Any] | None:
    if not token:
        return None
    row = conn.execute(
        """SELECT u.id, u.email, u.full_name, u.role, u.must_change_password
           FROM sessions s JOIN users u ON u.id = s.user_id
           WHERE s.token = ? AND s.expires_at > ?""",
        (token, now_iso()),
    ).fetchone()
    if not row:
        return None
    data = dict(row)
    data["must_change_password"] = bool(data.get("must_change_password"))
    return data


def get_default_daf_user(conn: sqlite3.Connection) -> dict[str, Any]:
    row = conn.execute(
        "SELECT id, email, full_name, role, must_change_password FROM users WHERE role = 'DAF' ORDER BY id LIMIT 1"
    ).fetchone()
    data = dict(row)
    data["must_change_password"] = bool(data.get("must_change_password"))
    return data


# ---------------------------------------------------------------------------
# Snapshots, Sauvegardes SQLite WAL-safe & Réinitialisation Démo
# ---------------------------------------------------------------------------
def _slugify(value: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "_", value.strip().lower()).strip("_")
    return (s[:40] or "snapshot")


def list_db_snapshots(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT id, name, reason, file_path, size_bytes, created_by, created_at FROM db_snapshots ORDER BY id DESC"
    ).fetchall()
    result: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        item["exists"] = Path(item["file_path"]).exists()
        result.append(item)
    return result


def _prune_snapshots(conn: sqlite3.Connection) -> None:
    """Conserve strictement les N snapshots les plus récents (1 par défaut) et purge les fichiers .db orphelins."""
    max_keep = get_max_snapshots()
    old_rows = conn.execute(
        "SELECT id, file_path FROM db_snapshots ORDER BY id DESC LIMIT -1 OFFSET ?",
        (max_keep,),
    ).fetchall()
    for old in old_rows:
        try:
            p = Path(old["file_path"])
            if p.exists():
                p.unlink()
        except OSError:
            pass
        conn.execute("DELETE FROM db_snapshots WHERE id = ?", (old["id"],))

    snap_dir = get_snapshots_dir()
    if snap_dir.exists():
        keep_paths = {
            str(Path(r["file_path"]).resolve())
            for r in conn.execute("SELECT file_path FROM db_snapshots").fetchall()
        }
        for f in snap_dir.glob("*.db"):
            try:
                if str(f.resolve()) not in keep_paths:
                    f.unlink(missing_ok=True)
            except OSError:
                pass


def create_db_snapshot(name: str, reason: str = "Manuel", created_by: str = "Système") -> dict[str, Any]:
    """Crée un snapshot SQLite cohérent à chaud via sqlite3.Connection.backup() (purge auto selon MENARA_MAX_SNAPSHOTS)."""
    db_path = get_db_path()
    snap_dir = get_snapshots_dir()
    snap_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    rand = secrets.token_hex(3)
    filename = f"{stamp}_{rand}_{_slugify(name)}.db"
    snap_path = snap_dir / filename

    src_conn = sqlite3.connect(str(db_path), timeout=15.0)
    dst_conn = sqlite3.connect(str(snap_path), timeout=15.0)
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()

    size_bytes = snap_path.stat().st_size if snap_path.exists() else 0
    ts = now_iso()

    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO db_snapshots(name, reason, file_path, size_bytes, created_by, created_at)
               VALUES (?,?,?,?,?,?)""",
            (name.strip() or "Snapshot SQLite", reason.strip() or "Manuel", str(snap_path), size_bytes, created_by, ts),
        )
        snap_id = cur.lastrowid

        # Purge immédiate pour ne garder que le nombre maximal de fallbacks (1 par défaut)
        _prune_snapshots(conn)

        return {
            "id": snap_id,
            "name": name.strip() or "Snapshot SQLite",
            "reason": reason.strip() or "Manuel",
            "file_path": str(snap_path),
            "size_bytes": size_bytes,
            "created_by": created_by,
            "created_at": ts,
            "exists": True,
        }


def export_db_snapshot_bytes() -> bytes:
    """Exporte une copie SQLite cohérente WAL-safe en mémoire."""
    db_path = get_db_path()
    fd, tmp_name = tempfile.mkstemp(suffix=".db", prefix="menara_backup_")
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        src = sqlite3.connect(str(db_path), timeout=15.0)
        dst = sqlite3.connect(str(tmp_path), timeout=15.0)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        return tmp_path.read_bytes()
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass


def restore_db_snapshot(snapshot_id: int, current_token: str | None, user: dict[str, Any]) -> dict[str, Any]:
    """Restaure un snapshot SQLite en préservant db_snapshots, la session active et le mot de passe courant."""
    with get_conn() as conn:
        snap_row = conn.execute("SELECT * FROM db_snapshots WHERE id = ?", (snapshot_id,)).fetchone()
        if not snap_row:
            raise ValueError("Snapshot introuvable.")
        snap_info = dict(snap_row)
        snap_path = Path(snap_info["file_path"])
        if not snap_path.exists():
            raise ValueError("Fichier snapshot absent sur le disque.")

        saved_snapshots = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name, reason, file_path, size_bytes, created_by, created_at FROM db_snapshots ORDER BY id ASC"
            ).fetchall()
        ]
        saved_user = dict(
            conn.execute(
                "SELECT id, email, full_name, role, password_hash, must_change_password, created_at FROM users WHERE id = ?",
                (user["id"],),
            ).fetchone()
        )
        saved_session = None
        if current_token:
            s_row = conn.execute(
                "SELECT token, user_id, expires_at FROM sessions WHERE token = ?",
                (current_token,),
            ).fetchone()
            if s_row:
                saved_session = dict(s_row)
        cs_row = conn.execute("SELECT * FROM copilot_settings WHERE id = 1").fetchone()
        saved_copilot_settings = dict(cs_row) if cs_row else None

    # Restauration à chaud WAL-safe
    db_path = get_db_path()
    src = sqlite3.connect(str(snap_path), timeout=15.0)
    dst = sqlite3.connect(str(db_path), timeout=15.0)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()

    with get_conn() as conn:
        _ensure_schema_migrations(conn, prune_files=False)

        # Restaurer l'historique complet des snapshots puis appliquer la politique de rétention
        conn.execute("DELETE FROM db_snapshots")
        conn.executemany(
            """INSERT INTO db_snapshots(id, name, reason, file_path, size_bytes, created_by, created_at)
               VALUES (?,?,?,?,?,?,?)""",
            [
                (s["id"], s["name"], s["reason"], s["file_path"], s["size_bytes"], s["created_by"], s["created_at"])
                for s in saved_snapshots
            ],
        )
        _prune_snapshots(conn)

        # Préserver la configuration chiffrée Copilot (Gemini + Local)
        if saved_copilot_settings:
            conn.execute(
                """INSERT INTO copilot_settings(
                       id, api_key_enc, model, daily_limit,
                       provider, local_base_url, local_model, local_api_key_enc, local_private_context,
                       updated_at, updated_by
                   )
                   VALUES (1,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(id) DO UPDATE SET
                     api_key_enc=excluded.api_key_enc, model=excluded.model,
                     daily_limit=excluded.daily_limit,
                     provider=excluded.provider,
                     local_base_url=excluded.local_base_url,
                     local_model=excluded.local_model,
                     local_api_key_enc=excluded.local_api_key_enc,
                     local_private_context=excluded.local_private_context,
                     updated_at=excluded.updated_at, updated_by=excluded.updated_by""",
                (
                    saved_copilot_settings.get("api_key_enc", ""),
                    saved_copilot_settings.get("model", "gemini-3.8-flash"),
                    saved_copilot_settings.get("daily_limit", 50),
                    saved_copilot_settings.get("provider", "gemini"),
                    saved_copilot_settings.get("local_base_url", ""),
                    saved_copilot_settings.get("local_model", ""),
                    saved_copilot_settings.get("local_api_key_enc", ""),
                    int(bool(saved_copilot_settings.get("local_private_context", 0))),
                    saved_copilot_settings["updated_at"],
                    saved_copilot_settings["updated_by"],
                ),
            )

        # Préserver le mot de passe et le statut must_change_password de l'utilisateur courant
        existing_u = conn.execute(
            "SELECT id FROM users WHERE lower(email) = lower(?)",
            (saved_user["email"],),
        ).fetchone()
        if existing_u:
            target_uid = existing_u["id"]
            conn.execute(
                """UPDATE users
                   SET full_name = ?, role = ?, password_hash = ?, must_change_password = ?
                   WHERE id = ?""",
                (
                    saved_user["full_name"],
                    saved_user["role"],
                    saved_user["password_hash"],
                    saved_user["must_change_password"],
                    target_uid,
                ),
            )
        else:
            cur_u = conn.execute(
                """INSERT INTO users(email, full_name, role, password_hash, must_change_password, created_at)
                   VALUES (?,?,?,?,?,?)""",
                (
                    saved_user["email"],
                    saved_user["full_name"],
                    saved_user["role"],
                    saved_user["password_hash"],
                    saved_user["must_change_password"],
                    saved_user["created_at"],
                ),
            )
            target_uid = cur_u.lastrowid

        # Préserver la session active
        if saved_session:
            conn.execute(
                """INSERT INTO sessions(token, user_id, expires_at) VALUES (?,?,?)
                   ON CONFLICT(token) DO UPDATE SET user_id=excluded.user_id, expires_at=excluded.expires_at""",
                (saved_session["token"], target_uid, saved_session["expires_at"]),
            )

        log_audit(
            conn,
            user,
            "RESTORE_SNAPSHOT",
            "BACKUP",
            {"snapshot_id": snapshot_id, "name": snap_info["name"]},
        )

    _checkpoint_wal()
    return snap_info


def reset_to_demo_state(current_token: str | None, user: dict[str, Any]) -> dict[str, Any]:
    """Crée un snapshot auto puis réinitialise uniquement les tables métier (users, sessions, db_snapshots conservés)."""
    auto_snap = create_db_snapshot(
        name="Avant réinitialisation démo",
        reason="Auto (Reset démo)",
        created_by=user["full_name"],
    )
    business_tables = (
        "btp_contracts",
        "lcn_portfolio",
        "fixed_assets",
        "bank_facilities",
        "aged_balances",
        "analytics_families",
        "vault_documents",
        "bank_transactions",
        "bank_statements",
        "trial_balance_lines",
        "documents",
        "account_mappings",
        "ras_vendors",
        "recu_entries",
        "org_tasks",
        "week_schedule",
        "daily_cash",
        "scenarios",
        "monthly_closes",
        "audit_logs",
    )
    with get_conn() as conn:
        for row in conn.execute("SELECT stored_path FROM vault_documents").fetchall():
            try:
                Path(row["stored_path"]).unlink(missing_ok=True)
            except OSError:
                pass
        for tbl in business_tables:
            conn.execute(f"DELETE FROM {tbl}")
        _seed_if_empty(conn)
        ts_bf = now_iso()
        conn.executemany(
            """
            INSERT INTO bank_facilities(bank_code, bank_name, cgnc_code, fc_used, fc_cap, lcn_used, lcn_cap, cautions, rate_pct, updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            [
                ("AWB", "Attijariwafa Bank", "514101", 8000000.0, 25000000.0, 12000000.0, 30000000.0, 18500000.0, 5.25, ts_bf),
                ("BCP", "Banque Centrale Populaire", "514102", 4000000.0, 20000000.0, 6000000.0, 15000000.0, 9200000.0, 5.45, ts_bf),
            ],
        )
        from backend.btp import seed_sprint_c_if_empty
        seed_sprint_c_if_empty(conn, ts_bf)
        log_audit(
            conn,
            user,
            "RESET_DEMO_DATA",
            "BACKUP",
            {"auto_snapshot_id": auto_snap["id"], "auto_snapshot_name": auto_snap["name"]},
        )
    _checkpoint_wal()
    return auto_snap


# ---------------------------------------------------------------------------
# Copilot IA DAF — Chiffrement clé API, Réglages, Usage & Historique borné
# ---------------------------------------------------------------------------
DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"
ALLOWED_COPILOT_PROVIDERS = ("gemini", "local")
ALLOWED_GEMINI_MODELS = ("gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.6-flash")
LEGACY_GEMINI_MODEL_MAP = {
    "gemini-2.0-flash": "gemini-3.8-flash",
    "gemini-2.5-pro": "gemini-3.8-flash",
    "gemini-2.5-flash": "gemini-3.5-flash-lite",
}
MAX_COPILOT_THREADS = 5
MAX_COPILOT_MESSAGES = 40


def normalize_gemini_model(model: str | None) -> str:
    """Convertit automatiquement les anciens IDs Gemini 2.0/2.5 vers leurs successeurs Gemini 3.x."""
    cleaned = (model or DEFAULT_GEMINI_MODEL).strip()
    if cleaned in LEGACY_GEMINI_MODEL_MAP:
        return LEGACY_GEMINI_MODEL_MAP[cleaned]
    return cleaned


def _get_copilot_secret() -> bytes:
    """Clé maîtresse 32 octets stockée hors dépôt (0600) pour chiffrer la clé Gemini en SQLite."""
    secret_path = get_db_path().parent / ".copilot_secret"
    secret_path.parent.mkdir(parents=True, exist_ok=True)
    if secret_path.exists():
        raw = secret_path.read_bytes()
        if len(raw) >= 32:
            return raw[:32]
    key = secrets.token_bytes(32)
    fd = os.open(str(secret_path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, key)
    finally:
        os.close(fd)
    return key


def _ctr_keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < length:
        block = hashlib.sha256(key + nonce + counter.to_bytes(4, "big")).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])


def encrypt_secret(plaintext: str) -> str:
    """Chiffrement authentifié stdlib (SHA-256 CTR + HMAC-SHA256)."""
    if not plaintext:
        return ""
    key = _get_copilot_secret()
    nonce = secrets.token_bytes(16)
    pt = plaintext.encode("utf-8")
    ks = _ctr_keystream(key, nonce, len(pt))
    ct = bytes(a ^ b for a, b in zip(pt, ks))
    mac = hmac.new(key, b"v1:" + nonce + ct, hashlib.sha256).digest()
    return "v1:" + ":".join(
        base64.urlsafe_b64encode(part).decode("ascii") for part in (nonce, ct, mac)
    )


def decrypt_secret(ciphertext: str) -> str:
    if not ciphertext or not ciphertext.startswith("v1:"):
        return ""
    try:
        _, nonce_b64, ct_b64, mac_b64 = ciphertext.split(":", 3)
        nonce = base64.urlsafe_b64decode(nonce_b64.encode("ascii"))
        ct = base64.urlsafe_b64decode(ct_b64.encode("ascii"))
        mac = base64.urlsafe_b64decode(mac_b64.encode("ascii"))
    except Exception:
        return ""
    key = _get_copilot_secret()
    expected = hmac.new(key, b"v1:" + nonce + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(mac, expected):
        return ""
    ks = _ctr_keystream(key, nonce, len(ct))
    pt = bytes(a ^ b for a, b in zip(ct, ks))
    try:
        return pt.decode("utf-8")
    except UnicodeDecodeError:
        return ""


def mask_api_key(key: str) -> str:
    if not key:
        return ""
    if len(key) <= 10:
        return "••••" + key[-2:]
    return f"{key[:4]}••••{key[-4:]}"


def _today_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def resolve_gemini_api_key(conn: sqlite3.Connection) -> tuple[str, str]:
    """Retourne (api_key, source) avec priorité UI chiffrée puis variable env GEMINI_API_KEY."""
    row = conn.execute("SELECT api_key_enc FROM copilot_settings WHERE id = 1").fetchone()
    if row and row["api_key_enc"]:
        dec = decrypt_secret(row["api_key_enc"])
        if dec:
            return dec, "ui"
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_key:
        return env_key, "env"
    return "", "none"


def get_copilot_usage_today(conn: sqlite3.Connection) -> dict[str, Any]:
    today = _today_utc()
    row = conn.execute(
        "SELECT request_count, input_tokens, output_tokens FROM copilot_usage WHERE usage_date = ?",
        (today,),
    ).fetchone()
    if not row:
        return {"date": today, "requests": 0, "input_tokens": 0, "output_tokens": 0}
    return {
        "date": today,
        "requests": int(row["request_count"]),
        "input_tokens": int(row["input_tokens"]),
        "output_tokens": int(row["output_tokens"]),
    }


def record_copilot_usage(conn: sqlite3.Connection, input_tokens: int = 0, output_tokens: int = 0) -> None:
    today = _today_utc()
    conn.execute(
        """INSERT INTO copilot_usage(usage_date, request_count, input_tokens, output_tokens)
           VALUES (?, 1, ?, ?)
           ON CONFLICT(usage_date) DO UPDATE SET
             request_count = request_count + 1,
             input_tokens = input_tokens + excluded.input_tokens,
             output_tokens = output_tokens + excluded.output_tokens""",
        (today, max(0, int(input_tokens)), max(0, int(output_tokens))),
    )
    cutoff = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%d")
    conn.execute("DELETE FROM copilot_usage WHERE usage_date < ?", (cutoff,))


def resolve_local_api_key(conn: sqlite3.Connection) -> tuple[str, str]:
    """Retourne (local_api_key, source) déchiffré depuis copilot_settings."""
    row = conn.execute("SELECT local_api_key_enc FROM copilot_settings WHERE id = 1").fetchone()
    if row and row["local_api_key_enc"]:
        dec = decrypt_secret(row["local_api_key_enc"])
        if dec:
            return dec, "ui"
    return "", "none"


def get_copilot_settings(conn: sqlite3.Connection) -> dict[str, Any]:
    row = conn.execute(
        """SELECT model, daily_limit, provider, local_base_url, local_model,
                  local_private_context, updated_at, updated_by
           FROM copilot_settings WHERE id = 1"""
    ).fetchone()
    raw_model = normalize_gemini_model(row["model"]) if row else DEFAULT_GEMINI_MODEL
    model = raw_model if raw_model in ALLOWED_GEMINI_MODELS else DEFAULT_GEMINI_MODEL
    daily_limit = int(row["daily_limit"]) if row else 50
    provider = row["provider"] if (row and row["provider"] in ALLOWED_COPILOT_PROVIDERS) else "gemini"
    local_base_url = (row["local_base_url"] or "").strip() if row else ""
    local_model = (row["local_model"] or "").strip() if row else ""
    local_private_context = bool(row["local_private_context"]) if row else False
    key, source = resolve_gemini_api_key(conn)
    local_key, local_key_src = resolve_local_api_key(conn)
    return {
        "provider": provider,
        "allowed_providers": list(ALLOWED_COPILOT_PROVIDERS),
        "model": model,
        "allowed_models": list(ALLOWED_GEMINI_MODELS),
        "daily_limit": daily_limit,
        "has_api_key": bool(key),
        "key_source": source,
        "key_masked": mask_api_key(key),
        "local_base_url": local_base_url,
        "local_model": local_model,
        "has_local_config": bool(local_base_url and local_model),
        "has_local_api_key": bool(local_key),
        "local_key_source": local_key_src,
        "local_key_masked": mask_api_key(local_key),
        "local_private_context": local_private_context,
        "max_threads": MAX_COPILOT_THREADS,
        "max_messages": MAX_COPILOT_MESSAGES,
        "updated_at": row["updated_at"] if row else None,
        "updated_by": row["updated_by"] if row else None,
        "usage_today": get_copilot_usage_today(conn),
    }


def save_copilot_settings(
    conn: sqlite3.Connection,
    *,
    updated_by: str,
    model: str | None = None,
    daily_limit: int | None = None,
    api_key: str | None = None,
    clear_key: bool = False,
    provider: str | None = None,
    local_base_url: str | None = None,
    local_model: str | None = None,
    local_api_key: str | None = None,
    clear_local_key: bool = False,
    local_private_context: bool | None = None,
) -> dict[str, Any]:
    cur = conn.execute(
        """SELECT api_key_enc, model, daily_limit, provider, local_base_url,
                  local_model, local_api_key_enc, local_private_context
           FROM copilot_settings WHERE id = 1"""
    ).fetchone()

    cur_model = cur["model"] if cur else DEFAULT_GEMINI_MODEL
    model_clean = normalize_gemini_model(model if model is not None else cur_model)
    if model_clean not in ALLOWED_GEMINI_MODELS:
        raise ValueError(f"Modèle Gemini non supporté : {model_clean}")

    limit_raw = daily_limit if daily_limit is not None else (int(cur["daily_limit"]) if cur else 50)
    limit_clean = max(0, min(5000, int(limit_raw)))

    api_key_enc = cur["api_key_enc"] if cur else ""
    if clear_key:
        api_key_enc = ""
    elif api_key is not None and api_key.strip():
        api_key_enc = encrypt_secret(api_key.strip())

    cur_provider = cur["provider"] if cur else "gemini"
    provider_clean = (provider if provider is not None else cur_provider).strip().lower()
    if provider_clean not in ALLOWED_COPILOT_PROVIDERS:
        raise ValueError(f"Fournisseur Copilot non supporté : {provider_clean}")

    url_clean = (local_base_url.strip() if local_base_url is not None else (cur["local_base_url"] if cur else "")).rstrip("/")
    local_model_clean = (local_model.strip()[:160] if local_model is not None else (cur["local_model"] if cur else ""))

    local_api_key_enc = cur["local_api_key_enc"] if cur else ""
    if clear_local_key:
        local_api_key_enc = ""
    elif local_api_key is not None and local_api_key.strip():
        local_api_key_enc = encrypt_secret(local_api_key.strip())

    priv_clean = (
        int(bool(local_private_context))
        if local_private_context is not None
        else (int(bool(cur["local_private_context"])) if cur else 0)
    )

    conn.execute(
        """INSERT INTO copilot_settings(
               id, api_key_enc, model, daily_limit,
               provider, local_base_url, local_model, local_api_key_enc, local_private_context,
               updated_at, updated_by
           )
           VALUES (1,?,?,?,?,?,?,?,?,?,?)
           ON CONFLICT(id) DO UPDATE SET
             api_key_enc=excluded.api_key_enc,
             model=excluded.model,
             daily_limit=excluded.daily_limit,
             provider=excluded.provider,
             local_base_url=excluded.local_base_url,
             local_model=excluded.local_model,
             local_api_key_enc=excluded.local_api_key_enc,
             local_private_context=excluded.local_private_context,
             updated_at=excluded.updated_at,
             updated_by=excluded.updated_by""",
        (
            api_key_enc,
            model_clean,
            limit_clean,
            provider_clean,
            url_clean,
            local_model_clean,
            local_api_key_enc,
            priv_clean,
            now_iso(),
            updated_by,
        ),
    )
    return get_copilot_settings(conn)


def _prune_copilot_threads(conn: sqlite3.Connection, user_id: int) -> None:
    old = conn.execute(
        "SELECT id FROM copilot_threads WHERE user_id = ? ORDER BY updated_at DESC, id DESC LIMIT -1 OFFSET ?",
        (user_id, MAX_COPILOT_THREADS),
    ).fetchall()
    for r in old:
        conn.execute("DELETE FROM copilot_threads WHERE id = ?", (r["id"],))


def list_copilot_threads(conn: sqlite3.Connection, user_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        """SELECT t.id, t.title, t.context_tag, t.created_at, t.updated_at,
                  (SELECT COUNT(*) FROM copilot_messages m WHERE m.thread_id = t.id) AS message_count
           FROM copilot_threads t
           WHERE t.user_id = ?
           ORDER BY t.updated_at DESC, t.id DESC
           LIMIT ?""",
        (user_id, MAX_COPILOT_THREADS),
    ).fetchall()
    return [dict(r) for r in rows]


def create_copilot_thread(conn: sqlite3.Connection, user_id: int, title: str, context_tag: str = "general") -> dict[str, Any]:
    ts = now_iso()
    clean_title = (title or "Nouvelle analyse DAF").strip()[:70] or "Nouvelle analyse DAF"
    clean_tag = (context_tag or "general").strip()[:32] or "general"
    cur = conn.execute(
        "INSERT INTO copilot_threads(user_id, title, context_tag, created_at, updated_at) VALUES (?,?,?,?,?)",
        (user_id, clean_title, clean_tag, ts, ts),
    )
    tid = cur.lastrowid
    _prune_copilot_threads(conn, user_id)
    return {
        "id": tid,
        "title": clean_title,
        "context_tag": clean_tag,
        "created_at": ts,
        "updated_at": ts,
        "message_count": 0,
    }


def get_copilot_messages(conn: sqlite3.Connection, thread_id: int, user_id: int) -> list[dict[str, Any]]:
    owner = conn.execute("SELECT id FROM copilot_threads WHERE id = ? AND user_id = ?", (thread_id, user_id)).fetchone()
    if not owner:
        raise ValueError("Fil de conversation introuvable.")
    rows = conn.execute(
        "SELECT id, thread_id, role, content, meta_json, created_at FROM copilot_messages WHERE thread_id = ? ORDER BY id ASC",
        (thread_id,),
    ).fetchall()
    out: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        try:
            item["meta"] = json.loads(item.pop("meta_json") or "{}")
        except json.JSONDecodeError:
            item["meta"] = {}
        out.append(item)
    return out


def append_copilot_message(
    conn: sqlite3.Connection,
    thread_id: int,
    role: str,
    content: str,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ts = now_iso()
    meta_str = json.dumps(meta or {}, ensure_ascii=False)
    cur = conn.execute(
        "INSERT INTO copilot_messages(thread_id, role, content, meta_json, created_at) VALUES (?,?,?,?,?)",
        (thread_id, role, content, meta_str, ts),
    )
    mid = cur.lastrowid
    conn.execute("UPDATE copilot_threads SET updated_at = ? WHERE id = ?", (ts, thread_id))
    old = conn.execute(
        "SELECT id FROM copilot_messages WHERE thread_id = ? ORDER BY id DESC LIMIT -1 OFFSET ?",
        (thread_id, MAX_COPILOT_MESSAGES),
    ).fetchall()
    for r in old:
        conn.execute("DELETE FROM copilot_messages WHERE id = ?", (r["id"],))
    return {
        "id": mid,
        "thread_id": thread_id,
        "role": role,
        "content": content,
        "meta": meta or {},
        "created_at": ts,
    }


def delete_copilot_thread(conn: sqlite3.Connection, thread_id: int, user_id: int) -> bool:
    cur = conn.execute("DELETE FROM copilot_threads WHERE id = ? AND user_id = ?", (thread_id, user_id))
    return cur.rowcount > 0


