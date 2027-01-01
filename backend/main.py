"""Application FastAPI principale — Cockpit Exécutif DAF Menara Préfa Global (MVP Phase 2)."""
from __future__ import annotations

import json
import os
import re
import secrets
from copy import deepcopy
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.banks import (
    BANK_TEST_KIT_SPECS,
    compute_bank_13s_actuals,
    get_bank_test_kit_file,
    parse_bank_statement,
    score_bank_matches,
)
from backend.copilot import (
    _sanitize_pilot_overrides,
    answer_copilot,
    detect_local_models,
    get_ollama_pull_status,
    run_copilot_turn,
    run_local_copilot_turn,
    start_ollama_pull,
    test_gemini_connection,
    test_local_connection,
    validate_local_base_url,
)
from backend.db import (
    UPLOADS_DIR,
    append_copilot_message,
    create_copilot_thread,
    create_db_snapshot,
    create_session,
    delete_copilot_thread,
    delete_session,
    export_db_snapshot_bytes,
    get_conn,
    get_copilot_messages,
    get_copilot_settings,
    get_max_snapshots,
    get_user_by_token,
    hash_password,
    init_db,
    list_copilot_threads,
    list_db_snapshots,
    log_audit,
    normalize_gemini_model,
    now_iso,
    record_copilot_usage,
    reset_to_demo_state,
    resolve_gemini_api_key,
    resolve_local_api_key,
    restore_db_snapshot,
    save_copilot_settings,
    update_user_password,
    verify_password,
)
from backend.engine import (
    BASE_H13S,
    BASE_PILOTES,
    SCENARIO_PRESETS,
    compute_13s,
    compute_60m,
    compute_controls,
    compute_impact_vs_central,
    compute_morning_alerts,
)
from backend.exporters import (
    build_default_executive_summary,
    export_cgnc_csv,
    export_cgnc_xlsx,
    export_conseil_pptx,
    export_dossier_banque_pptx,
    export_loi6921_csv,
    export_pack_conseil_html,
    export_simpl_tva_csv,
)
from backend.fixtures import TEST_KIT_SPECS, get_test_kit_file
from backend.importers import parse_csv_balance, parse_pdf_file, parse_xlsx_file
from backend.erp import (
    ERP_TEST_KIT_SPECS,
    compute_aged_summary,
    compute_families_analytics,
    generate_erp_key,
    get_erp_test_kit_file,
    hash_erp_key,
    parse_erp_csv,
)
from backend.vault import (
    VAULT_QUOTA_BYTES,
    VAULT_TEST_KIT_SPECS,
    compute_vault_quota,
    export_vault_zip,
    extract_vault_fields,
    get_vault_dir,
    get_vault_test_kit_file,
)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
STAGING_DIR = UPLOADS_DIR / "_staging"
SESSION_COOKIE = "menara_session"

app = FastAPI(title="Menara Préfa Global — Cockpit Exécutif DAF (CGNC v2)", version="2.9.0")

_LOGIN_FAILURES: dict[str, list[float]] = {}


@app.middleware("http")
async def _security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


@app.on_event("startup")
def _startup() -> None:
    init_db()
    STAGING_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Auth & RBAC Helpers
# ---------------------------------------------------------------------------
def _extract_token(request: Request, x_auth_token: str | None) -> str | None:
    if x_auth_token and x_auth_token.strip():
        return x_auth_token.strip()
    cookie_val = request.cookies.get(SESSION_COOKIE)
    if cookie_val and cookie_val.strip():
        return cookie_val.strip()
    return None


def _is_https_request(request: Request | None) -> bool:
    if request is None:
        return False
    proto = (request.headers.get("x-forwarded-proto") or "").split(",")[0].strip().lower()
    return proto == "https" or request.url.scheme == "https"


def _set_session_cookie(response: Response, token: str, request: Request | None = None) -> None:
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        httponly=True,
        secure=_is_https_request(request),
        samesite="lax",
        path="/",
        max_age=604800,
    )


def get_current_user(
    request: Request,
    x_auth_token: str | None = Header(default=None),
) -> dict[str, Any]:
    token = _extract_token(request, x_auth_token)
    if not token:
        raise HTTPException(status_code=401, detail="Authentification requise.")
    with get_conn() as conn:
        user = get_user_by_token(conn, token)
        if not user:
            raise HTTPException(status_code=401, detail="Session expirée ou invalide.")
        return user


