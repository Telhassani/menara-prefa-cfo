"""Application FastAPI principale — Cockpit Exécutif DAF Menara Préfa Global (MVP Phase 2)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.copilot import answer_copilot
from backend.db import (
    UPLOADS_DIR,
    create_session,
    get_conn,
    get_default_daf_user,
    get_user_by_token,
    init_db,
    log_audit,
    now_iso,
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
    export_cgnc_csv,
    export_loi6921_csv,
    export_pack_conseil_html,
    export_simpl_tva_csv,
)
from backend.importers import parse_csv_balance, parse_pdf_file, parse_xlsx_file

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = FastAPI(title="Menara Préfa Global — Cockpit Exécutif DAF (CGNC v2)", version="2.0.0")


@app.on_event("startup")
def _startup() -> None:
    init_db()


# ---------------------------------------------------------------------------
# Auth & RBAC Helpers
# ---------------------------------------------------------------------------
def get_current_user(x_auth_token: str | None = Header(default=None)) -> dict[str, Any]:
    with get_conn() as conn:
        user = get_user_by_token(conn, x_auth_token)
        if user:
            return user
        return get_default_daf_user(conn)


def require_write(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    if user["role"] == "LECTURE":
        raise HTTPException(status_code=403, detail="Rôle Lecture seule (CAC) : modification non autorisée.")
    return user


# ---------------------------------------------------------------------------
# Pydantic Models
# ---------------------------------------------------------------------------
class LoginReq(BaseModel):
    email: str
    password: str


class RoleSwitchReq(BaseModel):
    email: str


class ScenarioPatchReq(BaseModel):
    pilotes: dict[str, Any] | None = None
    h13s: dict[str, Any] | None = None
    ar_profile: dict[str, Any] | None = None
    ap_profile: dict[str, Any] | None = None
    budget_2026: dict[str, Any] | None = None
    reconcil: dict[str, Any] | None = None


class ScenarioCloneReq(BaseModel):
    name: str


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


class CopilotReq(BaseModel):
    question: str


class CloseLockReq(BaseModel):
    comment: str = ""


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
    audit_logs = [dict(r) for r in conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 40").fetchall()]
    users_list = [dict(r) for r in conn.execute("SELECT id, email, full_name, role FROM users ORDER BY id ASC").fetchall()]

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
@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "entity": "Menara Préfa Global", "version": "2.0.0"}


@app.post("/api/auth/login")
def login(req: LoginReq) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE lower(email) = lower(?)", (req.email.strip(),)).fetchone()
        if not row or not verify_password(req.password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Identifiants invalides.")
        user = {"id": row["id"], "email": row["email"], "full_name": row["full_name"], "role": row["role"]}
        token = create_session(conn, user["id"])
        log_audit(conn, user, "LOGIN", "AUTH", {"email": user["email"]})
        return {"token": token, "user": user}


@app.post("/api/auth/switch-role")
def switch_role(req: RoleSwitchReq) -> dict[str, Any]:
    """Bascule rapide de profil métier (démo RBAC DAF / Trésorier / Comptable / CAC)."""
    with get_conn() as conn:
        row = conn.execute("SELECT id, email, full_name, role FROM users WHERE lower(email) = lower(?)", (req.email.strip(),)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
        user = dict(row)
        token = create_session(conn, user["id"])
        log_audit(conn, user, "SWITCH_ROLE", "AUTH", {"role": user["role"]})
        return {"token": token, "user": user}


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


@app.post("/api/copilot")
def copilot_chat(req: CopilotReq, user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    with get_conn() as conn:
        ws = _build_workspace_payload(conn, user)
        reply = answer_copilot(
            req.question,
            ws["model"],
            ws["daily"],
            ws["active_scenario"]["h13s"],
            ws["week_schedule"],
            ws["active_scenario"]["budget_2026"],
            ws["active_scenario"]["name"],
            ws["audit_logs"],
        )
        return {"reply": reply}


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


# Monter le Frontend SPA sur /
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