def require_write(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    if user["role"] == "LECTURE":
        raise HTTPException(status_code=403, detail="Rôle Lecture seule (CAC) : modification non autorisée.")
    return user


def require_daf(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    if user["role"] != "DAF":
        raise HTTPException(status_code=403, detail="Action réservée au profil DAF.")
    return user


def require_treasury_write(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    if user["role"] not in ("DAF", "TRESORIER"):
        raise HTTPException(status_code=403, detail="Action réservée aux profils DAF ou Trésorier.")
    return user


# ---------------------------------------------------------------------------
# Pydantic Models
# ---------------------------------------------------------------------------
class LoginReq(BaseModel):
    email: str
    password: str


class RoleSwitchReq(BaseModel):
    email: str


class ChangePasswordReq(BaseModel):
    current_password: str
    new_password: str


class CreateUserReq(BaseModel):
    email: str
    full_name: str
    role: str
    password: str


class SnapshotCreateReq(BaseModel):
    name: str
    reason: str = "Manuel"


class ScenarioPatchReq(BaseModel):
    pilotes: dict[str, Any] | None = None
    h13s: dict[str, Any] | None = None
    ar_profile: dict[str, Any] | None = None
    ap_profile: dict[str, Any] | None = None
    budget_2026: dict[str, Any] | None = None
    reconcil: dict[str, Any] | None = None


class ScenarioCloneReq(BaseModel):
    name: str


class ScenarioPresetReq(BaseModel):
    preset_id: str


class ScenarioSimulateSaveReq(BaseModel):
    name: str
    sim_ciment: float = 0.0
    sim_acier: float = 0.0
    sim_gasoil: float = 0.0
    sim_vol_prix: float = 0.0
    sim_dso_delta: float = 0.0
    sim_dpo_delta: float = 0.0


class OnboardingQuickInitReq(BaseModel):
    ca_annuel: float
    marge_matieres_pct: float
    masse_salariale_mensuelle: float
    awb_matin: float
    bcp_matin: float
    lignes_autorisees: float
    dso: float
    dio: float
    dpo: float
    dette_init: float


class DailyPatchReq(BaseModel):
    awb_matin: float | None = None
    bcp_matin: float | None = None
    caisse_matin: float | None = None
    lcn_remise_jour: float | None = None
    virements_attente: float | None = None


class ScheduleCreateReq(BaseModel):
    due_date: str
    tiers: str
    ice: str = "—"
    anciennete: str = "J+0"
    nature: str
    banque: str = "AWB"
    montant: float
    is_in: bool = False
    is_loi69: bool = False


class TaskCreateReq(BaseModel):
    cadence: str
    echeance: str
    pole: str
    tache: str
    responsable: str


class RecuUpsertReq(BaseModel):
    module: str
    year: int = 2026
    period_index: int
    amount_mad: float | None = None


class MappingCreateReq(BaseModel):
    internal_code: str
    label: str
    official_cgnc: str
    audit_note: str = ""


class CommitImportReq(BaseModel):
    preview_id: str
    fiscal_year: str = "2026"
    apply_pilotes: bool = True
    new_mappings: list[MappingCreateReq] = []
    allow_unbalanced: bool = False


class CopilotReq(BaseModel):
    question: str
    thread_id: int | None = None
    context_tag: str = "general"
    context_note: str = ""


class CopilotSettingsReq(BaseModel):
    provider: str | None = None
    model: str | None = None
    daily_limit: int | None = None
    api_key: str | None = None
    clear_key: bool = False
    local_base_url: str | None = None
    local_model: str | None = None
    local_api_key: str | None = None
    clear_local_key: bool = False
    local_private_context: bool | None = None


class CopilotTestReq(BaseModel):
    provider: str | None = None
    api_key: str | None = None
    model: str | None = None
    local_base_url: str | None = None
    local_model: str | None = None
    local_api_key: str | None = None


class CopilotLocalDetectReq(BaseModel):
    local_base_url: str | None = None
    local_api_key: str | None = None


class CopilotLocalPullReq(BaseModel):
    local_base_url: str | None = None
    model: str
    local_api_key: str | None = None


class CopilotThreadReq(BaseModel):
    title: str = "Nouvelle analyse DAF"
    context_tag: str = "general"


class CopilotApplyActionReq(BaseModel):
    action_type: str
    title: str = ""
    payload: dict[str, Any] = {}


class CloseLockReq(BaseModel):
    comment: str = ""


class BankReconcileReq(BaseModel):
    transaction_id: int
    schedule_id: int | None = None
    action: str = "match"  # match | ignore | unmatch


class BankBulkReconcileReq(BaseModel):
    min_score: int = 90


class ConseilPptxReq(BaseModel):
    executive_summary: str = ""
    stress_id: str = "ref"


class ErpKeyCreateReq(BaseModel):
    label: str = "Connecteur ERP Menara"


class ErpIngestReq(BaseModel):
    source: str = "ERP Webhook"
    aged_balances: list[dict[str, Any]] | None = None
    analytics_families: list[dict[str, Any]] | None = None


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------
def _get_active_scenario_row(conn) -> dict[str, Any]:
    row = conn.execute("SELECT * FROM scenarios WHERE is_active = 1 ORDER BY id LIMIT 1").fetchone()
    if not row:
        row = conn.execute("SELECT * FROM scenarios ORDER BY id LIMIT 1").fetchone()
    return dict(row)


def _deserialize_scenario(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "slug": row["slug"],
        "name": row["name"],
        "is_active": bool(row["is_active"]),
        "is_preset": bool(row["is_preset"]),
        "pilotes": json.loads(row["pilotes_json"]),
        "h13s": json.loads(row["h13s_json"]),
        "ar_profile": json.loads(row["ar_profile_json"]),
        "ap_profile": json.loads(row["ap_profile_json"]),
        "budget_2026": json.loads(row["budget_2026_json"]),
        "reconcil": json.loads(row["reconcil_json"]),
        "updated_at": row["updated_at"],
        "updated_by": row["updated_by"],
    }


def _load_recu_arrays(conn) -> dict[str, list[float | None]]:
    tva: list[float | None] = [None] * 12
    paie: list[float | None] = [None] * 12
    is_ac: list[float | None] = [None] * 4
    for r in conn.execute("SELECT module, period_index, amount_mad FROM recu_entries WHERE year = 2026").fetchall():
        idx = int(r["period_index"])
        if r["module"] == "tva" and 0 <= idx < 12:
            tva[idx] = r["amount_mad"]
        elif r["module"] == "paie" and 0 <= idx < 12:
            paie[idx] = r["amount_mad"]
        elif r["module"] == "is" and 0 <= idx < 4:
            is_ac[idx] = r["amount_mad"]
    return {"tva": tva, "paie": paie, "is": is_ac}


def _load_monthly_closes(conn, year: int = 2026) -> tuple[list[dict[str, Any]], dict[int, dict[str, Any]]]:
    rows = conn.execute(
        "SELECT year, month_index, status, comment, snapshot_json, closed_by, closed_at FROM monthly_closes WHERE year = ? ORDER BY month_index ASC",
        (year,),
    ).fetchall()
    closes: list[dict[str, Any]] = []
    frozen_map: dict[int, dict[str, Any]] = {}
    for r in rows:
        snap = {}
        try:
            snap = json.loads(r["snapshot_json"] or "{}")
        except json.JSONDecodeError:
            snap = {}
        item = {
            "year": int(r["year"]),
            "month_index": int(r["month_index"]),
            "status": r["status"],
            "comment": r["comment"] or "",
            "snapshot": snap,
            "closed_by": r["closed_by"],
            "closed_at": r["closed_at"],
        }
        closes.append(item)
        if r["status"] == "CLOSED" and isinstance(snap, dict) and snap.get("ca") is not None:
            frozen_map[int(r["month_index"])] = snap
    return closes, frozen_map


def _build_workspace_payload(conn, user: dict[str, Any], stress_id: str = "ref") -> dict[str, Any]:
    active_sc = _deserialize_scenario(_get_active_scenario_row(conn))
    scenarios_list = [
        {"id": r["id"], "slug": r["slug"], "name": r["name"], "is_active": bool(r["is_active"]), "is_preset": bool(r["is_preset"])}
        for r in conn.execute("SELECT id, slug, name, is_active, is_preset FROM scenarios ORDER BY is_preset DESC, id ASC").fetchall()
    ]
    daily = dict(conn.execute("SELECT * FROM daily_cash WHERE id = 1").fetchone())
    week_schedule = [dict(r) for r in conn.execute("SELECT * FROM week_schedule ORDER BY id ASC").fetchall()]
    org_tasks: dict[str, list[dict[str, Any]]] = {"journalier": [], "mensuel": [], "trimestriel": [], "annuel": []}
    for r in conn.execute("SELECT * FROM org_tasks ORDER BY id ASC").fetchall():
        org_tasks[r["cadence"]].append(dict(r))

    recu = _load_recu_arrays(conn)
    monthly_closes, frozen_map = _load_monthly_closes(conn, 2026)
    ras_vendors = [dict(r) for r in conn.execute("SELECT * FROM ras_vendors ORDER BY id ASC").fetchall()]
    mappings = [dict(r) for r in conn.execute("SELECT * FROM account_mappings ORDER BY id ASC").fetchall()]
    documents = [dict(r) for r in conn.execute("SELECT * FROM documents ORDER BY id DESC").fetchall()]
    tb_count = int(conn.execute("SELECT COUNT(*) FROM trial_balance_lines").fetchone()[0])
    is_daf_user = user.get("role") == "DAF"
    is_readonly = user.get("role") == "LECTURE"
    audit_logs = (
        []
        if is_readonly
        else [dict(r) for r in conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 40").fetchall()]
    )
    users_list = (
        [
            {**dict(r), "must_change_password": bool(r["must_change_password"])}
            for r in conn.execute("SELECT id, email, full_name, role, must_change_password FROM users ORDER BY id ASC").fetchall()
        ]
        if is_daf_user
        else [{k: user[k] for k in ("id", "email", "full_name", "role") if k in user}]
    )
    snapshots = list_db_snapshots(conn)

    model = compute_60m(active_sc["pilotes"], frozen_months=frozen_map)
    scenario_ratios: dict[str, dict[str, Any]] = {}
    for sk in ("prudent", "central", "ambitieux"):
        sc_pilotes = {**active_sc["pilotes"], **SCENARIO_PRESETS[sk]}
        sc_m = compute_60m(sc_pilotes, frozen_months=frozen_map)
        scenario_ratios[sk] = {yr: sc_m[yr]["ratios"] for yr in sc_m}
    plan13_ref = compute_13s(model, daily, active_sc["h13s"], "ref")
    plan13_comb = compute_13s(model, daily, active_sc["h13s"], "comb")
    plan13_active = plan13_ref if stress_id == "ref" else (plan13_comb if stress_id == "comb" else compute_13s(model, daily, active_sc["h13s"], stress_id))
    controls = compute_controls(model, plan13_ref, active_sc["ar_profile"], active_sc["ap_profile"], active_sc["reconcil"], tb_count)
    impact = compute_impact_vs_central(model, plan13_ref, daily)
    morning_alerts = compute_morning_alerts(model, plan13_ref, plan13_comb, active_sc["h13s"], week_schedule, monthly_closes)

    cs_meta = get_copilot_settings(conn) if user.get("role") == "DAF" else None
    copilot_meta = {
        "enabled": user.get("role") == "DAF",
        "provider": cs_meta["provider"] if cs_meta else "gemini",
        "has_api_key": bool(cs_meta["has_api_key"]) if cs_meta else False,
        "model": cs_meta["model"] if cs_meta else None,
        "has_local_config": bool(cs_meta["has_local_config"]) if cs_meta else False,
        "local_model": cs_meta["local_model"] if cs_meta else "",
        "local_private_context": bool(cs_meta["local_private_context"]) if cs_meta else False,
        "daily_limit": cs_meta["daily_limit"] if cs_meta else 0,
        "requests_today": cs_meta["usage_today"]["requests"] if cs_meta else 0,
    }

    bank_statements = [dict(r) for r in conn.execute("SELECT * FROM bank_statements ORDER BY id DESC").fetchall()]
    bank_transactions = [dict(r) for r in conn.execute("SELECT * FROM bank_transactions ORDER BY tx_date DESC, id DESC LIMIT 250").fetchall()]
    bank_match_suggestions = score_bank_matches(bank_transactions, week_schedule)
    bank_13s_actuals = compute_bank_13s_actuals(bank_statements, bank_transactions, plan13_ref)

    vault_raw = [dict(r) for r in conn.execute("SELECT * FROM vault_documents ORDER BY id DESC").fetchall()]
    vault_docs = []
    for vd in vault_raw:
        try:
            ext = json.loads(vd.get("extracted_json") or "{}")
        except json.JSONDecodeError:
            ext = {}
        vault_docs.append({
            "id": vd["id"],
            "title": vd["title"],
            "filename": vd["filename"],
            "mime_type": vd["mime_type"],
            "size_bytes": vd["size_bytes"],
            "fiscal_year": vd["fiscal_year"],
            "period_month": vd["period_month"],
            "pole": vd["pole"],
            "extracted": ext,
            "ai_enriched": bool(vd["ai_enriched"]),
            "status": vd["status"],
            "applied_module": vd["applied_module"],
            "uploaded_by": vd["uploaded_by"],
            "uploaded_at": vd["uploaded_at"],
        })
    vault_quota = compute_vault_quota(vault_raw)

    aged_rows = [dict(r) for r in conn.execute("SELECT * FROM aged_balances ORDER BY side ASC, total_mad DESC").fetchall()]
    fam_rows = [dict(r) for r in conn.execute("SELECT * FROM analytics_families WHERE fiscal_year = 2026 ORDER BY id ASC").fetchall()]
    bank_facilities = [dict(r) for r in conn.execute("SELECT * FROM bank_facilities ORDER BY id ASC").fetchall()]
    btp_contracts = [dict(r) for r in conn.execute("SELECT * FROM btp_contracts ORDER BY id ASC").fetchall()]
    lcn_portfolio = [dict(r) for r in conn.execute("SELECT * FROM lcn_portfolio ORDER BY id ASC").fetchall()]
    fixed_assets = [dict(r) for r in conn.execute("SELECT * FROM fixed_assets ORDER BY id ASC").fetchall()]
    from backend.btp import compute_assets_summary, compute_btp_summary, compute_dynamic_etic, compute_lcn_summary
    btp_summary = compute_btp_summary(btp_contracts)
    lcn_summary = compute_lcn_summary(lcn_portfolio)
    assets_summary = compute_assets_summary(fixed_assets)
    etic_tables = compute_dynamic_etic(model["2026"], btp_contracts, fixed_assets, bank_facilities, active_sc["pilotes"])
    erp_aged_summary = compute_aged_summary(aged_rows, model["2026"])
    erp_analytics_families = compute_families_analytics(fam_rows)
    erp_keys = (
        [
            dict(r)
            for r in conn.execute(
                "SELECT id, label, key_prefix, created_by, created_at, revoked_at, last_used_at FROM erp_api_keys ORDER BY id DESC"
            ).fetchall()
        ]
        if user.get("role") == "DAF"
        else []
    )

    return {
        "entity": {"name": "Menara Préfa Global", "city": "Marrakech", "group": "Menara Holding", "ca_scale": "≈700 MDH"},
        "user": user,
        "users": users_list,
        "active_scenario": active_sc,
        "scenarios": scenarios_list,
        "daily": daily,
        "week_schedule": week_schedule,
        "org_tasks": org_tasks,
        "recu": recu,
        "monthly_closes": monthly_closes,
        "morning_alerts": morning_alerts,
        "ras_vendors": ras_vendors,
        "mappings": mappings,
        "documents": documents,
        "tb_count": tb_count,
        "audit_logs": audit_logs,
        "snapshots": snapshots,
        "max_snapshots": get_max_snapshots(),
        "test_kit": TEST_KIT_SPECS,
        "bank_statements": bank_statements,
        "bank_transactions": bank_transactions,
        "bank_match_suggestions": {str(k): v for k, v in bank_match_suggestions.items()},
        "bank_13s_actuals": bank_13s_actuals,
        "bank_facilities": bank_facilities,
        "bank_test_kit": BANK_TEST_KIT_SPECS,
        "btp_contracts": btp_contracts,
        "btp_summary": btp_summary,
        "lcn_portfolio": lcn_portfolio,
        "lcn_summary": lcn_summary,
        "fixed_assets": fixed_assets,
        "assets_summary": assets_summary,
        "etic_tables": etic_tables,
        "vault_documents": vault_docs,
        "vault_quota": vault_quota,
        "vault_test_kit": VAULT_TEST_KIT_SPECS,
        "erp_aged_summary": erp_aged_summary,
        "erp_analytics_families": erp_analytics_families,
        "erp_keys": erp_keys,
        "erp_test_kit": ERP_TEST_KIT_SPECS,
        "copilot_meta": copilot_meta,
        "model": model,
        "scenario_ratios": scenario_ratios,
        "plan13_ref": plan13_ref,
        "plan13": plan13_active,
        "controls": controls,
        "impact": impact,
    }


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------
def _detect_runtime_meta() -> dict[str, Any]:
    asset_version = ""
    idx_path = Path(__file__).resolve().parent.parent / "frontend" / "index.html"
    try:
        m = re.search(r"\?v=(\d+)", idx_path.read_text(encoding="utf-8"))
        if m:
            asset_version = m.group(1)
    except OSError:
        pass

    commit = (os.environ.get("MENARA_COMMIT_SHA") or "").strip()
    if not commit:
        try:
            import subprocess

            out = subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=str(Path(__file__).resolve().parent.parent),
                stderr=subprocess.DEVNULL,
                timeout=2,
            )
            commit = out.decode("utf-8").strip()
        except Exception:
            commit = ""

    meta: dict[str, Any] = {
        "status": "ok",
        "entity": "Menara Préfa Global",
        "version": "3.4.0",
    }
    if asset_version:
        meta["asset_version"] = asset_version
    if commit:
        meta["commit"] = commit
    return meta


@app.get("/api/health")
def health() -> dict[str, Any]:
    return _detect_runtime_meta()


@app.post("/api/auth/login")
def login(req: LoginReq, response: Response, request: Request = None) -> dict[str, Any]:  # type: ignore[assignment]
    import time as _t

    email_key = (req.email or "").strip().lower()
    ip = request.client.host if (request and request.client) else "local"
    rl_key = f"{ip}:{email_key}"
    now_ts = _t.time()
    recent = [ts for ts in _LOGIN_FAILURES.get(rl_key, []) if now_ts - ts < 300.0]
    if len(recent) >= 20:
        raise HTTPException(status_code=429, detail="Trop de tentatives de connexion. Réessayez dans 5 minutes.")

    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE lower(email) = lower(?)", (email_key,)).fetchone()
        if not row or not verify_password(req.password, row["password_hash"]):
            recent.append(now_ts)
            _LOGIN_FAILURES[rl_key] = recent
            raise HTTPException(status_code=401, detail="E-mail ou mot de passe incorrect.")
        _LOGIN_FAILURES.pop(rl_key, None)
        user = {
            "id": row["id"],
            "email": row["email"],
            "full_name": row["full_name"],
            "role": row["role"],
            "must_change_password": bool(row["must_change_password"]),
        }
        token = create_session(conn, user["id"])
        log_audit(conn, user, "LOGIN", "AUTH", {"email": user["email"]})
        _set_session_cookie(response, token, request=request)
        return {"token": token, "user": user}


@app.post("/api/auth/logout")
def logout(
    request: Request,
    response: Response,
    x_auth_token: str | None = Header(default=None),
) -> dict[str, Any]:
    token = _extract_token(request, x_auth_token)
    with get_conn() as conn:
        user = get_user_by_token(conn, token)
        if user:
            log_audit(conn, user, "LOGOUT", "AUTH", {"email": user["email"]})
        delete_session(conn, token)
    response.delete_cookie(key=SESSION_COOKIE, path="/")
    return {"status": "ok"}


@app.get("/api/auth/me")
def auth_me(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return {"user": user}


@app.post("/api/auth/change-password")
def change_password(
    req: ChangePasswordReq,
    request: Request = None,  # type: ignore[assignment]
    x_auth_token: str | None = Header(default=None),
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    if len(req.new_password) < 8:
        raise HTTPException(status_code=400, detail="Le nouveau mot de passe doit contenir au moins 8 caractères.")
    if req.new_password == req.current_password:
        raise HTTPException(status_code=400, detail="Le nouveau mot de passe doit être différent de l'ancien.")
    current_token = _extract_token(request, x_auth_token) if request is not None else (x_auth_token if isinstance(x_auth_token, str) else None)
    with get_conn() as conn:
        row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user["id"],)).fetchone()
        if not row or not verify_password(req.current_password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Mot de passe actuel incorrect.")
        update_user_password(conn, user["id"], req.new_password, must_change=0)
        if current_token:
            conn.execute("DELETE FROM sessions WHERE user_id = ? AND token != ?", (user["id"], current_token))
        log_audit(conn, user, "CHANGE_PASSWORD", "AUTH", {"email": user["email"]})
        updated = {**user, "must_change_password": False}
        return {"status": "ok", "user": updated}


@app.post("/api/auth/users")
def create_user(
    req: CreateUserReq,
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    email = req.email.strip().lower()
    full_name = req.full_name.strip()
    role = req.role.strip().upper()
    if "@" not in email or len(full_name) < 2:
        raise HTTPException(status_code=400, detail="E-mail ou nom complet invalide.")
    if role not in ("DAF", "TRESORIER", "COMPTABLE", "LECTURE"):
        raise HTTPException(status_code=400, detail="Rôle invalide.")
    if len(req.password) < 8:
        raise HTTPException(status_code=400, detail="Mot de passe initial trop court (min. 8 caractères).")
    with get_conn() as conn:
        exists = conn.execute("SELECT 1 FROM users WHERE lower(email) = ?", (email,)).fetchone()
        if exists:
            raise HTTPException(status_code=409, detail="Un utilisateur existe déjà avec cet e-mail.")
        conn.execute(
            """INSERT INTO users(email, full_name, role, password_hash, must_change_password, created_at)
               VALUES (?,?,?,?,1,?)""",
            (email, full_name, role, hash_password(req.password), now_iso()),
        )
        log_audit(conn, user, "CREATE_USER", "AUTH", {"email": email, "role": role})
        users_list = [
            {**dict(r), "must_change_password": bool(r["must_change_password"])}
            for r in conn.execute("SELECT id, email, full_name, role, must_change_password FROM users ORDER BY id ASC").fetchall()
        ]
        return {"users": users_list}


@app.post("/api/auth/switch-role")
def switch_role(
    req: RoleSwitchReq,
    response: Response,
    current_user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    """Bascule de prévisualisation RBAC (réservée au profil DAF authentifié)."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, email, full_name, role, must_change_password FROM users WHERE lower(email) = lower(?)",
            (req.email.strip(),),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
        target = dict(row)
        target["must_change_password"] = bool(target.get("must_change_password"))
        token = create_session(conn, target["id"])
        log_audit(conn, current_user, "SWITCH_ROLE", "AUTH", {"target_email": target["email"], "target_role": target["role"]})
        _set_session_cookie(response, token)
        return {"token": token, "user": target}


@app.get("/api/workspace")
def get_workspace(stress_id: str = Query(default="ref"), user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    with get_conn() as conn:
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.post("/api/scenarios/{slug}/activate")
def activate_scenario(slug: str, stress_id: str = Query(default="ref"), user: dict[str, Any] = Depends(require_write)) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT id, name FROM scenarios WHERE slug = ?", (slug,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Scénario introuvable.")
        conn.execute("UPDATE scenarios SET is_active = 0")
        conn.execute("UPDATE scenarios SET is_active = 1 WHERE id = ?", (row["id"],))
        log_audit(conn, user, "ACTIVATE_SCENARIO", "SCENARIO", {"slug": slug, "name": row["name"]})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.patch("/api/scenarios/active")
def patch_active_scenario(req: ScenarioPatchReq, stress_id: str = Query(default="ref"), user: dict[str, Any] = Depends(require_write)) -> dict[str, Any]:
    with get_conn() as conn:
        sc = _deserialize_scenario(_get_active_scenario_row(conn))
        if req.pilotes:
            sc["pilotes"].update(req.pilotes)
        if req.h13s:
            sc["h13s"].update(req.h13s)
        if req.ar_profile:
            sc["ar_profile"].update(req.ar_profile)
        if req.ap_profile:
            sc["ap_profile"].update(req.ap_profile)
        if req.budget_2026:
            sc["budget_2026"].update(req.budget_2026)
        if req.reconcil:
            sc["reconcil"].update(req.reconcil)

        conn.execute(
            """UPDATE scenarios SET
                pilotes_json=?, h13s_json=?, ar_profile_json=?, ap_profile_json=?,
                budget_2026_json=?, reconcil_json=?, updated_at=?, updated_by=?
               WHERE id=?""",
            (
                json.dumps(sc["pilotes"]),
                json.dumps(sc["h13s"]),
                json.dumps(sc["ar_profile"]),
                json.dumps(sc["ap_profile"]),
                json.dumps(sc["budget_2026"]),
                json.dumps(sc["reconcil"]),
                now_iso(),
                user["full_name"],
                sc["id"],
            ),
        )
        changed = {k: v for k, v in req.model_dump(exclude_none=True).items()}
        log_audit(conn, user, "UPDATE_SCENARIO", "SCENARIO", {"slug": sc["slug"], "fields": list(changed.keys())})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.post("/api/scenarios/reset")
def reset_active_scenario(stress_id: str = Query(default="ref"), user: dict[str, Any] = Depends(require_write)) -> dict[str, Any]:
    with get_conn() as conn:
        conn.execute("UPDATE scenarios SET is_active = 0")
        preset = SCENARIO_PRESETS["central"]
        pil = {**BASE_PILOTES, **{k: preset[k] for k in ("growth", "coefMat", "coefExt", "salaryGrowth", "debtRate")}}
        conn.execute(
            "UPDATE scenarios SET is_active=1, pilotes_json=?, h13s_json=?, updated_at=?, updated_by=? WHERE slug='central'",
            (json.dumps(pil), json.dumps(BASE_H13S), now_iso(), user["full_name"]),
        )
        log_audit(conn, user, "RESET_CENTRAL", "SCENARIO", {"slug": "central"})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.post("/api/scenarios/clone")
def clone_scenario(req: ScenarioCloneReq, stress_id: str = Query(default="ref"), user: dict[str, Any] = Depends(require_write)) -> dict[str, Any]:
    name = req.name.strip()
    if len(name) < 2:
        raise HTTPException(status_code=400, detail="Nom de scénario trop court.")
    base_slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "custom"
    with get_conn() as conn:
        cur = _get_active_scenario_row(conn)
        slug = base_slug
        n = 2
        while conn.execute("SELECT 1 FROM scenarios WHERE slug = ?", (slug,)).fetchone():
            slug = f"{base_slug}-{n}"
            n += 1
        conn.execute("UPDATE scenarios SET is_active = 0")
        conn.execute(
            """INSERT INTO scenarios(
                slug, name, is_active, is_preset, pilotes_json, h13s_json,
                ar_profile_json, ap_profile_json, budget_2026_json, reconcil_json,
                updated_at, updated_by
            ) VALUES (?,?,1,0,?,?,?,?,?,?,?,?)""",
            (
                slug, name, cur["pilotes_json"], cur["h13s_json"], cur["ar_profile_json"],
                cur["ap_profile_json"], cur["budget_2026_json"], cur["reconcil_json"],
                now_iso(), user["full_name"],
            ),
        )
        log_audit(conn, user, "SAVE_SCENARIO_VERSION", "SCENARIO", {"slug": slug, "name": name})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.get("/api/scenarios/compare")
def compare_scenarios(
    slugs: str = Query(default=""),
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    with get_conn() as conn:
        all_rows = [dict(r) for r in conn.execute("SELECT * FROM scenarios ORDER BY is_active DESC, is_preset DESC, id ASC").fetchall()]
        by_slug = {r["slug"]: r for r in all_rows}
        requested = [s.strip() for s in slugs.split(",") if s.strip() and s.strip() in by_slug]
        if not requested:
            requested = [r["slug"] for r in all_rows[:3]]
        selected = requested[:3]

        daily = dict(conn.execute("SELECT * FROM daily_cash WHERE id = 1").fetchone())
        closes_raw = [dict(r) for r in conn.execute("SELECT * FROM monthly_closes WHERE year = 2026 ORDER BY month_index").fetchall()]
        frozen_map: dict[int, dict[str, Any]] = {}
        for c in closes_raw:
            if c["status"] == "CLOSED":
                snap = json.loads(c["snapshot_json"] or "{}")
                if snap:
                    frozen_map[int(c["month_index"])] = snap

        items = []
        for sl in selected:
            sc = _deserialize_scenario(by_slug[sl])
            m = compute_60m(sc["pilotes"], frozen_months=frozen_map)
            p13 = compute_13s(m, daily, sc["h13s"], "ref")
            t26 = m["2026"]["totals"]
            r26 = m["2026"]["ratios"]
            lev = float(r26["levier"])
            gear = float(r26["gearing"])
            couv = float(r26["couvInt"])
            liq = float(r26["liqGen"])
            cov_flags = {
                "levier_ok": lev <= 3.0,
                "gearing_ok": gear <= 100.0,
                "couv_int_ok": couv >= 4.0,
                "liq_gen_ok": liq >= 1.2,
            }
            items.append({
                "slug": sc["slug"],
                "name": sc["name"],
                "is_active": bool(sc["is_active"]),
                "updated_at": sc["updated_at"],
                "ca_2026": round(float(t26["ca"]), 2),
                "ebe_2026": round(float(t26["ebe"]), 2),
                "marge_ebe_pct": round(float(r26["margeEBE"]), 2),
                "rn_2026": round(float(t26["rn"]), 2),
                "rnf_2026": round(float(t26["rnf"]), 2),
                "taux_is_pct": round(float(t26["tauxIS"]) * 100.0, 1),
                "seuil_is_100m_crossed": bool(float(t26["rnf"]) >= 100_000_000.0),
                "cash_s13": round(float(p13["closeEnd"]), 2),
                "low_cash_13s": round(float(p13["lowCash"]), 2),
                "low_week": p13["lowWeek"],
                "bfr_days": round(float(r26["ccc"]), 1),
                "dso": round(float(r26["dso"]), 1),
                "dpo": round(float(r26["dpo"]), 1),
                "levier": round(lev, 2),
                "gearing": round(gear, 1),
                "couv_int": round(couv, 1),
                "liq_gen": round(liq, 2),
                "covenants": cov_flags,
                "covenants_ok": sum(1 for v in cov_flags.values() if v),
            })

        available = [{"slug": r["slug"], "name": r["name"], "is_active": bool(r["is_active"])} for r in all_rows]
        return {"items": items, "available": available}


STRESS_SCENARIO_SPECS: dict[str, dict[str, Any]] = {
    "choc_intrants": {
        "slug": "stress-choc-intrants",
        "name": "Choc Ciment/Acier +10 %",
        "desc": "Hausse de +10 % sur Ciment/Granulats (61211) et Acier Armatures (61212)",
    },
    "retard_clients": {
        "slug": "stress-retard-clients",
        "name": "Retard Clients +20 j",
        "desc": "Décalage d'encaissement BTP de +20 jours sur le DSO Clients",
    },
    "croissance_12": {
        "slug": "stress-croissance-12",
        "name": "Croissance +12 %",
        "desc": "Accélération commerciale +12 % sur le CA annuel",
    },
}


@app.post("/api/scenarios/preset")
def create_stress_preset_scenario(
    req: ScenarioPresetReq,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    spec = STRESS_SCENARIO_SPECS.get(req.preset_id)
    if not spec:
        raise HTTPException(status_code=400, detail="Préréglage de stress inconnu (choc_intrants, retard_clients, croissance_12).")
    with get_conn() as conn:
        base_row = conn.execute("SELECT * FROM scenarios WHERE slug = 'central'").fetchone()
        if not base_row:
            base_row = _get_active_scenario_row(conn)
        sc = _deserialize_scenario(dict(base_row))
        pil = deepcopy(sc["pilotes"])
        if req.preset_id == "choc_intrants":
            pil["a61211"] = round(float(pil.get("a61211", 25.2)) * 1.10, 3)
            pil["a61212"] = round(float(pil.get("a61212", 10.5)) * 1.10, 3)
        elif req.preset_id == "retard_clients":
            pil["dso"] = round(float(pil.get("dso", 74.0)) + 20.0, 1)
        elif req.preset_id == "croissance_12":
            pil["growth"] = 12.0

        slug = spec["slug"]
        name = spec["name"]
        existing = conn.execute("SELECT id FROM scenarios WHERE slug = ?", (slug,)).fetchone()
        if existing:
            conn.execute(
                "UPDATE scenarios SET name=?, pilotes_json=?, updated_at=?, updated_by=? WHERE id=?",
                (name, json.dumps(pil), now_iso(), user["full_name"], existing["id"]),
            )
        else:
            conn.execute(
                """INSERT INTO scenarios(
                    slug, name, is_active, is_preset, pilotes_json, h13s_json,
                    ar_profile_json, ap_profile_json, budget_2026_json, reconcil_json,
                    updated_at, updated_by
                ) VALUES (?,?,0,0,?,?,?,?,?,?,?,?)""",
                (
                    slug, name, json.dumps(pil), json.dumps(sc["h13s"]), json.dumps(sc["ar_profile"]),
                    json.dumps(sc["ap_profile"]), json.dumps(sc["budget_2026"]), json.dumps(sc["reconcil"]),
                    now_iso(), user["full_name"],
                ),
            )
        log_audit(conn, user, "CREATE_STRESS_PRESET", "SCENARIO", {"preset_id": req.preset_id, "slug": slug})
        ws = _build_workspace_payload(conn, user, stress_id=stress_id)
        ws["created_slug"] = slug
        return ws


@app.post("/api/scenarios/save-simulation")
def save_simulation_scenario(
    req: ScenarioSimulateSaveReq,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    name = req.name.strip()
    if len(name) < 2:
        raise HTTPException(status_code=400, detail="Nom de scénario trop court.")
    base_slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "simulation"
    with get_conn() as conn:
        cur = _deserialize_scenario(_get_active_scenario_row(conn))
        pil = deepcopy(cur["pilotes"])
        pil["a61211"] = round(max(1.0, float(pil.get("a61211", 25.2)) * (1.0 + req.sim_ciment / 100.0)), 3)
        pil["a61212"] = round(max(1.0, float(pil.get("a61212", 10.5)) * (1.0 + req.sim_acier / 100.0)), 3)
        pil["e6241"] = round(max(0.1, float(pil.get("e6241", 0.92)) * (1.0 + req.sim_gasoil / 100.0)), 3)
        pil["growth"] = round(float(pil.get("growth", 6.0)) + req.sim_vol_prix, 2)
        pil["dso"] = round(max(15.0, float(pil.get("dso", 74.0)) + req.sim_dso_delta), 1)
        pil["dpo"] = round(max(15.0, float(pil.get("dpo", 45.0)) + req.sim_dpo_delta), 1)

        slug = base_slug
        n = 2
        while conn.execute("SELECT 1 FROM scenarios WHERE slug = ?", (slug,)).fetchone():
            slug = f"{base_slug}-{n}"
            n += 1
        conn.execute("UPDATE scenarios SET is_active = 0")
        conn.execute(
            """INSERT INTO scenarios(
                slug, name, is_active, is_preset, pilotes_json, h13s_json,
                ar_profile_json, ap_profile_json, budget_2026_json, reconcil_json,
                updated_at, updated_by
            ) VALUES (?,?,1,0,?,?,?,?,?,?,?,?)""",
            (
                slug, name, json.dumps(pil), json.dumps(cur["h13s"]), json.dumps(cur["ar_profile"]),
                json.dumps(cur["ap_profile"]), json.dumps(cur["budget_2026"]), json.dumps(cur["reconcil"]),
                now_iso(), user["full_name"],
            ),
        )
        log_audit(conn, user, "SAVE_SIMULATION_SCENARIO", "SCENARIO", {"slug": slug, "name": name})
        ws = _build_workspace_payload(conn, user, stress_id=stress_id)
        ws["created_slug"] = slug
        return ws


@app.post("/api/onboarding/quick-init")
def onboarding_quick_init(
    req: OnboardingQuickInitReq,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    if req.ca_annuel <= 0:
        raise HTTPException(status_code=400, detail="Le CA annuel doit être positif.")
    if not (5.0 <= req.marge_matieres_pct <= 95.0):
        raise HTTPException(status_code=400, detail="La marge matières (%) doit être comprise entre 5 % et 95 %.")
    if req.masse_salariale_mensuelle <= 0:
        raise HTTPException(status_code=400, detail="La masse salariale mensuelle doit être positive.")

    snap = create_db_snapshot("Pré-init Jour 1", "Auto avant Jour 1 Prise de Poste", user["full_name"])

    with get_conn() as conn:
        conn.execute(
            "UPDATE daily_cash SET awb_matin = ?, bcp_matin = ?, updated_at = ?, updated_by = ? WHERE id = 1",
            (float(req.awb_matin), float(req.bcp_matin), now_iso(), user["full_name"]),
        )

        sc = _deserialize_scenario(_get_active_scenario_row(conn))
        pil = deepcopy(sc["pilotes"])
        h13s = deepcopy(sc["h13s"])
        budget = deepcopy(sc["budget_2026"])

        base_ca_2025 = 651_200_000.0
        growth_pct = ((float(req.ca_annuel) / base_ca_2025) - 1.0) * 100.0
        pil["growth"] = round(max(-40.0, min(80.0, growth_pct)), 2)

        target_achats_pct = max(5.0, min(90.0, 100.0 - float(req.marge_matieres_pct)))
        cur_achats_pct = sum(float(pil.get(k, 0.0)) for k in ("a61211", "a61212", "a61213", "a61219")) or 42.0
        achats_ratio = target_achats_pct / cur_achats_pct
        for k in ("a61211", "a61212", "a61213", "a61219"):
            pil[k] = round(float(pil.get(k, 0.0)) * achats_ratio, 3)

        cur_payroll = (
            float(pil.get("fteProd", 340.0)) * float(pil.get("salProd", 8500.0))
            + float(pil.get("fteAdmin", 72.0)) * float(pil.get("salAdmin", 19500.0))
        )
        if cur_payroll > 0:
            pay_ratio = float(req.masse_salariale_mensuelle) / cur_payroll
            pil["salProd"] = round(max(3000.0, float(pil.get("salProd", 8500.0)) * pay_ratio), 2)
            pil["salAdmin"] = round(max(5000.0, float(pil.get("salAdmin", 19500.0)) * pay_ratio), 2)

        pil["dso"] = round(max(10.0, min(180.0, float(req.dso))), 1)
        pil["dio"] = round(max(0.0, min(180.0, float(req.dio))), 1)
        pil["dpo"] = round(max(10.0, min(180.0, float(req.dpo))), 1)
        pil["detteInit"] = round(max(0.0, float(req.dette_init)), 2)

        h13s["ligneBancaire"] = round(max(0.0, float(req.lignes_autorisees)), 2)
        budget["ca"] = round(float(req.ca_annuel), 2)

        conn.execute(
            "UPDATE scenarios SET pilotes_json=?, h13s_json=?, budget_2026_json=?, updated_at=?, updated_by=? WHERE id=?",
            (json.dumps(pil), json.dumps(h13s), json.dumps(budget), now_iso(), user["full_name"], sc["id"]),
        )
        log_audit(
            conn,
            user,
            "ONBOARDING_QUICK_INIT",
            "ONBOARDING",
            {"ca_annuel": req.ca_annuel, "marge_matieres_pct": req.marge_matieres_pct, "snapshot_id": snap["id"]},
        )
        ws = _build_workspace_payload(conn, user, stress_id=stress_id)
        ws["snapshot"] = snap
        return ws


@app.patch("/api/daily")
def patch_daily(req: DailyPatchReq, user: dict[str, Any] = Depends(require_write)) -> dict[str, Any]:
    with get_conn() as conn:
        cur = dict(conn.execute("SELECT * FROM daily_cash WHERE id = 1").fetchone())
        updates = req.model_dump(exclude_none=True)
        for k, v in updates.items():
            cur[k] = float(v)
        conn.execute(
            """UPDATE daily_cash SET awb_matin=?, bcp_matin=?, caisse_matin=?, lcn_remise_jour=?,
               virements_attente=?, updated_at=?, updated_by=? WHERE id=1""",
            (
                cur["awb_matin"], cur["bcp_matin"], cur["caisse_matin"],
                cur["lcn_remise_jour"], cur["virements_attente"], now_iso(), user["full_name"],
            ),
        )
        log_audit(conn, user, "UPDATE_DAILY_CASH", "DAILY_CASH", updates)
        return _build_workspace_payload(conn, user)


@app.post("/api/schedule")
def create_schedule(req: ScheduleCreateReq, user: dict[str, Any] = Depends(require_write)) -> dict[str, Any]:
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO week_schedule(due_date, tiers, ice, anciennete, nature, banque, montant, is_in, is_loi69, is_paid)
               VALUES (?,?,?,?,?,?,?,?,?,0)""",
            (req.due_date, req.tiers, req.ice, req.anciennete, req.nature, req.banque, req.montant, int(req.is_in), int(req.is_loi69)),
        )
        log_audit(conn, user, "ADD_SCHEDULE_ITEM", "SCHEDULE", {"tiers": req.tiers, "montant": req.montant})
        return _build_workspace_payload(conn, user)


@app.post("/api/schedule/{item_id}/toggle")
def toggle_schedule(item_id: int, user: dict[str, Any] = Depends(require_write)) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM week_schedule WHERE id = ?", (item_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Échéance introuvable.")
        new_paid = 0 if row["is_paid"] else 1
        conn.execute(
            "UPDATE week_schedule SET is_paid=?, paid_at=?, paid_by=? WHERE id=?",
            (new_paid, now_iso() if new_paid else None, user["full_name"] if new_paid else None, item_id),
        )
        # Synchroniser avec la trésorerie du jour
        daily = dict(conn.execute("SELECT * FROM daily_cash WHERE id = 1").fetchone())
        amt = float(row["montant"])
        if new_paid:
            if row["is_in"]:
                daily["lcn_remise_jour"] += amt
            else:
                daily["virements_attente"] += amt
        else:
            if row["is_in"]:
                daily["lcn_remise_jour"] = max(0.0, daily["lcn_remise_jour"] - amt)
            else:
                daily["virements_attente"] = max(0.0, daily["virements_attente"] - amt)
        conn.execute(
            "UPDATE daily_cash SET lcn_remise_jour=?, virements_attente=?, updated_at=?, updated_by=? WHERE id=1",
            (daily["lcn_remise_jour"], daily["virements_attente"], now_iso(), user["full_name"]),
        )
        log_audit(conn, user, "TOGGLE_PAYMENT", "SCHEDULE", {"id": item_id, "tiers": row["tiers"], "is_paid": bool(new_paid)})
        return _build_workspace_payload(conn, user)


@app.post("/api/tasks")
def create_task(req: TaskCreateReq, user: dict[str, Any] = Depends(require_write)) -> dict[str, Any]:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO org_tasks(cadence, echeance, pole, tache, responsable, statut, updated_at) VALUES (?,?,?,?,?,'À faire',?)",
            (req.cadence, req.echeance, req.pole, req.tache, req.responsable, now_iso()),
        )
        log_audit(conn, user, "ADD_TASK", "TASK", {"cadence": req.cadence, "tache": req.tache})
        return _build_workspace_payload(conn, user)


@app.post("/api/tasks/{task_id}/cycle")
def cycle_task(task_id: int, user: dict[str, Any] = Depends(require_write)) -> dict[str, Any]:
    order = ["À faire", "En cours", "Validé"]
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM org_tasks WHERE id = ?", (task_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Tâche introuvable.")
        nxt = order[(order.index(row["statut"]) + 1) % 3]
        conn.execute("UPDATE org_tasks SET statut=?, updated_at=? WHERE id=?", (nxt, now_iso(), task_id))
        log_audit(conn, user, "CYCLE_TASK", "TASK", {"id": task_id, "statut": nxt})
        return _build_workspace_payload(conn, user)


@app.post("/api/recu")
def upsert_recu(req: RecuUpsertReq, user: dict[str, Any] = Depends(require_write)) -> dict[str, Any]:
    with get_conn() as conn:
        if req.module in ("tva", "paie"):
            mc = conn.execute(
                "SELECT status FROM monthly_closes WHERE year=? AND month_index=?",
                (req.year, req.period_index),
            ).fetchone()
            if mc and mc["status"] == "CLOSED":
                raise HTTPException(
                    status_code=409,
                    detail="Ce mois est clôturé et gelé. Rouvrez-le (rôle DAF) pour modifier le Reçu.",
                )
        if req.amount_mad is None:
            conn.execute(
                "DELETE FROM recu_entries WHERE module=? AND year=? AND period_index=?",
                (req.module, req.year, req.period_index),
            )
        else:
            conn.execute(
                """INSERT INTO recu_entries(module, year, period_index, amount_mad, updated_at, updated_by)
                   VALUES (?,?,?,?,?,?)
                   ON CONFLICT(module, year, period_index) DO UPDATE SET
                     amount_mad=excluded.amount_mad, updated_at=excluded.updated_at, updated_by=excluded.updated_by""",
                (req.module, req.year, req.period_index, req.amount_mad, now_iso(), user["full_name"]),
            )
        log_audit(conn, user, "UPDATE_RECU", "FISCAL", req.model_dump())
        return _build_workspace_payload(conn, user)


@app.post("/api/closes/{year}/{month_index}/lock")
def lock_month(
    year: int,
    month_index: int,
    req: CloseLockReq,
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    if not (0 <= month_index <= 11):
        raise HTTPException(status_code=400, detail="Index de mois invalide (0–11).")
    if year != 2026:
        raise HTTPException(status_code=400, detail="Le gel mensuel est actif sur l'exercice 2026.")
    with get_conn() as conn:
        _, frozen_map = _load_monthly_closes(conn, year)
        sc = _deserialize_scenario(_get_active_scenario_row(conn))
        model = compute_60m(sc["pilotes"], frozen_months=frozen_map)
        snap = model[str(year)]["months"][month_index]
        comment = (req.comment or "").strip()
        ts = now_iso()
        conn.execute(
            """INSERT INTO monthly_closes(year, month_index, status, comment, snapshot_json, closed_by, closed_at)
               VALUES (?, ?, 'CLOSED', ?, ?, ?, ?)
               ON CONFLICT(year, month_index) DO UPDATE SET
                 status='CLOSED', comment=excluded.comment, snapshot_json=excluded.snapshot_json,
                 closed_by=excluded.closed_by, closed_at=excluded.closed_at""",
            (year, month_index, comment, json.dumps(snap), user["full_name"], ts),
        )
        log_audit(conn, user, "CLOSE_MONTH", "CLOTURE", {"year": year, "month_index": month_index, "comment": comment})
        return _build_workspace_payload(conn, user)


@app.post("/api/closes/{year}/{month_index}/unlock")
def unlock_month(
    year: int,
    month_index: int,
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    if not (0 <= month_index <= 11):
        raise HTTPException(status_code=400, detail="Index de mois invalide (0–11).")
    if user["role"] != "DAF":
        raise HTTPException(status_code=403, detail="Seul le DAF peut rouvrir un mois clôturé.")
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id FROM monthly_closes WHERE year=? AND month_index=?",
            (year, month_index),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Période de clôture introuvable.")
        conn.execute(
            "UPDATE monthly_closes SET status='OPEN', snapshot_json='{}', closed_by=NULL, closed_at=NULL WHERE year=? AND month_index=?",
            (year, month_index),
        )
        log_audit(conn, user, "REOPEN_MONTH", "CLOTURE", {"year": year, "month_index": month_index})
        return _build_workspace_payload(conn, user)


@app.post("/api/mappings")
def add_mapping(req: MappingCreateReq, user: dict[str, Any] = Depends(require_write)) -> dict[str, Any]:
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO account_mappings(internal_code, label, official_cgnc, audit_note)
               VALUES (?,?,?,?)
               ON CONFLICT(internal_code) DO UPDATE SET
                 label=excluded.label, official_cgnc=excluded.official_cgnc, audit_note=excluded.audit_note""",
            (req.internal_code.strip(), req.label.strip(), req.official_cgnc.strip(), req.audit_note.strip()),
        )
        log_audit(conn, user, "UPSERT_MAPPING", "MAPPING", req.model_dump())
        return _build_workspace_payload(conn, user)


@app.post("/api/import/upload")
async def import_upload(
    file: UploadFile = File(...),
    fiscal_year: str = Form("2026"),
    apply_pilotes: bool = Form(True),
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    """Upload réel .csv (Balance), .xlsx (Modèle CGNC v2) ou .pdf (Liasse/Relevé)."""
    filename = Path(file.filename or "document").name
    ext = Path(filename).suffix.lower()
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Fichier vide.")

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    stored = UPLOADS_DIR / filename
    stored.write_bytes(raw)
    size_str = f"{len(raw) / 1024:.0f} KB" if len(raw) < 1024 * 1024 else f"{len(raw) / (1024*1024):.1f} MB"

    with get_conn() as conn:
        mappings = {r["internal_code"]: r["official_cgnc"] for r in conn.execute("SELECT internal_code, official_cgnc FROM account_mappings").fetchall()}
        try:
            if ext == ".csv":
                parsed = parse_csv_balance(raw, mappings)
                doc_type = "Balance CSV"
            elif ext == ".xlsx":
                parsed = parse_xlsx_file(raw)
                doc_type = "Modèle Excel"
            elif ext == ".pdf":
                parsed = parse_pdf_file(raw)
                doc_type = "Document PDF"
            else:
                raise HTTPException(status_code=400, detail=f"Format {ext} non supporté (.csv, .xlsx, .pdf uniquement).")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        meta = {k: v for k, v in parsed.items() if k != "lines"}
        cur = conn.execute(
            """INSERT INTO documents(
                filename, stored_path, doc_type, fiscal_year, file_size, status,
                detected_convention, metadata_json, uploaded_by, uploaded_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (filename, str(stored), doc_type, fiscal_year, size_str, parsed["status"], parsed["convention"], json.dumps(meta, ensure_ascii=False), user["full_name"], now_iso()),
        )
        doc_id = cur.lastrowid

        if ext == ".csv" and parsed.get("lines"):
            yr_int = int(fiscal_year) if fiscal_year.isdigit() else 2026
            conn.executemany(
                """INSERT INTO trial_balance_lines(
                    document_id, fiscal_year, raw_account, mapped_cgnc, label, debit, credit, net_balance
                ) VALUES (?,?,?,?,?,?,?,?)""",
                [
                    (doc_id, yr_int, ln["raw_account"], ln["mapped_cgnc"], ln["label"], ln["debit"], ln["credit"], ln["net_balance"])
                    for ln in parsed["lines"]
                ],
            )
        elif ext == ".xlsx" and apply_pilotes and parsed.get("extracted_pilotes"):
            sc = _deserialize_scenario(_get_active_scenario_row(conn))
            sc["pilotes"].update(parsed["extracted_pilotes"])
            conn.execute(
                "UPDATE scenarios SET pilotes_json=?, updated_at=?, updated_by=? WHERE id=?",
                (json.dumps(sc["pilotes"]), now_iso(), user["full_name"], sc["id"]),
            )

        log_audit(conn, user, "IMPORT_FILE", "DOCUMENT", {"filename": filename, "type": doc_type, "status": parsed["status"], "convention": parsed["convention"]})
        ws = _build_workspace_payload(conn, user)
        ws["import_report"] = {"filename": filename, **meta}
        return ws


@app.post("/api/import/sync-excel-model")
def sync_bundled_excel(user: dict[str, Any] = Depends(require_write)) -> dict[str, Any]:
    """Synchronise directement le classeur réel Modele-Marocain-CGNC-v2.xlsx présent sur le serveur."""
    excel_path = UPLOADS_DIR / "Modele-Marocain-CGNC-v2.xlsx"
    if not excel_path.exists():
        raise HTTPException(status_code=404, detail="Modele-Marocain-CGNC-v2.xlsx introuvable.")
    parsed = parse_xlsx_file(excel_path.read_bytes())
    with get_conn() as conn:
        if parsed.get("extracted_pilotes"):
            sc = _deserialize_scenario(_get_active_scenario_row(conn))
            sc["pilotes"].update(parsed["extracted_pilotes"])
            conn.execute(
                "UPDATE scenarios SET pilotes_json=?, updated_at=?, updated_by=? WHERE id=?",
                (json.dumps(sc["pilotes"]), now_iso(), user["full_name"], sc["id"]),
            )
        log_audit(conn, user, "SYNC_EXCEL_CGNC_V2", "DOCUMENT", {"sheets": parsed["sheet_count"], "formulas": parsed["formula_count"], "pilotes": parsed["extracted_pilotes"]})
        ws = _build_workspace_payload(conn, user)
        ws["import_report"] = {"filename": "Modele-Marocain-CGNC-v2.xlsx", **parsed}
        return ws


def _format_size(num_bytes: int) -> str:
    return f"{num_bytes / 1024:.0f} KB" if num_bytes < 1024 * 1024 else f"{num_bytes / (1024 * 1024):.1f} MB"


@app.get("/api/import/test-kit")
def list_test_kit(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return {"items": TEST_KIT_SPECS}


@app.get("/api/import/test-kit/{kit_id}/download")
def download_test_kit_file(kit_id: str, user: dict[str, Any] = Depends(get_current_user)) -> Response:
    try:
        filename, content, mime_type, _ = get_test_kit_file(kit_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(
        content=content,
        media_type=mime_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/import/preview")
async def import_preview(
    file: UploadFile | None = File(default=None),
    test_kit_id: str | None = Form(default=None),
    fiscal_year: str = Form("2026"),
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    """Étape 1 -> 2 : analyse et met en staging un fichier ou un jeu du Kit Test sans écriture en base."""
    if file and file.filename:
        filename = Path(file.filename).name
        raw = await file.read()
        fy = fiscal_year.strip() or "2026"
    elif test_kit_id and test_kit_id.strip():
        try:
            filename, raw, _, kit_fy = get_test_kit_file(test_kit_id.strip())
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        fy = kit_fy or fiscal_year.strip() or "2026"
    else:
        raise HTTPException(status_code=400, detail="Veuillez déposer un fichier ou sélectionner un élément du Kit Test.")

    if not raw:
        raise HTTPException(status_code=400, detail="Fichier vide.")

    ext = Path(filename).suffix.lower()
    if ext not in (".csv", ".xlsx", ".pdf"):
        raise HTTPException(status_code=400, detail=f"Format {ext} non supporté (.csv, .xlsx, .pdf uniquement).")

    with get_conn() as conn:
        mappings = {
            r["internal_code"]: r["official_cgnc"]
            for r in conn.execute("SELECT internal_code, official_cgnc FROM account_mappings").fetchall()
        }

    try:
        if ext == ".csv":
            parsed = parse_csv_balance(raw, mappings)
            doc_type = "Balance CSV"
        elif ext == ".xlsx":
            parsed = parse_xlsx_file(raw)
            doc_type = "Modèle Excel"
        else:
            parsed = parse_pdf_file(raw)
            doc_type = "Document PDF"
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    preview_id = secrets.token_hex(8)
    staged_file = STAGING_DIR / f"{preview_id}{ext}"
    meta_file = STAGING_DIR / f"{preview_id}.meta.json"
    size_str = _format_size(len(raw))
    staged_file.write_bytes(raw)
    meta_file.write_text(
        json.dumps(
            {
                "preview_id": preview_id,
                "filename": filename,
                "ext": ext,
                "doc_type": doc_type,
                "fiscal_year": fy,
                "size_str": size_str,
                "created_by": user["email"],
                "created_at": now_iso(),
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    preview_payload = {k: v for k, v in parsed.items() if k != "lines"}
    if ext == ".csv":
        preview_payload["preview_lines"] = parsed.get("lines", [])[:60]

    return {
        "preview_id": preview_id,
        "filename": filename,
        "ext": ext,
        "doc_type": doc_type,
        "fiscal_year": fy,
        "file_size": size_str,
        "parsed": preview_payload,
    }


@app.post("/api/import/commit")
def import_commit(
    req: CommitImportReq,
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    """Étape 2 -> 3 : valide l'import, crée un snapshot auto, applique les mappings et écrit en base."""
    if not re.fullmatch(r"[a-f0-9]{16}", req.preview_id or ""):
        raise HTTPException(status_code=400, detail="Identifiant de prévisualisation invalide.")

    meta_file = STAGING_DIR / f"{req.preview_id}.meta.json"
    if not meta_file.exists():
        raise HTTPException(status_code=404, detail="Prévisualisation expirée ou introuvable. Relancez l'étape 1.")

    meta_info = json.loads(meta_file.read_text(encoding="utf-8"))
    ext = meta_info["ext"]
    filename = meta_info["filename"]
    doc_type = meta_info["doc_type"]
    size_str = meta_info["size_str"]
    fy = (req.fiscal_year or meta_info["fiscal_year"] or "2026").strip()

    staged_file = STAGING_DIR / f"{req.preview_id}{ext}"
    if not staged_file.exists():
        raise HTTPException(status_code=404, detail="Fichier staged introuvable.")
    raw = staged_file.read_bytes()

    with get_conn() as conn:
        mappings = {
            r["internal_code"]: r["official_cgnc"]
            for r in conn.execute("SELECT internal_code, official_cgnc FROM account_mappings").fetchall()
        }
    for nm in req.new_mappings:
        code = nm.internal_code.strip()
        target = nm.official_cgnc.strip()
        if code and target:
            mappings[code] = target

    try:
        if ext == ".csv":
            parsed = parse_csv_balance(raw, mappings)
        elif ext == ".xlsx":
            parsed = parse_xlsx_file(raw)
        else:
            parsed = parse_pdf_file(raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if ext == ".csv" and not parsed.get("balanced", True):
        if not req.allow_unbalanced:
            diff_val = parsed.get("balance_diff", 0.0)
            raise HTTPException(
                status_code=422,
                detail=f"Import bloqué : écart Débit/Crédit de {diff_val:+,.2f} DH. Corrigez la balance ou demandez une dérogation DAF.".replace(",", " "),
            )
        if user["role"] != "DAF":
            raise HTTPException(
                status_code=403,
                detail="Seul le profil DAF peut forcer l'import d'une balance déséquilibrée.",
            )

    # Snapshot SQLite automatique avant toute modification
    auto_snap = create_db_snapshot(
        name=f"Avant import {filename}",
        reason="Auto (Import guidé)",
        created_by=user["full_name"],
    )

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    stored = UPLOADS_DIR / filename
    stored.write_bytes(raw)

    report_meta = {k: v for k, v in parsed.items() if k != "lines"}
    applied_mappings_count = 0
    applied_pilotes: dict[str, float] = {}

    with get_conn() as conn:
        for nm in req.new_mappings:
            code = nm.internal_code.strip()
            target = nm.official_cgnc.strip()
            if code and target:
                conn.execute(
                    """INSERT INTO account_mappings(internal_code, label, official_cgnc, audit_note)
                       VALUES (?,?,?,?)
                       ON CONFLICT(internal_code) DO UPDATE SET
                         label=excluded.label, official_cgnc=excluded.official_cgnc, audit_note=excluded.audit_note""",
                    (code, nm.label.strip() or code, target, nm.audit_note.strip() or "Validé via assistant d'import"),
                )
                applied_mappings_count += 1

        status_label = parsed["status"]
        if ext == ".csv" and not parsed.get("balanced", True) and req.allow_unbalanced:
            status_label = "IMPORT FORCÉ DAF (ÉCART)"

        cur = conn.execute(
            """INSERT INTO documents(
                filename, stored_path, doc_type, fiscal_year, file_size, status,
                detected_convention, metadata_json, uploaded_by, uploaded_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                filename,
                str(stored),
                doc_type,
                fy,
                size_str,
                status_label,
                parsed["convention"],
                json.dumps(report_meta, ensure_ascii=False),
                user["full_name"],
                now_iso(),
            ),
        )
        doc_id = cur.lastrowid

        if ext == ".csv" and parsed.get("lines"):
            yr_int = int(fy) if fy.isdigit() else 2026
            conn.executemany(
                """INSERT INTO trial_balance_lines(
                    document_id, fiscal_year, raw_account, mapped_cgnc, label, debit, credit, net_balance
                ) VALUES (?,?,?,?,?,?,?,?)""",
                [
                    (doc_id, yr_int, ln["raw_account"], ln["mapped_cgnc"], ln["label"], ln["debit"], ln["credit"], ln["net_balance"])
                    for ln in parsed["lines"]
                ],
            )

        if req.apply_pilotes and parsed.get("extracted_pilotes"):
            sc = _deserialize_scenario(_get_active_scenario_row(conn))
            applied_pilotes = dict(parsed["extracted_pilotes"])
            sc["pilotes"].update(applied_pilotes)
            conn.execute(
                "UPDATE scenarios SET pilotes_json=?, updated_at=?, updated_by=? WHERE id=?",
                (json.dumps(sc["pilotes"]), now_iso(), user["full_name"], sc["id"]),
            )

        log_audit(
            conn,
            user,
            "COMMIT_IMPORT",
            "DOCUMENT",
            {
                "filename": filename,
                "fiscal_year": fy,
                "status": status_label,
                "new_mappings": applied_mappings_count,
                "applied_pilotes": list(applied_pilotes.keys()),
                "auto_snapshot_id": auto_snap["id"],
            },
        )
        ws = _build_workspace_payload(conn, user)

    try:
        staged_file.unlink(missing_ok=True)
        meta_file.unlink(missing_ok=True)
    except OSError:
        pass

    ws["import_report"] = {
        "filename": filename,
        "fiscal_year": fy,
        "doc_type": doc_type,
        "new_mappings_saved": applied_mappings_count,
        "applied_pilotes": applied_pilotes,
        **report_meta,
    }
    ws["auto_snapshot"] = auto_snap
    return ws


# ---------------------------------------------------------------------------
# Sauvegardes SQLite, Snapshots & Réinitialisation Démo
# ---------------------------------------------------------------------------
@app.get("/api/backups")
def get_backups(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    with get_conn() as conn:
        return {"snapshots": list_db_snapshots(conn)}


@app.post("/api/backups/snapshot")
def create_snapshot_endpoint(
    req: SnapshotCreateReq,
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    snap = create_db_snapshot(req.name.strip() or "Snapshot manuel", req.reason.strip() or "Manuel", user["full_name"])
    with get_conn() as conn:
        log_audit(conn, user, "CREATE_SNAPSHOT", "BACKUP", {"snapshot_id": snap["id"], "name": snap["name"]})
        ws = _build_workspace_payload(conn, user)
    ws["snapshot"] = snap
    return ws


@app.post("/api/backups/{snapshot_id}/restore")
def restore_snapshot_endpoint(
    snapshot_id: int,
    request: Request,
    x_auth_token: str | None = Header(default=None),
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    token = _extract_token(request, x_auth_token)
    try:
        restored = restore_db_snapshot(snapshot_id, token, user)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user)
    ws["restored"] = restored
    return ws


@app.get("/api/backups/download")
def download_sqlite_backup(user: dict[str, Any] = Depends(require_daf)) -> Response:
    raw = export_db_snapshot_bytes()
    stamp = now_iso().replace(":", "").replace("-", "").replace("T", "_")
    fname = f"MenaraPrefa_Backup_{stamp}.db"
    return Response(
        content=raw,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


@app.post("/api/backups/reset-demo")
def reset_demo_endpoint(
    request: Request,
    x_auth_token: str | None = Header(default=None),
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    token = _extract_token(request, x_auth_token)
    auto_snap = reset_to_demo_state(token, user)
    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user)
    ws["auto_snapshot"] = auto_snap
    return ws


# ---------------------------------------------------------------------------
# Copilot IA DAF (Gemini 3.x + Tool Calling Python + Actions Confirmables)
# ---------------------------------------------------------------------------
@app.get("/api/copilot/settings")
def get_copilot_settings_endpoint(user: dict[str, Any] = Depends(require_daf)) -> dict[str, Any]:
    with get_conn() as conn:
        return {
            "settings": get_copilot_settings(conn),
            "threads": list_copilot_threads(conn, user["id"]),
        }


@app.put("/api/copilot/settings")
def update_copilot_settings_endpoint(
    req: CopilotSettingsReq,
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    clean_local_url: str | None = None
    if req.local_base_url is not None:
        raw_url = req.local_base_url.strip()
        if raw_url:
            try:
                clean_local_url = validate_local_base_url(raw_url)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
        else:
            clean_local_url = ""

    with get_conn() as conn:
        try:
            settings = save_copilot_settings(
                conn,
                updated_by=user["full_name"],
                model=req.model,
                daily_limit=req.daily_limit,
                api_key=req.api_key,
                clear_key=req.clear_key,
                provider=req.provider,
                local_base_url=clean_local_url,
                local_model=req.local_model,
                local_api_key=req.local_api_key,
                clear_local_key=req.clear_local_key,
                local_private_context=req.local_private_context,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        log_audit(
            conn,
            user,
            "UPDATE_COPILOT_SETTINGS",
            "COPILOT",
            {
                "provider": settings["provider"],
                "model": settings["model"],
                "local_model": settings["local_model"],
                "local_private_context": settings["local_private_context"],
                "daily_limit": settings["daily_limit"],
                "key_action": "cleared" if req.clear_key else ("updated" if (req.api_key and req.api_key.strip()) else "unchanged"),
                "local_key_action": "cleared" if req.clear_local_key else ("updated" if (req.local_api_key and req.local_api_key.strip()) else "unchanged"),
            },
        )
        return {"settings": settings}


@app.post("/api/copilot/local/models")
def detect_copilot_local_models_endpoint(
    req: CopilotLocalDetectReq,
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    with get_conn() as conn:
        cur = get_copilot_settings(conn)
        saved_local_key, _ = resolve_local_api_key(conn)
    raw_url = (req.local_base_url if req.local_base_url is not None else cur["local_base_url"]).strip()
    local_key = (req.local_api_key or "").strip() or saved_local_key
    try:
        clean_url = validate_local_base_url(raw_url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        return detect_local_models(clean_url, local_api_key=local_key)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/copilot/local/pull")
def pull_copilot_local_model_endpoint(
    req: CopilotLocalPullReq,
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    with get_conn() as conn:
        cur = get_copilot_settings(conn)
        saved_local_key, _ = resolve_local_api_key(conn)
        raw_url = (req.local_base_url if req.local_base_url is not None else cur["local_base_url"]).strip()
        local_key = (req.local_api_key or "").strip() or saved_local_key
        try:
            state = start_ollama_pull(raw_url, req.model, local_api_key=local_key)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        log_audit(
            conn,
            user,
            "COPILOT_LOCAL_PULL",
            "COPILOT",
            {"model": state.get("model"), "base_url": state.get("base_url")},
        )
        return state


@app.get("/api/copilot/local/pull/status")
def pull_copilot_local_status_endpoint(
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    return get_ollama_pull_status()


@app.post("/api/copilot/settings/test")
def test_copilot_settings_endpoint(
    req: CopilotTestReq,
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    with get_conn() as conn:
        cur = get_copilot_settings(conn)
        saved_key, _ = resolve_gemini_api_key(conn)
        saved_local_key, _ = resolve_local_api_key(conn)
    provider = (req.provider or cur["provider"] or "gemini").strip().lower()
    if provider == "local":
        raw_url = (req.local_base_url if req.local_base_url is not None else cur["local_base_url"]).strip()
        local_model = (req.local_model if req.local_model is not None else cur["local_model"]).strip()
        local_key = (req.local_api_key or "").strip() or saved_local_key
        try:
            return test_local_connection(raw_url, local_model, local_api_key=local_key)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
    key = (req.api_key or "").strip() or saved_key
    model = normalize_gemini_model((req.model or "").strip() or cur["model"])
    if not key:
        raise HTTPException(status_code=400, detail="Aucune clé API Gemini saisie ou enregistrée.")
    try:
        return test_gemini_connection(key, model=model)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/copilot/threads")
def list_copilot_threads_endpoint(user: dict[str, Any] = Depends(require_daf)) -> dict[str, Any]:
    with get_conn() as conn:
        return {"threads": list_copilot_threads(conn, user["id"])}


@app.post("/api/copilot/threads")
def create_copilot_thread_endpoint(
    req: CopilotThreadReq,
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    with get_conn() as conn:
        thread = create_copilot_thread(conn, user["id"], req.title, req.context_tag)
        threads = list_copilot_threads(conn, user["id"])
        return {"thread": thread, "threads": threads}


@app.get("/api/copilot/threads/{thread_id}/messages")
def get_copilot_thread_messages_endpoint(
    thread_id: int,
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    with get_conn() as conn:
        try:
            messages = get_copilot_messages(conn, thread_id, user["id"])
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return {"messages": messages}


@app.delete("/api/copilot/threads/{thread_id}")
def delete_copilot_thread_endpoint(
    thread_id: int,
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    with get_conn() as conn:
        deleted = delete_copilot_thread(conn, thread_id, user["id"])
        if not deleted:
            raise HTTPException(status_code=404, detail="Fil introuvable.")
        return {"deleted": True, "threads": list_copilot_threads(conn, user["id"])}


@app.post("/api/copilot")
def copilot_chat(req: CopilotReq, user: dict[str, Any] = Depends(require_daf)) -> dict[str, Any]:
    question = (req.question or "").strip()
    if not question:
        raise HTTPException(status_code=400, detail="La question ne peut pas être vide.")

    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user)
        _, frozen_map = _load_monthly_closes(conn, 2026)
        settings = get_copilot_settings(conn)
        api_key, _ = resolve_gemini_api_key(conn)
        local_api_key, _ = resolve_local_api_key(conn)

        thread_id = req.thread_id
        history: list[dict[str, Any]] = []
        if thread_id is not None:
            try:
                history = get_copilot_messages(conn, thread_id, user["id"])
            except ValueError:
                thread_id = None
        if thread_id is None:
            title = question[:54] + ("…" if len(question) > 54 else "")
            th = create_copilot_thread(conn, user["id"], title, req.context_tag)
            thread_id = th["id"]

        append_copilot_message(conn, thread_id, "user", question, {"context_tag": req.context_tag})

    if settings["provider"] == "local":
        result = run_local_copilot_turn(
            question=question,
            ws_payload=ws,
            frozen_map=frozen_map,
            history=history,
            local_base_url=settings["local_base_url"],
            local_model=settings["local_model"],
            local_api_key=local_api_key,
            local_private_context=settings["local_private_context"],
            context_tag=req.context_tag,
            context_note=req.context_note,
        )
    else:
        result = run_copilot_turn(
            question=question,
            ws_payload=ws,
            frozen_map=frozen_map,
            history=history,
            api_key=api_key,
            model=settings["model"],
            daily_limit=settings["daily_limit"],
            requests_today=settings["usage_today"]["requests"],
            context_tag=req.context_tag,
            context_note=req.context_note,
        )

    with get_conn() as conn:
        if result["mode"] == "gemini":
            record_copilot_usage(
                conn,
                result["usage"].get("input_tokens", 0),
                result["usage"].get("output_tokens", 0),
            )
        provider_used = result.get("provider", settings["provider"])
        requested_model = result.get("requested_model", result["model"])
        failover_used = bool(result.get("failover_used"))
        privacy_mode = result.get("privacy_mode", "anonymized")
        tools_unsupported = bool(result.get("tools_unsupported"))
        meta = {
            "mode": result["mode"],
            "provider": provider_used,
            "model": result["model"],
            "requested_model": requested_model,
            "failover_used": failover_used,
            "privacy_mode": privacy_mode,
            "tools_unsupported": tools_unsupported,
            "proposed_actions": result["proposed_actions"],
            "simulations": result["simulations"],
            "tools_used": result["tools_used"],
            "applied_indices": [],
        }
        ai_msg = append_copilot_message(conn, thread_id, "assistant", result["reply"], meta)
        log_audit(
            conn,
            user,
            "COPILOT_QUERY",
            "COPILOT",
            {
                "thread_id": thread_id,
                "mode": result["mode"],
                "provider": provider_used,
                "model": result["model"],
                "requested_model": requested_model,
                "failover_used": failover_used,
                "privacy_mode": privacy_mode,
                "tools_unsupported": tools_unsupported,
                "context_tag": req.context_tag,
                "tools_used": result["tools_used"],
            },
        )
        threads = list_copilot_threads(conn, user["id"])
        updated_settings = get_copilot_settings(conn)

    return {
        "reply": result["reply"],
        "message": ai_msg,
        "thread_id": thread_id,
        "threads": threads,
        "mode": result["mode"],
        "provider": provider_used,
        "model": result["model"],
        "requested_model": requested_model,
        "failover_used": failover_used,
        "privacy_mode": privacy_mode,
        "tools_unsupported": tools_unsupported,
        "proposed_actions": result["proposed_actions"],
        "simulations": result["simulations"],
        "usage": result["usage"],
        "settings": updated_settings,
    }


@app.post("/api/copilot/actions/apply")
def apply_copilot_action(
    req: CopilotApplyActionReq,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    """Exécute une action confirmée explicitement par le DAF depuis une carte Copilot."""
    atype = (req.action_type or "").strip()
    payload = req.payload or {}
    summary = ""

    with get_conn() as conn:
        if atype == "update_pilotes":
            raw_p = payload.get("pilotes") if isinstance(payload.get("pilotes"), dict) else payload
            clean_p = _sanitize_pilot_overrides(raw_p)
            if not clean_p:
                raise HTTPException(status_code=400, detail="Aucun pilote valide à mettre à jour.")
            sc = _deserialize_scenario(_get_active_scenario_row(conn))
            sc["pilotes"].update(clean_p)
            conn.execute(
                "UPDATE scenarios SET pilotes_json=?, updated_at=?, updated_by=? WHERE id=?",
                (json.dumps(sc["pilotes"]), now_iso(), user["full_name"], sc["id"]),
            )
            summary = f"Pilotes mis à jour : {', '.join(f'{k}={v}' for k, v in clean_p.items())}"
        elif atype == "clone_scenario":
            name = str(payload.get("name", "")).strip()
            if len(name) < 2:
                raise HTTPException(status_code=400, detail="Nom de scénario trop court.")
            base_slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "custom"
            slug = base_slug
            n = 2
            while conn.execute("SELECT 1 FROM scenarios WHERE slug = ?", (slug,)).fetchone():
                slug = f"{base_slug}-{n}"
                n += 1
            cur = _get_active_scenario_row(conn)
            pil = json.loads(cur["pilotes_json"])
            ov = _sanitize_pilot_overrides(payload.get("pilotes"))
            if ov:
                pil.update(ov)
            conn.execute("UPDATE scenarios SET is_active = 0")
            conn.execute(
                """INSERT INTO scenarios(
                    slug, name, is_active, is_preset, pilotes_json, h13s_json,
                    ar_profile_json, ap_profile_json, budget_2026_json, reconcil_json,
                    updated_at, updated_by
                ) VALUES (?,?,1,0,?,?,?,?,?,?,?,?)""",
                (
                    slug, name, json.dumps(pil), cur["h13s_json"], cur["ar_profile_json"],
                    cur["ap_profile_json"], cur["budget_2026_json"], cur["reconcil_json"],
                    now_iso(), user["full_name"],
                ),
            )
            summary = f"Scénario créé & activé : {name}"
        elif atype == "activate_scenario":
            slug = str(payload.get("slug", "")).strip().lower()
            row = conn.execute("SELECT id, name FROM scenarios WHERE slug = ?", (slug,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail=f"Scénario introuvable : {slug}")
            conn.execute("UPDATE scenarios SET is_active = 0")
            conn.execute("UPDATE scenarios SET is_active = 1 WHERE id = ?", (row["id"],))
            summary = f"Scénario activé : {row['name']}"
        elif atype == "add_task":
            cadence = str(payload.get("cadence", "mensuel")).strip().lower()
            if cadence not in ("journalier", "mensuel", "trimestriel", "annuel"):
                cadence = "mensuel"
            tache = str(payload.get("tache", "")).strip()
            if not tache:
                raise HTTPException(status_code=400, detail="Description de la tâche requise.")
            conn.execute(
                "INSERT INTO org_tasks(cadence, echeance, pole, tache, responsable, statut, updated_at) VALUES (?,?,?,?,?,'À faire',?)",
                (
                    cadence,
                    str(payload.get("echeance", "J+5")).strip() or "J+5",
                    str(payload.get("pole", "DAF")).strip() or "DAF",
                    tache,
                    str(payload.get("responsable", user["full_name"])).strip() or user["full_name"],
                    now_iso(),
                ),
            )
            summary = f"Tâche ajoutée ({cadence}) : {tache}"
        elif atype == "add_schedule_flow":
            montant = float(payload.get("montant", 0))
            if montant <= 0:
                raise HTTPException(status_code=400, detail="Montant invalide.")
            banque = str(payload.get("banque", "AWB")).strip().upper()
            if banque not in ("AWB", "BCP"):
                banque = "AWB"
            tiers = str(payload.get("tiers", "[Tiers]")).strip() or "[Tiers]"
            conn.execute(
                """INSERT INTO week_schedule(due_date, tiers, ice, anciennete, nature, banque, montant, is_in, is_loi69, is_paid)
                   VALUES (?,?,?,?,?,?,?,?,?,0)""",
                (
                    str(payload.get("due_date", "Ven 25/12")).strip() or "Ven 25/12",
                    tiers,
                    "—",
                    "J+0",
                    str(payload.get("nature", "Flux trésorerie")).strip() or "Flux trésorerie",
                    banque,
                    montant,
                    int(bool(payload.get("is_in", False))),
                    int(bool(payload.get("is_loi69", False))),
                ),
            )
            summary = f"Flux S1 ajouté : {tiers} ({montant:,.0f} MAD)".replace(",", " ")
        else:
            raise HTTPException(status_code=400, detail=f"Type d'action non supporté : {atype}")

        log_audit(conn, user, "COPILOT_APPLY_ACTION", "COPILOT", {"action_type": atype, "title": req.title, "summary": summary})
        ws = _build_workspace_payload(conn, user, stress_id=stress_id)

    ws["action_summary"] = summary
    return ws


# ---------------------------------------------------------------------------
# Exports Téléchargeables
# ---------------------------------------------------------------------------
@app.get("/api/export/cgnc.csv")
def download_cgnc_csv(user: dict[str, Any] = Depends(get_current_user)) -> Response:
    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user)
        content = export_cgnc_csv(ws["model"], ws["active_scenario"]["name"])
        return PlainTextResponse(
            content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="MenaraPrefa_CGNC_v2.csv"'},
        )


@app.get("/api/export/simpl-tva.csv")
def download_simpl_tva_csv(user: dict[str, Any] = Depends(get_current_user)) -> Response:
    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user)
        content = export_simpl_tva_csv(ws["model"], ws["recu"]["tva"])
        return PlainTextResponse(
            content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="MenaraPrefa_SIMPL_TVA_2026.csv"'},
        )


@app.get("/api/export/loi6921.csv")
def download_loi6921_csv(user: dict[str, Any] = Depends(get_current_user)) -> Response:
    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user)
        content = export_loi6921_csv(ws["week_schedule"])
        return PlainTextResponse(
            content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="MenaraPrefa_Loi69-21.csv"'},
        )


@app.get("/api/export/pack-conseil.html")
def download_pack_conseil(
    ratios: str | None = None,
    mode: str = "evolution",
    year: int = 2026,
    user: dict[str, Any] = Depends(get_current_user),
) -> HTMLResponse:
    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user)
        plan13_comb = compute_13s(ws["model"], ws["daily"], ws["active_scenario"]["h13s"], "comb")
        selected_ratios = [r.strip() for r in ratios.split(",") if r.strip()] if ratios else None
        html = export_pack_conseil_html(
            ws["model"],
            ws["plan13_ref"],
            plan13_comb,
            ws["active_scenario"]["name"],
            selected_ratios=selected_ratios,
            compare_mode=mode,
            scenario_ratios=ws["scenario_ratios"],
            monthly_closes=ws["monthly_closes"],
            morning_alerts=ws["morning_alerts"],
            selected_year=year,
        )
        return HTMLResponse(html)


@app.get("/api/export/cgnc.xlsx")
def download_cgnc_xlsx(
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(get_current_user),
) -> Response:
    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user, stress_id=stress_id)
        data = export_cgnc_xlsx(ws)
        log_audit(conn, user, "EXPORT_XLSX", "EXPORT", {"scenario": ws["active_scenario"]["name"], "bytes": len(data)})
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="MenaraPrefa_CGNC_2024_2028.xlsx"'},
    )


@app.get("/api/export/conseil.pptx")
def download_conseil_pptx_get(
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(get_current_user),
) -> Response:
    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user, stress_id=stress_id)
        data = export_conseil_pptx(ws)
        log_audit(conn, user, "EXPORT_PPTX", "EXPORT", {"scenario": ws["active_scenario"]["name"], "slides": 8, "bytes": len(data)})
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={"Content-Disposition": 'attachment; filename="MenaraPrefa_Pack_Conseil_2026.pptx"'},
    )


@app.post("/api/export/conseil.pptx")
def download_conseil_pptx_post(
    req: ConseilPptxReq,
    user: dict[str, Any] = Depends(get_current_user),
) -> Response:
    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user, stress_id=req.stress_id or "ref")
        data = export_conseil_pptx(ws, executive_summary=req.executive_summary)
        log_audit(
            conn,
            user,
            "EXPORT_PPTX",
            "EXPORT",
            {"scenario": ws["active_scenario"]["name"], "slides": 8, "custom_summary": bool(req.executive_summary.strip()), "bytes": len(data)},
        )
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={"Content-Disposition": 'attachment; filename="MenaraPrefa_Pack_Conseil_2026.pptx"'},
    )


@app.post("/api/export/conseil/draft-summary")
def draft_conseil_summary_api(
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user, stress_id=stress_id)
        _, frozen_map = _load_monthly_closes(conn, 2026)
        cs = get_copilot_settings(conn)
        local_key = resolve_local_api_key(conn) if cs["provider"] == "local" else ""
        gemini_key, _ = resolve_gemini_api_key(conn) if cs["provider"] == "gemini" else ("", "")

    prompt = (
        "Rédige en français un Briefing IA Comité Mensuel structuré pour la Slide 8 du Pack DG Menara Préfa Global : "
        "exactement 5 puces commençant par '• ', chiffrées en MDH, couvrant : "
        "(1) Faits marquants (CA/EBE/RN), (2) Risques cash/DSO/Loi 69-21/LCN, et (3-5) 3 arbitrages recommandés."
    )
    source = "deterministe"
    summary = build_default_executive_summary(ws)
    try:
        if cs["provider"] == "local" and cs["has_local_config"] and cs["local_model"]:
            res = run_local_copilot_turn(
                question=prompt,
                ws_payload=ws,
                frozen_map=frozen_map,
                local_base_url=cs["local_base_url"],
                local_model=cs["local_model"],
                local_api_key=local_key,
                local_private_context=bool(cs["local_private_context"]),
                history=[],
                context_tag="etats",
                context_note="Pack Conseil Slide 8",
            )
            if res.get("reply") and res.get("mode") != "offline":
                summary = res["reply"].strip()
                source = f"local ({res.get('model') or cs['local_model']})"
        elif cs["provider"] == "gemini" and gemini_key:
            res = run_copilot_turn(
                question=prompt,
                ws_payload=ws,
                frozen_map=frozen_map,
                api_key=gemini_key,
                model=cs["model"],
                history=[],
                context_tag="etats",
                context_note="Pack Conseil Slide 8",
            )
            if res.get("reply") and res.get("mode") != "offline":
                summary = res["reply"].strip()
                source = f"gemini ({res.get('model') or cs['model']})"
    except Exception:
        pass
    return {"summary": summary, "source": source}


@app.get("/api/export/dossier-banque.pptx")
def download_dossier_banque_pptx(
    stress_id: str = Query(default="comb"),
    user: dict[str, Any] = Depends(get_current_user),
) -> Response:
    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user, stress_id=stress_id)
        data = export_dossier_banque_pptx(ws)
        log_audit(conn, user, "EXPORT_DOSSIER_BANQUE_PPTX", "EXPORT", {"scenario": ws["active_scenario"]["name"], "slides": 6, "bytes": len(data)})
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={"Content-Disposition": 'attachment; filename="MenaraPrefa_Dossier_Banques_AWB_BCP.pptx"'},
    )


# ---------------------------------------------------------------------------
# Banques AWB / BCP & Rapprochement Quotidien (PR #4)
# ---------------------------------------------------------------------------
@app.post("/api/banks/import")
async def import_bank_statement_api(
    file: UploadFile | None = File(default=None),
    test_kit_id: str | None = Form(default=None),
    bank: str = Form(default="AUTO"),
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_treasury_write),
) -> dict[str, Any]:
    if test_kit_id:
        try:
            kit_bank, filename, raw_bytes = get_bank_test_kit_file(test_kit_id.strip())
            if bank.strip().upper() == "AUTO":
                bank = kit_bank
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    elif file is not None:
        filename = (file.filename or "releve.csv").strip()
        raw_bytes = await file.read()
        if not raw_bytes:
            raise HTTPException(status_code=400, detail="Fichier relevé vide.")
        if len(raw_bytes) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Relevé bancaire trop volumineux (max 10 Mo).")
    else:
        raise HTTPException(status_code=400, detail="Veuillez fournir un relevé bancaire ou choisir un kit de test.")

    try:
        parsed = parse_bank_statement(filename, raw_bytes, explicit_bank=bank)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    ts = now_iso()
    imported_cnt = 0
    dup_cnt = 0
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO bank_statements(
                bank, filename, fmt, period_start, period_end,
                opening_balance, closing_balance, tx_count, dup_count, imported_by, imported_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                parsed["bank"],
                filename,
                parsed["format"],
                parsed["period_start"],
                parsed["period_end"],
                parsed["opening_balance"],
                parsed["closing_balance"],
                0,
                0,
                user["full_name"],
                ts,
            ),
        )
        st_id = cur.lastrowid
        for tx in parsed["transactions"]:
            exists = conn.execute(
                "SELECT id FROM bank_transactions WHERE dedup_hash = ?",
                (tx["dedup_hash"],),
            ).fetchone()
            if exists:
                dup_cnt += 1
                continue
            conn.execute(
                """INSERT INTO bank_transactions(
                    statement_id, bank, tx_date, value_date, label, reference,
                    amount_mad, direction, dedup_hash, status
                ) VALUES (?,?,?,?,?,?,?,?,?,'UNMATCHED')""",
                (
                    st_id,
                    tx["bank"],
                    tx["tx_date"],
                    tx["value_date"],
                    tx["label"],
                    tx["reference"],
                    tx["amount_mad"],
                    tx["direction"],
                    tx["dedup_hash"],
                ),
            )
            imported_cnt += 1
        conn.execute(
            "UPDATE bank_statements SET tx_count = ?, dup_count = ? WHERE id = ?",
            (imported_cnt, dup_cnt, st_id),
        )
        log_audit(
            conn,
            user,
            "BANK_IMPORT",
            "BANK_STATEMENT",
            {
                "statement_id": st_id,
                "bank": parsed["bank"],
                "filename": filename,
                "format": parsed["format"],
                "imported": imported_cnt,
                "duplicates_skipped": dup_cnt,
                "closing_balance": parsed["closing_balance"],
            },
        )
        ws = _build_workspace_payload(conn, user, stress_id=stress_id)
    return {
        "statement_id": st_id,
        "bank": parsed["bank"],
        "format": parsed["format"],
        "imported_count": imported_cnt,
        "duplicate_count": dup_cnt,
        "closing_balance": parsed["closing_balance"],
        "workspace": ws,
    }


@app.post("/api/banks/reconcile")
def reconcile_bank_tx_api(
    req: BankReconcileReq,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_treasury_write),
) -> dict[str, Any]:
    action = (req.action or "match").strip().lower()
    if action not in ("match", "ignore", "unmatch"):
        raise HTTPException(status_code=400, detail="Action de rapprochement invalide.")
    ts = now_iso()
    with get_conn() as conn:
        tx = conn.execute("SELECT * FROM bank_transactions WHERE id = ?", (req.transaction_id,)).fetchone()
        if not tx:
            raise HTTPException(status_code=404, detail="Mouvement bancaire introuvable.")
        if action == "ignore":
            conn.execute(
                """UPDATE bank_transactions
                   SET status = 'IGNORED', matched_schedule_id = NULL, match_score = 0, matched_by = ?, matched_at = ?
                   WHERE id = ?""",
                (user["full_name"], ts, req.transaction_id),
            )
            log_audit(conn, user, "BANK_TX_IGNORE", "BANK_TX", {"transaction_id": req.transaction_id})
        elif action == "unmatch":
            prev_sched = tx["matched_schedule_id"]
            conn.execute(
                """UPDATE bank_transactions
                   SET status = 'UNMATCHED', matched_schedule_id = NULL, match_score = 0, matched_by = NULL, matched_at = NULL
                   WHERE id = ?""",
                (req.transaction_id,),
            )
            if prev_sched:
                conn.execute(
                    "UPDATE week_schedule SET is_paid = 0, paid_at = NULL, paid_by = NULL WHERE id = ?",
                    (prev_sched,),
                )
            log_audit(conn, user, "BANK_TX_UNMATCH", "BANK_TX", {"transaction_id": req.transaction_id, "schedule_id": prev_sched})
        else:
            if not req.schedule_id:
                raise HTTPException(status_code=400, detail="Veuillez indiquer l'échéance S1 à rapprocher.")
            sched = conn.execute("SELECT * FROM week_schedule WHERE id = ?", (req.schedule_id,)).fetchone()
            if not sched:
                raise HTTPException(status_code=404, detail="Ligne d'échéancier S1 introuvable.")
            sugg = score_bank_matches([dict(tx)], [dict(sched)]).get(int(tx["id"]))
            score_val = int(sugg["score"]) if sugg else 100
            conn.execute(
                """UPDATE bank_transactions
                   SET status = 'MATCHED', matched_schedule_id = ?, match_score = ?, matched_by = ?, matched_at = ?
                   WHERE id = ?""",
                (req.schedule_id, score_val, user["full_name"], ts, req.transaction_id),
            )
            conn.execute(
                "UPDATE week_schedule SET is_paid = 1, paid_at = ?, paid_by = ? WHERE id = ?",
                (ts, user["full_name"], req.schedule_id),
            )
            log_audit(
                conn,
                user,
                "BANK_RECONCILE",
                "BANK_TX",
                {
                    "transaction_id": req.transaction_id,
                    "schedule_id": req.schedule_id,
                    "tiers": sched["tiers"],
                    "is_loi69": bool(sched["is_loi69"]),
                    "score": score_val,
                },
            )
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.post("/api/banks/reconcile/bulk")
def reconcile_bank_bulk_api(
    req: BankBulkReconcileReq,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_treasury_write),
) -> dict[str, Any]:
    threshold = max(55, min(100, int(req.min_score)))
    ts = now_iso()
    matched_count = 0
    with get_conn() as conn:
        txs = [dict(r) for r in conn.execute("SELECT * FROM bank_transactions WHERE status = 'UNMATCHED' ORDER BY id ASC").fetchall()]
        scheds = [dict(r) for r in conn.execute("SELECT * FROM week_schedule WHERE is_paid = 0 ORDER BY id ASC").fetchall()]
        suggestions = score_bank_matches(txs, scheds)
        used_schedules: set[int] = set()
        # Sort highest score first so strongest matches claim schedule items first
        ordered = sorted(suggestions.items(), key=lambda kv: kv[1]["score"], reverse=True)
        for tx_id, cand in ordered:
            if cand["score"] < threshold:
                continue
            sid = int(cand["schedule_id"])
            if sid in used_schedules:
                continue
            used_schedules.add(sid)
            conn.execute(
                """UPDATE bank_transactions
                   SET status = 'MATCHED', matched_schedule_id = ?, match_score = ?, matched_by = ?, matched_at = ?
                   WHERE id = ?""",
                (sid, cand["score"], user["full_name"], ts, tx_id),
            )
            conn.execute(
                "UPDATE week_schedule SET is_paid = 1, paid_at = ?, paid_by = ? WHERE id = ?",
                (ts, user["full_name"], sid),
            )
            matched_count += 1
        if matched_count:
            log_audit(
                conn,
                user,
                "BANK_RECONCILE_BULK",
                "BANK_TX",
                {"matched_count": matched_count, "min_score": threshold},
            )
        ws = _build_workspace_payload(conn, user, stress_id=stress_id)
    return {"matched_count": matched_count, "workspace": ws}


@app.post("/api/banks/apply-morning-position")
def apply_bank_morning_position_api(
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_treasury_write),
) -> dict[str, Any]:
    ts = now_iso()
    updated: dict[str, float] = {}
    with get_conn() as conn:
        for bank_code, col in (("AWB", "awb_matin"), ("BCP", "bcp_matin")):
            row = conn.execute(
                "SELECT closing_balance FROM bank_statements WHERE bank = ? AND closing_balance IS NOT NULL ORDER BY id DESC LIMIT 1",
                (bank_code,),
            ).fetchone()
            if row and row["closing_balance"] is not None:
                val = float(row["closing_balance"])
                conn.execute(
                    f"UPDATE daily_cash SET {col} = ?, updated_at = ?, updated_by = ? WHERE id = 1",
                    (val, ts, user["full_name"]),
                )
                updated[bank_code] = val
        if not updated:
            raise HTTPException(status_code=400, detail="Aucun solde de clôture AWB ou BCP disponible dans les relevés importés.")
        log_audit(conn, user, "BANK_APPLY_POSITION", "DAILY_CASH", updated)
        ws = _build_workspace_payload(conn, user, stress_id=stress_id)
    return {"updated": updated, "workspace": ws}


@app.delete("/api/banks/statements/{statement_id}")
def delete_bank_statement_api(
    statement_id: int,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_treasury_write),
) -> dict[str, Any]:
    with get_conn() as conn:
        st = conn.execute("SELECT * FROM bank_statements WHERE id = ?", (statement_id,)).fetchone()
        if not st:
            raise HTTPException(status_code=404, detail="Relevé bancaire introuvable.")
        conn.execute("DELETE FROM bank_statements WHERE id = ?", (statement_id,))
        log_audit(
            conn,
            user,
            "BANK_DELETE_STATEMENT",
            "BANK_STATEMENT",
            {"statement_id": statement_id, "bank": st["bank"], "filename": st["filename"]},
        )
        return _build_workspace_payload(conn, user, stress_id=stress_id)


# ---------------------------------------------------------------------------
# Coffre Documentaire & OCR IA PDF (PR #6 — Quota strict 150 Mo VPS)
# ---------------------------------------------------------------------------
@app.get("/api/vault")
def list_vault_api(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user)
    return {
        "documents": ws["vault_documents"],
        "quota": ws["vault_quota"],
        "test_kit": ws["vault_test_kit"],
    }


@app.post("/api/vault/upload")
async def upload_vault_document_api(
    file: UploadFile | None = File(default=None),
    test_kit_id: str | None = Form(default=None),
    pole: str = Form(default="AUTO"),
    fiscal_year: int | None = Form(default=None),
    period_month: int | None = Form(default=None),
    use_ai: bool = Form(default=False),
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    if test_kit_id:
        try:
            kit_pole, filename, raw_bytes = get_vault_test_kit_file(test_kit_id.strip())
            if pole.strip().upper() == "AUTO":
                pole = kit_pole
            mime_type = "application/pdf"
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    elif file is not None:
        filename = Path(file.filename or "document.pdf").name
        raw_bytes = await file.read()
        if not raw_bytes:
            raise HTTPException(status_code=400, detail="Fichier document vide.")
        mime_type = file.content_type or ("application/pdf" if filename.lower().endswith(".pdf") else "application/octet-stream")
    else:
        raise HTTPException(status_code=400, detail="Veuillez sélectionner un document PDF ou un kit de test.")

    size_bytes = len(raw_bytes)
    if size_bytes > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Fichier individuel trop volumineux (max 25 Mo).")

    extracted = extract_vault_fields(
        filename,
        raw_bytes,
        explicit_pole=pole if isinstance(pole, str) else "AUTO",
        explicit_year=fiscal_year if isinstance(fiscal_year, int) else None,
        explicit_month=period_month if isinstance(period_month, int) else None,
    )
    ai_enriched = 0
    ts = now_iso()

    ai_ctx: dict[str, Any] | None = None
    with get_conn() as conn:
        used_now = int(conn.execute("SELECT COALESCE(SUM(size_bytes), 0) FROM vault_documents").fetchone()[0])
        if used_now + size_bytes > VAULT_QUOTA_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Quota du coffre documentaire atteint (150 Mo max sur VPS). Exportez en ZIP ou supprimez d'anciens justificatifs.",
            )
        if use_ai and user.get("role") == "DAF":
            cs = get_copilot_settings(conn)
            _, frozen_map = _load_monthly_closes(conn, 2026)
            ws_tmp = _build_workspace_payload(conn, user, stress_id=stress_id)
            local_key = resolve_local_api_key(conn) if cs["provider"] == "local" else ""
            gemini_key, _ = resolve_gemini_api_key(conn) if cs["provider"] == "gemini" else ("", "")
            ai_ctx = {"cs": cs, "frozen_map": frozen_map, "ws_tmp": ws_tmp, "local_key": local_key, "gemini_key": gemini_key}

    # Appel réseau IA hors transaction SQLite (évite tout verrouillage WAL)
    if ai_ctx is not None:
        try:
            cs = ai_ctx["cs"]
            excerpt_clean = extracted.get("excerpt", "")
            if cs["provider"] == "local" and cs["has_local_config"] and cs["local_model"]:
                r_ai = run_local_copilot_turn(
                    question=f"Résume en 1 phrase comptable ce justificatif Menara Préfa ({extracted['pole']}) : {excerpt_clean}",
                    ws_payload=ai_ctx["ws_tmp"],
                    frozen_map=ai_ctx["frozen_map"],
                    local_base_url=cs["local_base_url"],
                    local_model=cs["local_model"],
                    local_api_key=ai_ctx["local_key"],
                    local_private_context=bool(cs["local_private_context"]),
                    history=[],
                    context_tag="audit",
                    context_note="OCR Coffre",
                )
                if r_ai.get("reply") and r_ai.get("mode") != "offline":
                    extracted["ai_note"] = r_ai["reply"].strip()[:240]
                    ai_enriched = 1
            elif cs["provider"] == "gemini" and ai_ctx["gemini_key"]:
                redacted = re.sub(r"\b\d{15}\b", "[ICE_MASQUE]", excerpt_clean)
                r_ai = run_copilot_turn(
                    question=f"Résume en 1 phrase comptable ce justificatif anonymisé ({extracted['pole']}) : {redacted}",
                    ws_payload=ai_ctx["ws_tmp"],
                    frozen_map=ai_ctx["frozen_map"],
                    api_key=ai_ctx["gemini_key"],
                    model=cs["model"],
                    history=[],
                    context_tag="audit",
                    context_note="OCR Coffre anonymisé",
                )
                if r_ai.get("reply") and r_ai.get("mode") != "offline":
                    extracted["ai_note"] = r_ai["reply"].strip()[:240]
                    ai_enriched = 1
        except Exception:
            pass

    vault_dir = get_vault_dir()
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", filename)[:90] or "doc.pdf"
    stored_file = vault_dir / f"{secrets.token_hex(6)}_{safe_name}"
    stored_file.write_bytes(raw_bytes)

    with get_conn() as conn:
        title = Path(filename).stem.replace("_", " ")[:120]
        cur = conn.execute(
            """INSERT INTO vault_documents(
                title, filename, stored_path, mime_type, size_bytes,
                fiscal_year, period_month, pole, extracted_json,
                ai_enriched, status, applied_module, uploaded_by, uploaded_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,'INDEXE',NULL,?,?)""",
            (
                title,
                filename,
                str(stored_file),
                mime_type,
                size_bytes,
                extracted["fiscal_year"],
                extracted["period_month"],
                extracted["pole"],
                json.dumps(extracted, ensure_ascii=False),
                ai_enriched,
                user["full_name"],
                ts,
            ),
        )
        doc_id = cur.lastrowid
        log_audit(
            conn,
            user,
            "VAULT_UPLOAD",
            "VAULT",
            {
                "doc_id": doc_id,
                "filename": filename,
                "pole": extracted["pole"],
                "amount_mad": extracted["amount_mad"],
                "size_bytes": size_bytes,
                "ai_enriched": bool(ai_enriched),
            },
        )
        ws = _build_workspace_payload(conn, user, stress_id=stress_id)
    return {"doc_id": doc_id, "extracted": extracted, "ai_enriched": bool(ai_enriched), "workspace": ws}


@app.post("/api/vault/{doc_id}/apply-recu")
def apply_vault_to_recu_api(
    doc_id: int,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    ts = now_iso()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM vault_documents WHERE id = ?", (doc_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Document introuvable dans le coffre.")
        try:
            ext = json.loads(row["extracted_json"] or "{}")
        except json.JSONDecodeError:
            ext = {}
        mod = ext.get("target_recu_module")
        amt = ext.get("amount_mad")
        p_idx = int(ext.get("target_period_index") or 0)
        yr = int(row["fiscal_year"] or 2026)
        if mod not in ("tva", "paie", "is"):
            raise HTTPException(status_code=400, detail="Ce pôle documentaire ne correspond pas à un reçu TVA, CNSS/Paie ou IS.")
        if amt is None or float(amt) <= 0:
            raise HTTPException(status_code=400, detail="Aucun montant MAD exploitable détecté sur ce justificatif.")
        if mod in ("tva", "paie"):
            mc = conn.execute(
                "SELECT status FROM monthly_closes WHERE year = ? AND month_index = ?",
                (yr, p_idx),
            ).fetchone()
            if mc and mc["status"] == "CLOSED":
                raise HTTPException(
                    status_code=409,
                    detail="Ce mois est clôturé (CLOSED). Rouvrez la clôture mensuelle (DAF) avant d'appliquer ce justificatif.",
                )
        conn.execute(
            """INSERT INTO recu_entries(module, year, period_index, amount_mad, updated_at, updated_by)
               VALUES (?,?,?,?,?,?)
               ON CONFLICT(module, year, period_index) DO UPDATE SET
                 amount_mad=excluded.amount_mad, updated_at=excluded.updated_at, updated_by=excluded.updated_by""",
            (mod, yr, p_idx, float(amt), ts, user["full_name"]),
        )
        conn.execute(
            "UPDATE vault_documents SET status = 'VALIDE', applied_module = ? WHERE id = ?",
            (mod, doc_id),
        )
        log_audit(
            conn,
            user,
            "VAULT_APPLY_RECU",
            "VAULT",
            {"doc_id": doc_id, "module": mod, "year": yr, "period_index": p_idx, "amount_mad": float(amt)},
        )
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.get("/api/vault/export.zip")
def export_vault_zip_api(user: dict[str, Any] = Depends(get_current_user)) -> Response:
    with get_conn() as conn:
        docs = [dict(r) for r in conn.execute("SELECT * FROM vault_documents ORDER BY id DESC").fetchall()]
        data = export_vault_zip(docs)
        log_audit(conn, user, "VAULT_EXPORT_ZIP", "VAULT", {"count": len(docs), "bytes": len(data)})
    return Response(
        content=data,
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="MenaraPrefa_Coffre_Documentaire.zip"'},
    )


@app.get("/api/vault/{doc_id}/download")
def download_vault_doc_api(doc_id: int, user: dict[str, Any] = Depends(get_current_user)) -> Response:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM vault_documents WHERE id = ?", (doc_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Document introuvable dans le coffre.")
        p = Path(row["stored_path"])
        if not p.exists():
            raise HTTPException(status_code=404, detail="Fichier physique introuvable sur disque.")
        data = p.read_bytes()
    safe_dl = re.sub(r'[^A-Za-z0-9._-]+', '_', Path(row["filename"]).name)[:90] or "document.pdf"
    safe_mime = "application/pdf" if safe_dl.lower().endswith(".pdf") else "application/octet-stream"
    return Response(
        content=data,
        media_type=safe_mime,
        headers={"Content-Disposition": f'attachment; filename="{safe_dl}"'},
    )


@app.delete("/api/vault/{doc_id}")
def delete_vault_doc_api(
    doc_id: int,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM vault_documents WHERE id = ?", (doc_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Document introuvable dans le coffre.")
        try:
            Path(row["stored_path"]).unlink(missing_ok=True)
        except OSError:
            pass
        conn.execute("DELETE FROM vault_documents WHERE id = ?", (doc_id,))
        log_audit(conn, user, "VAULT_DELETE", "VAULT", {"doc_id": doc_id, "filename": row["filename"]})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


# ---------------------------------------------------------------------------
# Connecteur ERP (X-ERP-Key), Balance Âgée Réelle & Analytique Béton (PR #7)
# ---------------------------------------------------------------------------
def _apply_erp_datasets(
    conn,
    *,
    source: str,
    aged_rows: list[dict[str, Any]] | None = None,
    fam_rows: list[dict[str, Any]] | None = None,
) -> dict[str, int]:
    ts = now_iso()
    counts = {"aged_balances": 0, "analytics_families": 0}
    if aged_rows:
        conn.execute("DELETE FROM aged_balances")
        for r in aged_rows:
            side = str(r.get("side") or "AR").upper()
            if side not in ("AR", "AP"):
                side = "AR"
            b0 = max(0.0, float(r.get("bucket_0_30") or 0.0))
            b1 = max(0.0, float(r.get("bucket_31_60") or 0.0))
            b2 = max(0.0, float(r.get("bucket_61_90") or 0.0))
            b3 = max(0.0, float(r.get("bucket_90_plus") or 0.0))
            tot = round(b0 + b1 + b2 + b3, 2)
            tiers = str(r.get("tiers") or "").strip()[:120]
            if not tiers:
                continue
            conn.execute(
                """INSERT INTO aged_balances(
                    side, tiers, ice, bucket_0_30, bucket_31_60, bucket_61_90, bucket_90_plus, total_mad, source, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (side, tiers, str(r.get("ice") or "—")[:32], b0, b1, b2, b3, tot, source[:60], ts),
            )
            counts["aged_balances"] += 1
    if fam_rows:
        for r in fam_rows:
            fam = str(r.get("family") or "").strip()[:80]
            if not fam:
                continue
            conn.execute(
                """INSERT INTO analytics_families(
                    fiscal_year, family, ca_budget, ca_reel, cout_budget, cout_reel, updated_at
                ) VALUES (2026,?,?,?,?,?,?)
                ON CONFLICT(family) DO UPDATE SET
                    ca_budget=excluded.ca_budget,
                    ca_reel=excluded.ca_reel,
                    cout_budget=excluded.cout_budget,
                    cout_reel=excluded.cout_reel,
                    updated_at=excluded.updated_at""",
                (
                    fam,
                    max(0.0, float(r.get("ca_budget") or 0.0)),
                    max(0.0, float(r.get("ca_reel") or 0.0)),
                    max(0.0, float(r.get("cout_budget") or 0.0)),
                    max(0.0, float(r.get("cout_reel") or 0.0)),
                    ts,
                ),
            )
            counts["analytics_families"] += 1
    return counts


@app.get("/api/erp/keys")
def list_erp_keys_api(user: dict[str, Any] = Depends(require_daf)) -> dict[str, Any]:
    with get_conn() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT id, label, key_prefix, created_by, created_at, revoked_at, last_used_at FROM erp_api_keys ORDER BY id DESC"
            ).fetchall()
        ]
    return {"keys": rows}


@app.post("/api/erp/keys")
def create_erp_key_api(
    req: ErpKeyCreateReq,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    label = (req.label or "Connecteur ERP Menara").strip()[:80] or "Connecteur ERP Menara"
    raw_key, key_hash, key_prefix = generate_erp_key()
    ts = now_iso()
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO erp_api_keys(label, key_hash, key_prefix, created_by, created_at) VALUES (?,?,?,?,?)",
            (label, key_hash, key_prefix, user["full_name"], ts),
        )
        key_id = cur.lastrowid
        log_audit(conn, user, "ERP_KEY_CREATED", "ERP", {"key_id": key_id, "label": label, "prefix": key_prefix})
        ws = _build_workspace_payload(conn, user, stress_id=stress_id)
    return {"id": key_id, "label": label, "key_prefix": key_prefix, "api_key": raw_key, "workspace": ws}


@app.delete("/api/erp/keys/{key_id}")
def revoke_erp_key_api(
    key_id: int,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_daf),
) -> dict[str, Any]:
    ts = now_iso()
    with get_conn() as conn:
        row = conn.execute("SELECT id, label, key_prefix FROM erp_api_keys WHERE id = ?", (key_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Clé API ERP introuvable.")
        conn.execute("UPDATE erp_api_keys SET revoked_at = ? WHERE id = ?", (ts, key_id))
        log_audit(conn, user, "ERP_KEY_REVOKED", "ERP", {"key_id": key_id, "label": row["label"], "prefix": row["key_prefix"]})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.post("/api/erp/ingest")
def erp_webhook_ingest_api(
    req: ErpIngestReq,
    x_erp_key: str | None = Header(default=None),
) -> dict[str, Any]:
    raw_key = (x_erp_key or "").strip() if isinstance(x_erp_key, str) else ""
    if not raw_key:
        raise HTTPException(status_code=401, detail="En-tête X-ERP-Key manquant.")
    kh = hash_erp_key(raw_key)
    ts = now_iso()
    with get_conn() as conn:
        key_row = conn.execute(
            "SELECT * FROM erp_api_keys WHERE key_hash = ? AND revoked_at IS NULL",
            (kh,),
        ).fetchone()
        if not key_row:
            raise HTTPException(status_code=401, detail="Clé X-ERP-Key invalide ou révoquée.")
        if not req.aged_balances and not req.analytics_families:
            raise HTTPException(status_code=400, detail="Aucune donnée (aged_balances ou analytics_families) fournie.")
        counts = _apply_erp_datasets(
            conn,
            source=req.source or key_row["label"],
            aged_rows=req.aged_balances,
            fam_rows=req.analytics_families,
        )
        conn.execute("UPDATE erp_api_keys SET last_used_at = ? WHERE id = ?", (ts, key_row["id"]))
        log_audit(
            conn,
            {"full_name": f"ERP ({key_row['label']})", "role": "SYSTEM"},
            "ERP_WEBHOOK_INGEST",
            "ERP",
            {"key_prefix": key_row["key_prefix"], **counts},
        )
    return {"status": "ok", "key_label": key_row["label"], "ingested": counts}


@app.post("/api/erp/import-file")
async def erp_import_file_api(
    file: UploadFile | None = File(default=None),
    test_kit_id: str | None = Form(default=None),
    dataset: str = Form(default="aged_balances"),
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    ds = dataset if isinstance(dataset, str) else "aged_balances"
    if test_kit_id:
        try:
            ds, filename, raw_bytes = get_erp_test_kit_file(test_kit_id.strip())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    elif file is not None:
        filename = Path(file.filename or "erp.csv").name
        raw_bytes = await file.read()
        if not raw_bytes:
            raise HTTPException(status_code=400, detail="Fichier ERP vide.")
    else:
        raise HTTPException(status_code=400, detail="Veuillez sélectionner un fichier CSV ERP ou un kit de test.")

    try:
        rows = parse_erp_csv(raw_bytes, ds)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    with get_conn() as conn:
        counts = _apply_erp_datasets(
            conn,
            source=f"CSV ({filename})",
            aged_rows=rows if ds == "aged_balances" else None,
            fam_rows=rows if ds == "analytics_families" else None,
        )
        log_audit(conn, user, "ERP_FILE_IMPORT", "ERP", {"filename": filename, "dataset": ds, **counts})
        ws = _build_workspace_payload(conn, user, stress_id=stress_id)
    return {"dataset": ds, "ingested": counts, "workspace": ws}


# ---------------------------------------------------------------------------
# Sprint B : Lignes bancaires dynamiques (AWB/BCP/BOA/CIH...) & CRUD RAS (Art. 117 CGI)
# ---------------------------------------------------------------------------
class BankFacilityReq(BaseModel):
    bank_code: str
    bank_name: str
    cgnc_code: str = "514100"
    fc_used: float = 0.0
    fc_cap: float = 0.0
    lcn_used: float = 0.0
    lcn_cap: float = 0.0
    cautions: float = 0.0
    rate_pct: float = 5.4


class RasVendorReq(BaseModel):
    name: str
    ice: str
    attestation_status: str
    ras_rate: str = "0%"


@app.post("/api/banks/facilities")
def create_bank_facility_api(
    req: BankFacilityReq,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_treasury_write),
) -> dict[str, Any]:
    code = (req.bank_code or "").strip().upper()[:12]
    name = (req.bank_name or "").strip()[:80]
    if not code or not name:
        raise HTTPException(status_code=400, detail="Code banque et nom de l'établissement obligatoires.")
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO bank_facilities(bank_code, bank_name, cgnc_code, fc_used, fc_cap, lcn_used, lcn_cap, cautions, rate_pct, updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            (
                code, name, (req.cgnc_code or "514100").strip()[:12],
                max(0.0, float(req.fc_used)), max(0.0, float(req.fc_cap)),
                max(0.0, float(req.lcn_used)), max(0.0, float(req.lcn_cap)),
                max(0.0, float(req.cautions)), max(0.0, float(req.rate_pct)), now_iso(),
            ),
        )
        log_audit(conn, user, "CREATE_BANK_FACILITY", "BANQUES", {"bank_code": code, "bank_name": name})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.patch("/api/banks/facilities/{facility_id}")
def update_bank_facility_api(
    facility_id: int,
    req: BankFacilityReq,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_treasury_write),
) -> dict[str, Any]:
    with get_conn() as conn:
        cur = conn.execute("SELECT id FROM bank_facilities WHERE id = ?", (facility_id,)).fetchone()
        if not cur:
            raise HTTPException(status_code=404, detail="Ligne bancaire introuvable.")
        conn.execute(
            """
            UPDATE bank_facilities
            SET bank_code = ?, bank_name = ?, cgnc_code = ?, fc_used = ?, fc_cap = ?,
                lcn_used = ?, lcn_cap = ?, cautions = ?, rate_pct = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                (req.bank_code or "").strip().upper()[:12] or "BNK",
                (req.bank_name or "").strip()[:80] or "Banque",
                (req.cgnc_code or "514100").strip()[:12],
                max(0.0, float(req.fc_used)), max(0.0, float(req.fc_cap)),
                max(0.0, float(req.lcn_used)), max(0.0, float(req.lcn_cap)),
                max(0.0, float(req.cautions)), max(0.0, float(req.rate_pct)),
                now_iso(), facility_id,
            ),
        )
        log_audit(conn, user, "UPDATE_BANK_FACILITY", "BANQUES", {"facility_id": facility_id})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.delete("/api/banks/facilities/{facility_id}")
def delete_bank_facility_api(
    facility_id: int,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_treasury_write),
) -> dict[str, Any]:
    with get_conn() as conn:
        conn.execute("DELETE FROM bank_facilities WHERE id = ?", (facility_id,))
        log_audit(conn, user, "DELETE_BANK_FACILITY", "BANQUES", {"facility_id": facility_id})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.post("/api/ras-vendors")
def create_ras_vendor_api(
    req: RasVendorReq,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    name = (req.name or "").strip()[:100]
    ice = (req.ice or "").strip()[:20]
    att = (req.attestation_status or "").strip()[:80] or "À vérifier"
    rate = req.ras_rate if req.ras_rate in ("0%", "75%", "100%") else "100%"
    if not name or not ice:
        raise HTTPException(status_code=400, detail="Nom du prestataire et ICE obligatoires.")
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO ras_vendors(name, ice, attestation_status, ras_rate) VALUES (?,?,?,?)",
            (name, ice, att, rate),
        )
        log_audit(conn, user, "CREATE_RAS_VENDOR", "TVA", {"name": name, "ras_rate": rate})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.delete("/api/ras-vendors/{vendor_id}")
def delete_ras_vendor_api(
    vendor_id: int,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    with get_conn() as conn:
        conn.execute("DELETE FROM ras_vendors WHERE id = ?", (vendor_id,))
        log_audit(conn, user, "DELETE_RAS_VENDOR", "TVA", {"vendor_id": vendor_id})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


# ---------------------------------------------------------------------------
# Sprint C : Marchés BTP (3423), Portefeuille LCN, Immobilisations & XML SIMPL
# ---------------------------------------------------------------------------
class BtpContractReq(BaseModel):
    code_marche: str
    client: str
    projet: str
    montant_ht: float
    avancement_pct: float = 50.0
    retenue_pct: float = 10.0
    caution_type: str = "Caution Définitive AWB"
    caution_mad: float = 0.0
    date_reception_def: str = "2027-06-30"


class LcnCreateReq(BaseModel):
    ref_effet: str
    tireur: str
    banque: str = "AWB"
    montant_mad: float
    echeance: str
    taux_escompte_pct: float = 5.25
    jours_escompte: int = 45
    statut: str = "EN_PORTEFEUILLE"


class LcnStatusReq(BaseModel):
    statut: str


class FixedAssetReq(BaseModel):
    code_cgnc: str = "2332"
    designation: str
    categorie: str = "Matériel & outillage"
    valeur_brute: float
    date_acquisition: str = "2026-01-15"
    duree_ans: int = 10
    cumul_amort: float = 0.0


@app.post("/api/btp/contracts")
def create_btp_contract_api(
    req: BtpContractReq,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    code = (req.code_marche or "").strip()[:32]
    client = (req.client or "").strip()[:100]
    projet = (req.projet or "").strip()[:160]
    if not code or not client or req.montant_ht <= 0:
        raise HTTPException(status_code=400, detail="Code marché, client et montant HT (> 0) obligatoires.")
    av = min(100.0, max(0.0, float(req.avancement_pct)))
    ret_pct = min(20.0, max(0.0, float(req.retenue_pct)))
    ret_mad = round(float(req.montant_ht) * (av / 100.0) * (ret_pct / 100.0), 2)
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO btp_contracts(
                code_marche, client, projet, montant_ht, avancement_pct,
                retenue_pct, retenue_mad, caution_type, caution_mad,
                date_reception_def, statut, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                code, client, projet, float(req.montant_ht), av, ret_pct, ret_mad,
                (req.caution_type or "Caution Définitive AWB").strip()[:80],
                max(0.0, float(req.caution_mad)), (req.date_reception_def or "").strip()[:20],
                "EN_COURS", now_iso(),
            ),
        )
        log_audit(conn, user, "CREATE_BTP_CONTRACT", "BTP", {"code_marche": code, "client": client})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.post("/api/btp/contracts/{contract_id}/release-retention")
def release_btp_retention_api(
    contract_id: int,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM btp_contracts WHERE id = ?", (contract_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Marché BTP introuvable.")
        conn.execute(
            "UPDATE btp_contracts SET statut = 'MAINLEVEE', retenue_mad = 0, caution_mad = 0, updated_at = ? WHERE id = ?",
            (now_iso(), contract_id),
        )
        log_audit(conn, user, "RELEASE_BTP_RETENTION", "BTP", {"contract_id": contract_id, "code_marche": row["code_marche"]})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.delete("/api/btp/contracts/{contract_id}")
def delete_btp_contract_api(
    contract_id: int,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    with get_conn() as conn:
        conn.execute("DELETE FROM btp_contracts WHERE id = ?", (contract_id,))
        log_audit(conn, user, "DELETE_BTP_CONTRACT", "BTP", {"contract_id": contract_id})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.post("/api/lcn")
def create_lcn_api(
    req: LcnCreateReq,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_treasury_write),
) -> dict[str, Any]:
    ref = (req.ref_effet or "").strip()[:40]
    tireur = (req.tireur or "").strip()[:100]
    if not ref or not tireur or req.montant_mad <= 0:
        raise HTTPException(status_code=400, detail="Référence effet, tireur et montant (> 0) obligatoires.")
    statut = req.statut if req.statut in ("EN_PORTEFEUILLE", "ESCOMPTE", "ENCAISSE", "IMPAYE") else "EN_PORTEFEUILLE"
    jours = max(1, min(365, int(req.jours_escompte)))
    taux = max(0.0, float(req.taux_escompte_pct))
    agios = round(float(req.montant_mad) * (taux / 100.0) * jours / 360.0, 2)
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO lcn_portfolio(
                ref_effet, tireur, banque, montant_mad, echeance,
                taux_escompte_pct, jours_escompte, agios_mad, statut, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            (ref, tireur, (req.banque or "AWB").strip().upper()[:12], float(req.montant_mad), (req.echeance or "").strip()[:20], taux, jours, agios, statut, now_iso()),
        )
        log_audit(conn, user, "CREATE_LCN", "TRESORERIE", {"ref_effet": ref, "montant_mad": req.montant_mad})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.post("/api/lcn/{lcn_id}/status")
def update_lcn_status_api(
    lcn_id: int,
    req: LcnStatusReq,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_treasury_write),
) -> dict[str, Any]:
    if req.statut not in ("EN_PORTEFEUILLE", "ESCOMPTE", "ENCAISSE", "IMPAYE"):
        raise HTTPException(status_code=400, detail="Statut LCN invalide.")
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM lcn_portfolio WHERE id = ?", (lcn_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Effet LCN introuvable.")
        conn.execute("UPDATE lcn_portfolio SET statut = ?, updated_at = ? WHERE id = ?", (req.statut, now_iso(), lcn_id))
        log_audit(conn, user, "UPDATE_LCN_STATUS", "TRESORERIE", {"lcn_id": lcn_id, "statut": req.statut})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.delete("/api/lcn/{lcn_id}")
def delete_lcn_api(
    lcn_id: int,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_treasury_write),
) -> dict[str, Any]:
    with get_conn() as conn:
        conn.execute("DELETE FROM lcn_portfolio WHERE id = ?", (lcn_id,))
        log_audit(conn, user, "DELETE_LCN", "TRESORERIE", {"lcn_id": lcn_id})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.post("/api/assets")
def create_fixed_asset_api(
    req: FixedAssetReq,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    des = (req.designation or "").strip()[:140]
    if not des or req.valeur_brute <= 0:
        raise HTTPException(status_code=400, detail="Désignation et valeur brute (> 0) obligatoires.")
    duree = max(1, min(50, int(req.duree_ans)))
    brut = float(req.valeur_brute)
    cumul = min(brut, max(0.0, float(req.cumul_amort)))
    dea = round(brut / duree, 2)
    vna = round(max(0.0, brut - cumul), 2)
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO fixed_assets(
                code_cgnc, designation, categorie, valeur_brute,
                date_acquisition, duree_ans, cumul_amort, dea_annuelle, vna, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            ((req.code_cgnc or "2332").strip()[:12], des, (req.categorie or "Matériel & outillage").strip()[:60], brut, (req.date_acquisition or "").strip()[:20], duree, cumul, dea, vna, now_iso()),
        )
        log_audit(conn, user, "CREATE_FIXED_ASSET", "IMMOBILISATIONS", {"designation": des, "valeur_brute": brut})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.delete("/api/assets/{asset_id}")
def delete_fixed_asset_api(
    asset_id: int,
    stress_id: str = Query(default="ref"),
    user: dict[str, Any] = Depends(require_write),
) -> dict[str, Any]:
    with get_conn() as conn:
        conn.execute("DELETE FROM fixed_assets WHERE id = ?", (asset_id,))
        log_audit(conn, user, "DELETE_FIXED_ASSET", "IMMOBILISATIONS", {"asset_id": asset_id})
        return _build_workspace_payload(conn, user, stress_id=stress_id)


@app.get("/api/export/simpl-tva.xml")
def export_simpl_tva_xml_api(user: dict[str, Any] = Depends(get_current_user)) -> Response:
    from backend.btp import build_simpl_tva_xml

    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user)
    xml_bytes = build_simpl_tva_xml(ws, year=2026)
    return Response(
        content=xml_bytes,
        media_type="application/xml; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="MenaraPrefa_SIMPL_TVA_2026.xml"'},
    )


@app.get("/api/export/loi6921.xml")
def export_loi6921_xml_api(user: dict[str, Any] = Depends(get_current_user)) -> Response:
    from backend.btp import build_loi6921_xml

    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user)
    xml_bytes = build_loi6921_xml(ws)
    return Response(
        content=xml_bytes,
        media_type="application/xml; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="MenaraPrefa_Loi6921_2026.xml"'},
    )


# Monter le Frontend SPA sur /
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
