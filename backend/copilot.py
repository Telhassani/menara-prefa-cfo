"""Copilot IA DAF — Gemini 3.8 Flash / 3.5 Flash-Lite (REST stdlib) + Tool Calling Python CGNC + confidentialité stricte."""
from __future__ import annotations

import ipaddress
import json
import re
import threading
import time
import urllib.error
import urllib.request
from typing import Any, Callable
from urllib.parse import urlparse

from backend.engine import compute_13s, compute_60m

ALLOWED_PILOT_KEYS = frozenset(
    {
        "growth",
        "a61211",
        "a61212",
        "a61213",
        "a61219",
        "coefMat",
        "coefExt",
        "salaryGrowth",
        "dso",
        "dio",
        "dpo",
        "debtRate",
        "reintAnnuel",
        "deducAnnuel",
        "tvaRegime",
    }
)

ALLOWED_ACTION_TYPES = frozenset(
    {"update_pilotes", "clone_scenario", "activate_scenario", "add_task", "add_schedule_flow"}
)


def _mdh(v: float) -> str:
    s = f"{abs(v) / 1e6:.1f}".replace(".", ",")
    return f"−{s} MDH" if v < -1000 else f"{s} MDH"


def _signed_mdh(v: float) -> str:
    if abs(v) < 50_000:
        return "0,0 MDH"
    s = f"{abs(v) / 1e6:.1f}".replace(".", ",")
    return f"+{s} MDH" if v > 0 else f"−{s} MDH"


def _sanitize_pilot_overrides(raw: dict[str, Any] | None) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if not isinstance(raw, dict):
        return out
    for k, v in raw.items():
        if k not in ALLOWED_PILOT_KEYS:
            continue
        if k == "tvaRegime":
            if str(v) in ("Encaissement", "Débit"):
                out[k] = str(v)
        else:
            try:
                num = float(v)
            except (TypeError, ValueError):
                continue
            if -1000 <= num <= 1e10:
                out[k] = round(num, 2)
    return out


# ---------------------------------------------------------------------------
# 1. Contexte financier STRICTEMENT anonymisé (zéro fuite)
# ---------------------------------------------------------------------------
def build_anonymized_context(ws_payload: dict[str, Any], active_context: str = "general") -> dict[str, Any]:
    """Construit un résumé d'agrégats & ratios sans AUCUN nom de tiers, ICE, banque ni e-mail."""
    model = ws_payload["model"]
    active_sc = ws_payload["active_scenario"]
    daily = ws_payload["daily"]
    ref13 = ws_payload["plan13_ref"]
    comb13 = compute_13s(model, daily, active_sc["h13s"], "comb")
    h13s = active_sc["h13s"]
    recu = ws_payload.get("recu", {})
    closes = ws_payload.get("monthly_closes", [])
    schedule = ws_payload.get("week_schedule", [])
    budget = active_sc.get("budget_2026", {})

    open_69 = [w for w in schedule if w.get("is_loi69") and not w.get("is_paid")]
    open_69_total = sum(float(w.get("montant", 0.0)) for w in open_69)

    keep_totals = (
        "ca", "achats", "externes", "va", "personnel", "ebe", "rex", "rcai",
        "rnf", "tauxIS", "isDu", "css", "is", "rn", "caf",
        "fr", "bfg", "tn", "stocks", "clients", "fourn", "dettesFin", "cp",
    )
    annual: dict[str, Any] = {}
    for yr, yobj in model.items():
        t = yobj.get("totals", {})
        annual[yr] = {
            "is_real": bool(yobj.get("isReal")),
            "totals_mad": {k: round(float(t.get(k, 0.0)), 0) for k in keep_totals},
            "ratios": {k: round(float(v), 2) for k, v in yobj.get("ratios", {}).items()},
        }

    t26 = model["2026"]["totals"]
    return {
        "entity_profile": {
            "sector": "Industrie du béton préfabriqué (Maroc)",
            "scale": "≈700 MDH/an",
            "currency": "MAD (norme CGNC v2 / LF 50-25)",
        },
        "active_view": active_context or "general",
        "active_scenario": {
            "slug": active_sc["slug"],
            "name": active_sc["name"],
            "pilotes": _sanitize_pilot_overrides(active_sc.get("pilotes", {})),
        },
        "available_scenarios": [
            {"slug": s["slug"], "name": s["name"], "is_active": bool(s["is_active"])}
            for s in ws_payload.get("scenarios", [])
        ],
        "annual_2024_2028": annual,
        "cash_position_aggregates": {
            "total_banks_mad": round(float(daily.get("awb_matin", 0.0)) + float(daily.get("bcp_matin", 0.0)), 0),
            "cash_register_mad": round(float(daily.get("caisse_matin", 0.0)), 0),
            "lcn_day_mad": round(float(daily.get("lcn_remise_jour", 0.0)), 0),
            "pending_wires_mad": round(float(daily.get("virements_attente", 0.0)), 0),
        },
        "treasury_13s": {
            "plancher_mad": round(float(h13s.get("plancher", 0.0)), 0),
            "ligne_bancaire_mad": round(float(h13s.get("ligneBancaire", 0.0)), 0),
            "reference": {
                "open_mad": round(float(ref13["openInit"]), 0),
                "low_cash_mad": round(float(ref13["lowCash"]), 0),
                "low_week": ref13["lowWeek"],
                "close_end_mad": round(float(ref13["closeEnd"]), 0),
                "max_besoin_mad": round(float(ref13["maxBesoin"]), 0),
            },
            "stress_combine": {
                "low_cash_mad": round(float(comb13["lowCash"]), 0),
                "low_week": comb13["lowWeek"],
                "close_end_mad": round(float(comb13["closeEnd"]), 0),
                "max_besoin_mad": round(float(comb13["maxBesoin"]), 0),
            },
        },
        "fiscal_2026": {
            "tva_regime": active_sc.get("pilotes", {}).get("tvaRegime", "Encaissement"),
            "tva_nette_annuelle_mad": round(float(t26.get("tvaNette", 0.0)), 0),
            "tva_recus_saisis": sum(1 for x in recu.get("tva", []) if x is not None),
            "paie_recus_saisis": sum(1 for x in recu.get("paie", []) if x is not None),
            "rnf_2026_mad": round(float(t26.get("rnf", 0.0)), 0),
            "taux_is_2026_pct": round(float(t26.get("tauxIS", 0.0)) * 100.0, 1),
            "seuil_is_100m_atteint": bool(t26.get("rnf", 0.0) >= 100_000_000.0),
            "closed_months_count": sum(1 for c in closes if c.get("status") == "CLOSED"),
            "open_loi69_count": len(open_69),
            "open_loi69_total_mad": round(open_69_total, 0),
        },
        "budget_2026_vs_model": {
            "ca_budget_mad": round(float(budget.get("ca", 0.0)), 0),
            "ca_model_mad": round(float(t26.get("ca", 0.0)), 0),
            "ebe_budget_mad": round(float(budget.get("ebe", 0.0)), 0),
            "ebe_model_mad": round(float(t26.get("ebe", 0.0)), 0),
            "rn_budget_mad": round(float(budget.get("rn", 0.0)), 0),
            "rn_model_mad": round(float(t26.get("rn", 0.0)), 0),
        },
        "controls_summary": {
            "passed": ws_payload["controls"]["passed"],
            "total": ws_payload["controls"]["total"],
            "critical_failures": ws_payload["controls"]["critical_failures"],
        },
        "erp_aged_aggregates": {
            "dso_reel_j": round(float((ws_payload.get("erp_aged_summary") or {}).get("dso_real", 0.0)), 1),
            "dpo_reel_j": round(float((ws_payload.get("erp_aged_summary") or {}).get("dpo_real", 0.0)), 1),
            "ar_total_mad": round(float(((ws_payload.get("erp_aged_summary") or {}).get("ar") or {}).get("total", 0.0)), 0),
            "ar_overdue_60_plus_mad": round(float(((ws_payload.get("erp_aged_summary") or {}).get("ar") or {}).get("overdue_60_plus", 0.0)), 0),
            "ap_total_mad": round(float(((ws_payload.get("erp_aged_summary") or {}).get("ap") or {}).get("total", 0.0)), 0),
        },
        "precast_families_aggregates": [
            {
                "famille": str(f.get("family", "")),
                "ca_reel_mad": round(float(f.get("ca_reel", 0.0)), 0),
                "marge_brute_pct": round(float(f.get("marge_reel_pct", 0.0)), 1),
                "ecart_ca_budget_mad": round(float(f.get("ecart_ca", 0.0)), 0),
            }
            for f in ((ws_payload.get("erp_analytics_families") or {}).get("items") or [])
        ],
        "banking_aggregates": {
            "facilities_count": len(ws_payload.get("bank_facilities") or []),
            "total_credit_cap_mad": round(sum(float(b.get("fc_cap", 0.0)) + float(b.get("lcn_cap", 0.0)) for b in (ws_payload.get("bank_facilities") or [])), 0),
            "total_credit_used_mad": round(sum(float(b.get("fc_used", 0.0)) + float(b.get("lcn_used", 0.0)) for b in (ws_payload.get("bank_facilities") or [])), 0),
            "reconciled_tx_count": int(((ws_payload.get("bank_summary") or {}).get("reconciled_count") or 0)),
            "unmatched_tx_count": int(((ws_payload.get("bank_summary") or {}).get("unmatched_count") or 0)),
        },
    }


def build_local_private_context(ws_payload: dict[str, Any], active_context: str = "general") -> dict[str, Any]:
    """Étend le contexte anonymisé avec tiers/banques UNIQUEMENT pour le mode local privé opt-in."""
    ctx = build_anonymized_context(ws_payload, active_context=active_context)
    daily = ws_payload.get("daily", {})
    schedule = ws_payload.get("week_schedule", [])
    open_69 = [
        {
            "due_date": w.get("due_date", ""),
            "tiers": w.get("tiers", ""),
            "ice": w.get("ice", "—"),
            "anciennete": w.get("anciennete", "—"),
            "nature": w.get("nature", ""),
            "banque": w.get("banque", ""),
            "montant_mad": round(float(w.get("montant", 0.0)), 0),
        }
        for w in schedule
        if w.get("is_loi69") and not w.get("is_paid")
    ]
    upcoming_s1 = [
        {
            "due_date": w.get("due_date", ""),
            "tiers": w.get("tiers", ""),
            "nature": w.get("nature", ""),
            "banque": w.get("banque", ""),
            "montant_mad": round(float(w.get("montant", 0.0)), 0),
            "is_in": bool(w.get("is_in")),
            "is_loi69": bool(w.get("is_loi69")),
        }
        for w in schedule
        if not w.get("is_paid")
    ][:12]
    ctx["private_local_details"] = {
        "banks_mad": {
            "attijariwafa_bank": round(float(daily.get("awb_matin", 0.0)), 0),
            "bcp": round(float(daily.get("bcp_matin", 0.0)), 0),
            "caisse": round(float(daily.get("caisse_matin", 0.0)), 0),
        },
        "open_loi69_invoices": open_69,
        "upcoming_s1_schedule": upcoming_s1,
    }
    return ctx


# ---------------------------------------------------------------------------
# 2. Outils déterministes Python (simulations exactes & actions confirmables)
# ---------------------------------------------------------------------------
def run_what_if_simulation(
    base_pilotes: dict[str, Any],
    daily: dict[str, Any],
    h13s: dict[str, Any],
    frozen_map: dict[int, dict[str, Any]] | None,
    pilotes_overrides: dict[str, Any],
    stress_id: str = "ref",
) -> dict[str, Any]:
    clean_ov = _sanitize_pilot_overrides(pilotes_overrides)
    if stress_id not in ("ref", "delay4", "cadrop", "default", "comb"):
        stress_id = "ref"

    base_m = compute_60m(base_pilotes, frozen_months=frozen_map)
    new_pilotes = {**base_pilotes, **clean_ov}
    new_m = compute_60m(new_pilotes, frozen_months=frozen_map)

    base_13 = compute_13s(base_m, daily, h13s, stress_id)
    new_13 = compute_13s(new_m, daily, h13s, stress_id)

    bt, br = base_m["2026"]["totals"], base_m["2026"]["ratios"]
    nt, nr = new_m["2026"]["totals"], new_m["2026"]["ratios"]

    def pack(t: dict[str, Any], r: dict[str, Any], p13: dict[str, Any]) -> dict[str, Any]:
        return {
            "ca_mad": round(float(t["ca"]), 0),
            "ebe_mad": round(float(t["ebe"]), 0),
            "marge_ebe_pct": round(float(r["margeEBE"]), 2),
            "rn_mad": round(float(t["rn"]), 0),
            "rnf_mad": round(float(t["rnf"]), 0),
            "taux_is_pct": round(float(t["tauxIS"]) * 100.0, 1),
            "is_total_mad": round(float(t["is"]), 0),
            "bfg_mad": round(float(t["bfg"]), 0),
            "ccc_jours": round(float(r["ccc"]), 1),
            "tn_mad": round(float(t["tn"]), 0),
            "low_cash_13s_mad": round(float(p13["lowCash"]), 0),
            "low_week_13s": p13["lowWeek"],
            "max_besoin_13s_mad": round(float(p13["maxBesoin"]), 0),
        }

    b_pack = pack(bt, br, base_13)
    n_pack = pack(nt, nr, new_13)
    delta = {
        k: round(n_pack[k] - b_pack[k], 2)
        for k in b_pack
        if isinstance(b_pack[k], (int, float))
    }
    return {
        "applied_overrides": clean_ov,
        "stress_id": stress_id,
        "before_2026": b_pack,
        "after_2026": n_pack,
        "delta": delta,
    }


def build_proposed_action(
    action_type: str,
    title: str,
    rationale: str,
    payload: dict[str, Any],
    base_pilotes: dict[str, Any],
    daily: dict[str, Any],
    h13s: dict[str, Any],
    frozen_map: dict[int, dict[str, Any]] | None,
) -> dict[str, Any] | None:
    if action_type not in ALLOWED_ACTION_TYPES:
        return None
    clean_payload: dict[str, Any] = {}
    impact_preview: dict[str, Any] | None = None

    if action_type == "update_pilotes":
        ov = _sanitize_pilot_overrides(payload.get("pilotes") if isinstance(payload.get("pilotes"), dict) else payload)
        if not ov:
            return None
        clean_payload = {"pilotes": ov}
        sim = run_what_if_simulation(base_pilotes, daily, h13s, frozen_map, ov)
        impact_preview = {
            "delta_ebe_mad": sim["delta"]["ebe_mad"],
            "delta_rn_mad": sim["delta"]["rn_mad"],
            "delta_cash_13s_mad": sim["delta"]["low_cash_13s_mad"],
            "delta_ccc_jours": sim["delta"]["ccc_jours"],
            "seuil_is_after_pct": sim["after_2026"]["taux_is_pct"],
        }
    elif action_type == "clone_scenario":
        name = str(payload.get("name", "")).strip()[:60]
        if len(name) < 2:
            return None
        clean_payload = {"name": name}
        ov = _sanitize_pilot_overrides(payload.get("pilotes"))
        if ov:
            clean_payload["pilotes"] = ov
            sim = run_what_if_simulation(base_pilotes, daily, h13s, frozen_map, ov)
            impact_preview = {
                "delta_ebe_mad": sim["delta"]["ebe_mad"],
                "delta_rn_mad": sim["delta"]["rn_mad"],
                "delta_cash_13s_mad": sim["delta"]["low_cash_13s_mad"],
            }
    elif action_type == "activate_scenario":
        slug = str(payload.get("slug", "")).strip().lower()
        if not slug:
            return None
        clean_payload = {"slug": slug}
    elif action_type == "add_task":
        cadence = str(payload.get("cadence", "mensuel")).strip().lower()
        if cadence not in ("journalier", "mensuel", "trimestriel", "annuel"):
            cadence = "mensuel"
        tache = str(payload.get("tache", "")).strip()[:160]
        if len(tache) < 3:
            return None
        clean_payload = {
            "cadence": cadence,
            "echeance": str(payload.get("echeance", "J+5")).strip()[:30] or "J+5",
            "pole": str(payload.get("pole", "DAF")).strip()[:30] or "DAF",
            "tache": tache,
            "responsable": str(payload.get("responsable", "Tariq El Hassani")).strip()[:60] or "Tariq El Hassani",
        }
    elif action_type == "add_schedule_flow":
        tiers = str(payload.get("tiers", "[Tiers]")).strip()[:80] or "[Tiers]"
        nature = str(payload.get("nature", "Flux trésorerie")).strip()[:80] or "Flux trésorerie"
        try:
            montant = float(payload.get("montant", 0))
        except (TypeError, ValueError):
            return None
        if montant <= 0:
            return None
        banque = str(payload.get("banque", "AWB")).strip().upper()
        if banque not in ("AWB", "BCP"):
            banque = "AWB"
        clean_payload = {
            "due_date": str(payload.get("due_date", "Ven 25/12")).strip()[:30] or "Ven 25/12",
            "tiers": tiers,
            "ice": "—",
            "anciennete": "J+0",
            "nature": nature,
            "banque": banque,
            "montant": round(montant, 2),
            "is_in": bool(payload.get("is_in", False)),
            "is_loi69": bool(payload.get("is_loi69", False)),
        }

    return {
        "action_type": action_type,
        "title": (title or action_type).strip()[:90],
        "rationale": (rationale or "").strip()[:240],
        "payload": clean_payload,
        "impact_preview": impact_preview,
    }


# ---------------------------------------------------------------------------
# 3. Client REST Gemini (stdlib urllib, clé en header x-goog-api-key)
# ---------------------------------------------------------------------------
_GEMINI_TOOLS = [
    {
        "functionDeclarations": [
            {
                "name": "simulate_what_if",
                "description": (
                    "Exécute une simulation financière exacte sur le moteur Python CGNC v2 (2026P + Trésorerie 13S). "
                    "À appeler OBLIGATOIREMENT avant de citer l'impact chiffré d'une variation de pilote."
                ),
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "pilotes_overrides": {
                            "type": "OBJECT",
                            "description": (
                                "Dictionnaire des pilotes à tester (ex: a61211, a61212, a61213, a61219 en %, "
                                "growth en %, coefMat, coefExt, salaryGrowth en %, dso, dio, dpo en jours, "
                                "debtRate en %, reintAnnuel, deducAnnuel en MAD, tvaRegime='Encaissement'|'Débit')."
                            ),
                        },
                        "stress_id": {
                            "type": "STRING",
                            "description": "Scénario de stress 13S : ref, delay4, cadrop, default ou comb.",
                        },
                    },
                    "required": ["pilotes_overrides"],
                },
            },
            {
                "name": "propose_action",
                "description": (
                    "Propose une carte d'action interactive (Appliquer / Annuler) au DAF. Ne modifie rien automatiquement. "
                    "Types supportés : update_pilotes, clone_scenario, activate_scenario, add_task, add_schedule_flow."
                ),
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "action_type": {
                            "type": "STRING",
                            "enum": [
                                "update_pilotes",
                                "clone_scenario",
                                "activate_scenario",
                                "add_task",
                                "add_schedule_flow",
                            ],
                        },
                        "title": {"type": "STRING", "description": "Titre court de l'action (français)."},
                        "rationale": {"type": "STRING", "description": "Justification financière concise."},
                        "payload": {
                            "type": "OBJECT",
                            "description": (
                                "Données de l'action : "
                                "update_pilotes -> {pilotes: {...}}; "
                                "clone_scenario -> {name: '...', pilotes?: {...}}; "
                                "activate_scenario -> {slug: 'prudent'|'central'|'ambitieux'|...}; "
                                "add_task -> {cadence, echeance, pole, tache, responsable}; "
                                "add_schedule_flow -> {due_date, tiers, nature, banque, montant, is_in, is_loi69}."
                            ),
                        },
                    },
                    "required": ["action_type", "title", "rationale", "payload"],
                },
            },
        ]
    }
]


GEMINI_FAILOVER_CHAIN = ("gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite")
RETRYABLE_GEMINI_STATUS_CODES = frozenset({429, 503})


class GeminiAPIError(RuntimeError):
    """Erreur structurée retournée par l'API REST Gemini."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.retryable = status_code in RETRYABLE_GEMINI_STATUS_CODES


def _build_failover_candidates(preferred_model: str) -> list[str]:
    candidates = [preferred_model]
    for m in GEMINI_FAILOVER_CHAIN:
        if m not in candidates:
            candidates.append(m)
    return candidates


def _call_gemini_rest(api_key: str, model: str, body: dict[str, Any], timeout: int = 30) -> dict[str, Any]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw_err = exc.read().decode("utf-8", errors="ignore")
        try:
            msg = json.loads(raw_err).get("error", {}).get("message", raw_err[:200])
        except Exception:
            msg = raw_err[:200] or f"HTTP {exc.code}"
        raise GeminiAPIError(f"Erreur API Gemini ({exc.code}) : {msg}", status_code=exc.code) from exc
    except urllib.error.URLError as exc:
        raise GeminiAPIError(f"Connexion Gemini impossible : {exc.reason}", status_code=None) from exc


def _call_gemini_with_failover(
    api_key: str,
    preferred_model: str,
    body_builder: Callable[[str], dict[str, Any]],
    *,
    timeout: int = 45,
    retry_delay: float = 0.8,
) -> tuple[dict[str, Any], str, str]:
    """Appelle Gemini avec 1 retry sur le modèle choisi puis repli auto sur 503/429."""
    candidates = _build_failover_candidates(preferred_model)
    last_exc: GeminiAPIError | None = None
    for idx, candidate in enumerate(candidates):
        attempts = 2 if idx == 0 else 1
        for attempt in range(attempts):
            try:
                body = body_builder(candidate)
                resp = _call_gemini_rest(api_key, candidate, body, timeout=timeout)
                failover_from = preferred_model if candidate != preferred_model else ""
                return resp, candidate, failover_from
            except GeminiAPIError as exc:
                if not exc.retryable:
                    raise
                last_exc = exc
                if attempt + 1 < attempts and retry_delay > 0:
                    time.sleep(retry_delay)
    assert last_exc is not None
    raise last_exc


def _build_generation_config(model: str, *, is_test: bool = False) -> dict[str, Any]:
    """Construit generationConfig compatible Gemini 3.x (sans temperature dépréciée, thinkingLevel adapté)."""
    if model == "gemini-3.5-flash-lite":
        level = "minimal" if is_test else "low"
    else:
        # gemini-3.8-flash & gemini-3.6-flash ne supportent pas minimal sur 3.8
        level = "low" if is_test else "medium"
    return {
        "maxOutputTokens": 256 if is_test else 4096,
        "thinkingConfig": {"thinkingLevel": level},
    }


def _extract_visible_text(parts: list[dict[str, Any]]) -> str:
    """Extrait uniquement les segments textuels visibles (ignore les blocs de réflexion internes)."""
    return "\n".join(
        p.get("text", "")
        for p in parts
        if p.get("text") and not p.get("thought")
    ).strip()


def test_gemini_connection(api_key: str, model: str = "gemini-3.8-flash") -> dict[str, Any]:
    t0 = time.monotonic()
    res, actual_model, failover_from = _call_gemini_with_failover(
        api_key,
        model,
        lambda m: {
            "contents": [{"role": "user", "parts": [{"text": "Réponds uniquement par : OK"}]}],
            "generationConfig": _build_generation_config(m, is_test=True),
        },
        timeout=20,
    )
    latency_ms = int((time.monotonic() - t0) * 1000)
    text = ""
    cands = res.get("candidates") or []
    if cands:
        parts = (cands[0].get("content") or {}).get("parts") or []
        text = _extract_visible_text(parts)
    if failover_from:
        msg = f"Connexion Gemini validée via repli auto ({actual_model} · {model} saturé · {latency_ms} ms) — réponse : {text or 'OK'}"
    else:
        msg = f"Connexion Gemini validée ({actual_model} · {latency_ms} ms) — réponse : {text or 'OK'}"
    return {
        "ok": True,
        "model": actual_model,
        "requested_model": model,
        "failover_used": bool(failover_from),
        "latency_ms": latency_ms,
        "message": msg,
    }


def _build_system_prompt(ctx: dict[str, Any], context_note: str = "", *, private_local: bool = False) -> str:
    extra = f"\nFocus écran actuel : {context_note.strip()}" if context_note.strip() else ""
    if private_local:
        privacy_rule = (
            "4. **Mode Privé Local (100 % sur le réseau Tailscale du DAF)** : tu as accès aux agrégats et aux détails "
            "locaux (`private_local_details` : soldes Attijariwafa Bank / BCP / Caisse, factures Loi 69-21 et flux S1). "
            "Cite ces noms de tiers, ICE et banques uniquement lorsque pertinent dans tes analyses et mémos internes.\n"
        )
        ctx_header = "### Données financières en direct (Mode Privé Local — SQLite)"
    else:
        privacy_rule = (
            "4. **Confidentialité zéro fuite** : tu ne reçois volontairement aucun nom de client, fournisseur, ICE ou numéro de compte bancaire. "
            "Pour les e-mails de relance, mémos ou flux types, utilise des balises explicites comme `[Nom Client]`, `[Montant]`, `[Échéance]`, "
            "sauf si le DAF tape lui-même un nom dans sa demande.\n"
        )
        ctx_header = "### Agrégats financiers anonymisés en direct (SQLite)"
    return (
        "Tu es le **Copilot IA DAF Senior** de **Menara Préfa Global** (Marrakech, industrie du béton préfabriqué, ~700 MDH/an, filiale de Menara Holding).\n"
        "Tu maîtrises parfaitement le **CGNC Maroc**, la **Loi de Finances 50-25** (IS seuil 100 MDH, CM 0,25%, CSS), la **Loi 69-21** (délais de paiement 60j/120j), **SIMPL-TVA**, **CNSS Damancom**, **BFR / 13 semaines** et la gouvernance DAF.\n\n"
        "### Règles impératives\n"
        "1. **Langue & ton** : réponds toujours en **français exécutif**, clair, concis, structuré en Markdown (titres courts, puces, tableaux comparatifs pour les chiffres, valeurs en **MDH**, **%** ou **jours**).\n"
        "2. **Exactitude mathématique** : dès que l'utilisateur pose une question « What-if » ou de sensibilité (ex. ciment +2%, DSO +10j, croissance, taux dette, réintégrations IS), **appelle OBLIGATOIREMENT `simulate_what_if`** et cite les résultats exacts retournés par le moteur Python. Ne fais jamais d'approximation mentale si un outil s'applique.\n"
        "3. **Actions directes** : si l'utilisateur te demande de modifier un pilote, créer/cloner ou activer un scénario, ajouter une tâche DAF ou ajouter un flux S1, **appelle `propose_action`**. Ne prétends jamais que l'action est déjà appliquée : précise qu'il suffit de cliquer sur **Appliquer** dans la carte ci-dessous.\n"
        f"{privacy_rule}"
        "5. **Livrables Conseil** : lorsque demandé, rédige des notes prêtes à copier/exporter (synthèse clôture, flash Conseil Menara Holding, e-mail de relance).\n"
        f"{extra}\n\n"
        f"{ctx_header}\n"
        f"```json\n{json.dumps(ctx, ensure_ascii=False)}\n```"
    )


# ---------------------------------------------------------------------------
# 4. Mode secours hors-ligne déterministe (rétrocompatible tests existants)
# ---------------------------------------------------------------------------
def answer_copilot(
    question: str,
    model: dict[str, Any],
    daily: dict[str, Any],
    h13s: dict[str, Any],
    week_schedule: list[dict[str, Any]],
    budget_2026: dict[str, Any],
    scenario_name: str,
    recent_audits: list[dict[str, Any]],
) -> str:
    q = (question or "").strip().lower()
    t26 = model["2026"]["totals"]
    r26 = model["2026"]["ratios"]
    open_69 = [w for w in week_schedule if w.get("is_loi69") and not w.get("is_paid")]
    exp_69 = sum(float(w["montant"]) for w in open_69)

    if "ciment" in q or "61211" in q or "matière" in q or "matiere" in q:
        imp = t26["ca"] * 0.02
        return (
            f"Sur Menara Préfa Global 2026P ({_mdh(t26['ca'])} CA), une hausse de +2 pts sur 61211 Ciment & granulats "
            f"réduit l'EBE d'environ {_mdh(imp)} et le Résultat Net d'environ {_mdh(imp * (1 - t26['tauxIS']))}. "
            f"Vous pouvez tester cette sensibilité en direct dans « Pilotes → Pilotes CGNC »."
        )
    if "dso" in q or "bfr" in q or "client" in q:
        cash_10j = (t26["ca"] * 1.2 / 365.0) * 10.0
        return (
            f"Cycle Cash 2026P actuel : {round(r26['ccc'])} j (DSO {round(r26['dso'])} j + DIO {round(r26['dio'])} j − DPO {round(r26['dpo'])} j). "
            f"+10 jours de DSO immobilisent {_mdh(cash_10j)} de trésorerie nette supplémentaire dans le BFG."
        )
    if "stress" in q or "13s" in q or "point bas" in q or "trésorerie" in q or "tresorerie" in q:
        ref = compute_13s(model, daily, h13s, "ref")
        comb = compute_13s(model, daily, h13s, "comb")
        return (
            f"Trésorerie 13S : en Référence, point bas {_mdh(ref['lowCash'])} ({ref['lowWeek']}) et clôture S13 {_mdh(ref['closeEnd'])}. "
            f"Sous Stress combiné (pire cas), point bas {_mdh(comb['lowCash'])} ({comb['lowWeek']}) → besoin de mobilisation LCN de +{_mdh(comb['maxBesoin'])}."
        )
    if "is" in q or "100" in q or "impôt" in q or "impot" in q or "fiscal" in q:
        return (
            f"Module IS LF 50-25 (2026P) : RNF = {_mdh(t26['rnf'])} → taux applicable {int(t26['tauxIS']*100)}% "
            f"(seuil 100 MDH). IS Dû = {_mdh(t26['isDu'])}, CSS = {_mdh(t26['css'])}, charge totale 670000 = {_mdh(t26['is'])}. "
            f"Acomptes 2026 (base 2025) : 4 × {_mdh(model['2025']['totals']['isDu'] * 0.25)}."
        )
    if "69-21" in q or "délai" in q or "delai" in q or "fournisseur" in q:
        return (
            f"Registre Loi 69-21 : {len(open_69)} facture(s) fournisseur à risque ouverte(s) sur S1 pour une exposition TTC de {_mdh(exp_69)}. "
            f"Amende potentielle estimée (BAM + 0,85%/mois) : ~{_mdh(exp_69 * 0.0385)}. Pointez-les dans « Vue Jour » ou « Postes à Suivre »."
        )
    if "budget" in q or "écart" in q or "ecart" in q:
        d_ca = t26["ca"] - float(budget_2026.get("ca", 0))
        d_ebe = t26["ebe"] - float(budget_2026.get("ebe", 0))
        return (
            f"Budget vs Modèle 2026P ({scenario_name}) : écart CA = {_mdh(d_ca)} ({(d_ca/max(1,budget_2026['ca']))*100:+.1f}%), "
            f"écart EBE = {_mdh(d_ebe)} ({(d_ebe/max(1,budget_2026['ebe']))*100:+.1f}%), Résultat Net modèle = {_mdh(t26['rn'])} vs budget {_mdh(budget_2026['rn'])}."
        )
    if "audit" in q or "historique" in q or "journal" in q:
        last = recent_audits[0] if recent_audits else None
        extra = f"Dernière action : {last['action']} par {last['user_name']} ({last['user_role']}) à {last['timestamp']}." if last else "Aucune action enregistrée."
        return f"Piste d'audit active ({len(recent_audits)} derniers événements chargés). {extra}"

    return (
        f"Synthèse Menara Préfa Global 2026P ({scenario_name}) : CA HT {_mdh(t26['ca'])}, "
        f"Marge EBE {r26['margeEBE']:.1f}% ({_mdh(t26['ebe'])}), RN {_mdh(t26['rn'])}, ROE {r26['roe']:.1f}%, "
        f"Cycle Cash {round(r26['ccc'])} j, {len(open_69)} alerte(s) Loi 69-21. "
        f"Posez une question sur : ciment, DSO, stress 13S, seuil IS 100 MDH, budget ou audit."
    )


# ---------------------------------------------------------------------------
# 5. Orchestrateur principal (Gemini + boucle Tool Calling + fallback offline)
# ---------------------------------------------------------------------------
def run_copilot_turn(
    *,
    question: str,
    ws_payload: dict[str, Any],
    frozen_map: dict[int, dict[str, Any]] | None,
    history: list[dict[str, Any]],
    api_key: str,
    model: str = "gemini-3.8-flash",
    daily_limit: int = 50,
    requests_today: int = 0,
    context_tag: str = "general",
    context_note: str = "",
) -> dict[str, Any]:
    """Exécute un tour Copilot avec Gemini 3.x + Tool Calling Python exact, ou bascule en secours hors-ligne."""
    active_sc = ws_payload["active_scenario"]
    base_pilotes = active_sc["pilotes"]
    daily = ws_payload["daily"]
    h13s = active_sc["h13s"]

    def offline_response(reason: str) -> dict[str, Any]:
        txt = answer_copilot(
            question,
            ws_payload["model"],
            daily,
            h13s,
            ws_payload["week_schedule"],
            active_sc["budget_2026"],
            active_sc["name"],
            ws_payload["audit_logs"],
        )
        prefix = f"> **Mode hors-ligne** : {reason}\n\n" if reason else ""
        return {
            "reply": prefix + txt,
            "mode": "offline",
            "model": "moteur-cgnc-local",
            "requested_model": model,
            "failover_used": False,
            "proposed_actions": [],
            "simulations": [],
            "usage": {"input_tokens": 0, "output_tokens": 0},
            "tools_used": [],
            "fallback_reason": reason,
        }

    if not api_key:
        return offline_response("aucune clé API Gemini configurée (cliquez sur **⚙ Réglages Gemini** pour connecter votre clé Google AI Studio).")

    if daily_limit > 0 and requests_today >= daily_limit:
        return offline_response(f"plafond journalier atteint ({requests_today}/{daily_limit} requêtes aujourd'hui). Revenez demain ou ajustez le plafond dans **⚙ Réglages Gemini**.")

    anon_ctx = build_anonymized_context(ws_payload, active_context=context_tag)
    sys_prompt = _build_system_prompt(anon_ctx, context_note=context_note)

    contents: list[dict[str, Any]] = []
    for msg in history[-10:]:
        role = "model" if msg.get("role") == "assistant" else "user"
        txt = str(msg.get("content", "")).strip()
        if txt:
            contents.append({"role": role, "parts": [{"text": txt[:4000]}]})
    contents.append({"role": "user", "parts": [{"text": question.strip()[:4000]}]})

    proposed_actions: list[dict[str, Any]] = []
    simulations: list[dict[str, Any]] = []
    tools_used: list[str] = []
    in_tok = 0
    out_tok = 0
    final_text = ""
    active_model = model

    def _make_fr(fc_obj: dict[str, Any], name: str, result_obj: dict[str, Any]) -> dict[str, Any]:
        fr: dict[str, Any] = {"name": name, "response": {"result": result_obj}}
        if fc_obj.get("id"):
            fr["id"] = fc_obj["id"]
        return {"functionResponse": fr}

    try:
        for _ in range(4):
            resp, active_model, _ = _call_gemini_with_failover(
                api_key,
                active_model,
                lambda m: {
                    "systemInstruction": {"parts": [{"text": sys_prompt}]},
                    "contents": contents,
                    "tools": _GEMINI_TOOLS,
                    "generationConfig": _build_generation_config(m, is_test=False),
                },
                timeout=45,
            )
            usage = resp.get("usageMetadata") or {}
            in_tok += int(usage.get("promptTokenCount") or 0)
            out_tok += int(usage.get("candidatesTokenCount") or 0)

            candidates = resp.get("candidates") or []
            if not candidates:
                break
            content = candidates[0].get("content") or {}
            parts = content.get("parts") or []
            fn_calls = [p["functionCall"] for p in parts if "functionCall" in p]
            if not fn_calls:
                final_text = _extract_visible_text(parts)
                break

            contents.append({"role": "model", "parts": parts})
            fn_responses: list[dict[str, Any]] = []
            for fc in fn_calls:
                fname = fc.get("name", "")
                args = fc.get("args") or {}
                tools_used.append(fname)
                if fname == "simulate_what_if":
                    sim = run_what_if_simulation(
                        base_pilotes,
                        daily,
                        h13s,
                        frozen_map,
                        args.get("pilotes_overrides") or {},
                        str(args.get("stress_id") or "ref"),
                    )
                    simulations.append(sim)
                    fn_responses.append(_make_fr(fc, fname, sim))
                elif fname == "propose_action":
                    act = build_proposed_action(
                        str(args.get("action_type") or ""),
                        str(args.get("title") or ""),
                        str(args.get("rationale") or ""),
                        args.get("payload") or {},
                        base_pilotes,
                        daily,
                        h13s,
                        frozen_map,
                    )
                    if act:
                        proposed_actions.append(act)
                        fn_responses.append(_make_fr(fc, fname, {"queued": True, "action": act}))
                    else:
                        fn_responses.append(_make_fr(fc, fname, {"queued": False, "error": "Paramètres d'action invalides"}))
                else:
                    fn_responses.append(_make_fr(fc, fname, {"error": f"Outil inconnu : {fname}"}))
            contents.append({"role": "user", "parts": fn_responses})

        if not final_text:
            if proposed_actions:
                final_text = "J'ai préparé l'action demandée ci-dessous. Vérifiez l'aperçu d'impact puis cliquez sur **Appliquer** pour l'enregistrer."
            else:
                final_text = "Analyse terminée sans contenu textuel supplémentaire."

        return {
            "reply": final_text,
            "mode": "gemini",
            "provider": "gemini",
            "model": active_model,
            "requested_model": model,
            "failover_used": active_model != model,
            "privacy_mode": "anonymized",
            "tools_unsupported": False,
            "proposed_actions": proposed_actions,
            "simulations": simulations,
            "usage": {"input_tokens": in_tok, "output_tokens": out_tok},
            "tools_used": sorted(set(tools_used)),
            "fallback_reason": "",
        }
    except Exception as exc:
        return offline_response(f"appel Gemini indisponible ({str(exc)[:180]}). Réponse calculée localement.")


# ---------------------------------------------------------------------------
# 6. Moteur LLM Local (Ollama / LM Studio / OpenAI-compatible via Tailscale)
# ---------------------------------------------------------------------------
_TAILSCALE_NET = ipaddress.ip_network("100.64.0.0/10")
_LINK_LOCAL_V4 = ipaddress.ip_network("169.254.0.0/16")
_LINK_LOCAL_V6 = ipaddress.ip_network("fe80::/10")
_THINK_TAG_RE = re.compile(r"<think>.*?</think>\s*", re.DOTALL | re.IGNORECASE)

_OPENAI_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "simulate_what_if",
            "description": (
                "Exécute une simulation financière exacte sur le moteur Python CGNC v2 (2026P + Trésorerie 13S). "
                "À appeler OBLIGATOIREMENT avant de citer l'impact chiffré d'une variation de pilote."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "pilotes_overrides": {
                        "type": "object",
                        "description": (
                            "Dictionnaire des pilotes à tester (ex: a61211, a61212, a61213, a61219 en %, "
                            "growth en %, coefMat, coefExt, salaryGrowth en %, dso, dio, dpo en jours, "
                            "debtRate en %, reintAnnuel, deducAnnuel en MAD, tvaRegime='Encaissement'|'Débit')."
                        ),
                    },
                    "stress_id": {
                        "type": "string",
                        "description": "Scénario de stress 13S : ref, delay4, cadrop, default ou comb.",
                    },
                },
                "required": ["pilotes_overrides"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "propose_action",
            "description": (
                "Propose une carte d'action interactive (Appliquer / Annuler) au DAF. Ne modifie rien automatiquement. "
                "Types supportés : update_pilotes, clone_scenario, activate_scenario, add_task, add_schedule_flow."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action_type": {
                        "type": "string",
                        "enum": [
                            "update_pilotes",
                            "clone_scenario",
                            "activate_scenario",
                            "add_task",
                            "add_schedule_flow",
                        ],
                    },
                    "title": {"type": "string", "description": "Titre court de l'action (français)."},
                    "rationale": {"type": "string", "description": "Justification financière concise."},
                    "payload": {
                        "type": "object",
                        "description": (
                            "Données de l'action : "
                            "update_pilotes -> {pilotes: {...}}; "
                            "clone_scenario -> {name: '...', pilotes?: {...}}; "
                            "activate_scenario -> {slug: 'prudent'|'central'|'ambitieux'|...}; "
                            "add_task -> {cadence, echeance, pole, tache, responsable}; "
                            "add_schedule_flow -> {due_date, tiers, nature, banque, montant, is_in, is_loi69}."
                        ),
                    },
                },
                "required": ["action_type", "title", "rationale", "payload"],
            },
        },
    },
]


class LocalLLMError(RuntimeError):
    """Erreur structurée lors d'un appel à un serveur IA local (Ollama / OpenAI-compatible)."""

    def __init__(self, message: str, status_code: int | None = None, raw_message: str = "") -> None:
        super().__init__(message)
        self.status_code = status_code
        self.raw_message = raw_message or message


def validate_local_base_url(raw_url: str) -> str:
    """Valide une URL de serveur local en bloquant toute cible publique ou link-local (anti-SSRF)."""
    clean = (raw_url or "").strip().rstrip("/")
    if not clean:
        raise ValueError("L'URL du serveur local est requise (ex. http://100.x.y.z:11434).")
    parsed = urlparse(clean)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Seuls les schémas http:// et https:// sont autorisés.")
    if parsed.username or parsed.password:
        raise ValueError("L'URL locale ne doit pas contenir d'identifiants intégrés (utilisez le champ Jeton Bearer).")
    if parsed.query or parsed.fragment:
        raise ValueError("L'URL locale ne doit pas contenir de paramètres ni d'ancre.")
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise ValueError("Nom d'hôte ou adresse IP manquant dans l'URL locale.")

    allowed = False
    if host in ("localhost", "host.docker.internal") or host.endswith(".ts.net") or host.endswith(".local"):
        allowed = True
    else:
        try:
            ip = ipaddress.ip_address(host)
            if ip.version == 4 and ip in _LINK_LOCAL_V4:
                allowed = False
            elif ip.version == 6 and ip in _LINK_LOCAL_V6:
                allowed = False
            elif ip.is_loopback or ip.is_private or (ip.version == 4 and ip in _TAILSCALE_NET):
                allowed = True
        except ValueError:
            allowed = False

    if not allowed:
        raise ValueError(
            "Adresse refusée (sécurité anti-SSRF) : utilisez uniquement une IP/nom Tailscale "
            "(100.x.y.z, *.ts.net), un réseau privé LAN (192.168.x.x, 10.x.x.x, 172.16–31.x.x) ou localhost."
        )
    return clean


def _strip_think_tags(text: str) -> str:
    """Supprime les blocs <think>...</think> éventuellement émis par les modèles locaux raisonnants."""
    if not text:
        return ""
    cleaned = _THINK_TAG_RE.sub("", text)
    if "<think>" in cleaned.lower():
        cleaned = re.split(r"<think>", cleaned, flags=re.IGNORECASE)[0]
    return cleaned.strip()


def _local_root_url(validated_url: str) -> str:
    return validated_url[:-3].rstrip("/") if validated_url.endswith("/v1") else validated_url


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Bloque toute redirection HTTP 3xx pour empêcher un contournement anti-SSRF."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(
            req.full_url, code, f"Redirection HTTP bloquée (sécurité anti-SSRF) vers {newurl}", headers, fp
        )


_LOCAL_OPENER = urllib.request.build_opener(_NoRedirectHandler)


def _local_urlopen(req: urllib.request.Request, timeout: int = 8):
    return _LOCAL_OPENER.open(req, timeout=timeout)


def _http_get_json(url: str, local_api_key: str = "", timeout: int = 8) -> dict[str, Any]:
    headers = {"Accept": "application/json"}
    if local_api_key:
        headers["Authorization"] = f"Bearer {local_api_key}"
    req = urllib.request.Request(url, method="GET", headers=headers)
    with _local_urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _is_ollama_cloud_model(model_id: str) -> bool:
    low = (model_id or "").strip().lower()
    return low.endswith(":cloud") or low.endswith("-cloud") or ":cloud-" in low


def detect_local_models(base_url: str, local_api_key: str = "", timeout: int = 8) -> dict[str, Any]:
    """Détecte les modèles disponibles via Ollama (/api/tags) puis OpenAI-compatible (/v1/models)."""
    clean_url = validate_local_base_url(base_url)
    root_url = _local_root_url(clean_url)
    errors: list[str] = []

    # 1) Ollama natif (/api/tags) -> inclut la taille en Go et la famille
    try:
        data = _http_get_json(f"{root_url}/api/tags", local_api_key=local_api_key, timeout=timeout)
        raw_models = data.get("models")
        if isinstance(raw_models, list):
            models = []
            for item in raw_models:
                if not isinstance(item, dict):
                    continue
                mid = str(item.get("name") or item.get("model") or "").strip()
                if not mid:
                    continue
                size_bytes = item.get("size") or 0
                details = item.get("details") if isinstance(item.get("details"), dict) else {}
                is_cloud = _is_ollama_cloud_model(mid)
                models.append(
                    {
                        "id": mid,
                        "size_gb": round(float(size_bytes) / (1024 ** 3), 1) if (size_bytes and not is_cloud) else None,
                        "parameter_size": str(details.get("parameter_size") or ""),
                        "family": str(details.get("family") or ""),
                        "is_cloud": is_cloud,
                    }
                )
            models.sort(key=lambda m: (1 if m["is_cloud"] else 0, m["id"].lower()))
            local_cnt = sum(1 for m in models if not m["is_cloud"])
            cloud_cnt = len(models) - local_cnt
            if cloud_cnt > 0:
                msg = f"{local_cnt} modèle(s) 100 % local(aux) et {cloud_cnt} modèle(s) Ollama Cloud détecté(s) sur {root_url}."
            else:
                msg = f"{local_cnt} modèle(s) 100 % local(aux) Ollama détecté(s) sur {root_url}."
            return {
                "ok": True,
                "runtime": "ollama",
                "base_url": root_url,
                "local_count": local_cnt,
                "cloud_count": cloud_cnt,
                "models": models,
                "message": msg,
            }
    except Exception as exc:
        errors.append(f"Ollama /api/tags: {str(exc)[:100]}")

    # 2) Fallback universel OpenAI-compatible (/v1/models — LM Studio, MLX-LM, llama.cpp, vLLM)
    try:
        data = _http_get_json(f"{root_url}/v1/models", local_api_key=local_api_key, timeout=timeout)
        raw_models = data.get("data")
        if isinstance(raw_models, list):
            models = []
            for item in raw_models:
                if not isinstance(item, dict):
                    continue
                mid = str(item.get("id") or "").strip()
                if not mid:
                    continue
                is_cloud = _is_ollama_cloud_model(mid)
                models.append(
                    {
                        "id": mid,
                        "size_gb": None,
                        "parameter_size": "",
                        "family": str(item.get("owned_by") or ""),
                        "is_cloud": is_cloud,
                    }
                )
            models.sort(key=lambda m: (1 if m["is_cloud"] else 0, m["id"].lower()))
            local_cnt = sum(1 for m in models if not m["is_cloud"])
            return {
                "ok": True,
                "runtime": "openai-compatible",
                "base_url": root_url,
                "local_count": local_cnt,
                "cloud_count": len(models) - local_cnt,
                "models": models,
                "message": f"{len(models)} modèle(s) OpenAI-compatible détecté(s) sur {root_url}.",
            }
    except Exception as exc:
        errors.append(f"OpenAI /v1/models: {str(exc)[:100]}")

    raise RuntimeError(
        f"Serveur local injoignable sur {root_url}. Vérifiez que Tailscale est actif et que votre moteur tourne "
        f"avec accès réseau (Ollama : OLLAMA_HOST=0.0.0.0:11434 ollama serve · LM Studio : Serve on Local Network). "
        f"Détails : {' | '.join(errors)}"
    )


_OLLAMA_MODEL_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{1,120}$")
_OLLAMA_PULL_LOCK = threading.Lock()
_OLLAMA_PULL_STATE: dict[str, Any] = {
    "status": "idle",
    "model": "",
    "base_url": "",
    "detail": "",
    "percent": 0,
    "completed_gb": 0.0,
    "total_gb": 0.0,
    "error": "",
}


def get_ollama_pull_status() -> dict[str, Any]:
    with _OLLAMA_PULL_LOCK:
        return dict(_OLLAMA_PULL_STATE)


def _open_ollama_pull_stream(root_url: str, model_name: str, local_api_key: str = ""):
    url = f"{root_url}/api/pull"
    headers = {"Content-Type": "application/json", "Accept": "application/x-ndjson, application/json"}
    if local_api_key:
        headers["Authorization"] = f"Bearer {local_api_key}"
    data = json.dumps({"name": model_name, "stream": True}).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST", headers=headers)
    return _local_urlopen(req, timeout=1800)


def _run_ollama_pull_worker(root_url: str, model_name: str, local_api_key: str = "") -> None:
    try:
        with _open_ollama_pull_stream(root_url, model_name, local_api_key=local_api_key) as resp:
            for raw_line in resp:
                line = raw_line.decode("utf-8", errors="ignore").strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                except Exception:
                    continue
                if ev.get("error"):
                    raise RuntimeError(str(ev["error"]))
                status_txt = str(ev.get("status") or "Téléchargement…")
                total = int(ev.get("total") or 0)
                completed = int(ev.get("completed") or 0)
                pct = int(round((completed / total) * 100)) if total > 0 else 0
                with _OLLAMA_PULL_LOCK:
                    _OLLAMA_PULL_STATE["detail"] = status_txt
                    if total > 0:
                        _OLLAMA_PULL_STATE["total_gb"] = round(total / (1024 ** 3), 2)
                        _OLLAMA_PULL_STATE["completed_gb"] = round(completed / (1024 ** 3), 2)
                        _OLLAMA_PULL_STATE["percent"] = max(0, min(100, pct))
                    if status_txt.lower() == "success":
                        _OLLAMA_PULL_STATE["status"] = "success"
                        _OLLAMA_PULL_STATE["percent"] = 100
                        _OLLAMA_PULL_STATE["detail"] = f"Modèle {model_name} installé avec succès !"
        with _OLLAMA_PULL_LOCK:
            if _OLLAMA_PULL_STATE["status"] == "running":
                _OLLAMA_PULL_STATE["status"] = "success"
                _OLLAMA_PULL_STATE["percent"] = 100
                _OLLAMA_PULL_STATE["detail"] = f"Modèle {model_name} installé avec succès !"
    except Exception as exc:
        with _OLLAMA_PULL_LOCK:
            _OLLAMA_PULL_STATE["status"] = "error"
            _OLLAMA_PULL_STATE["error"] = str(exc)[:240]
            _OLLAMA_PULL_STATE["detail"] = f"Échec installation : {str(exc)[:180]}"


def start_ollama_pull(base_url: str, model_name: str, local_api_key: str = "") -> dict[str, Any]:
    """Lance l'installation asynchrone d'un modèle sur Ollama (/api/pull) avec suivi de progression."""
    clean_url = validate_local_base_url(base_url)
    root_url = _local_root_url(clean_url)
    clean_model = (model_name or "").strip()
    if not clean_model or not _OLLAMA_MODEL_NAME_RE.match(clean_model):
        raise ValueError("Nom de modèle Ollama invalide (ex. qwen3.5:9b, ministral-3:14b, gemma4:12b).")
    with _OLLAMA_PULL_LOCK:
        if _OLLAMA_PULL_STATE.get("status") == "running":
            return dict(_OLLAMA_PULL_STATE)
        _OLLAMA_PULL_STATE.update(
            {
                "status": "running",
                "model": clean_model,
                "base_url": root_url,
                "detail": f"Démarrage du téléchargement de {clean_model} sur {root_url}…",
                "percent": 0,
                "completed_gb": 0.0,
                "total_gb": 0.0,
                "error": "",
            }
        )
        snapshot = dict(_OLLAMA_PULL_STATE)

    t = threading.Thread(
        target=_run_ollama_pull_worker,
        args=(root_url, clean_model, local_api_key),
        daemon=True,
    )
    t.start()
    return snapshot


def _call_local_openai_chat(
    base_url: str,
    payload: dict[str, Any],
    local_api_key: str = "",
    timeout: int = 95,
) -> dict[str, Any]:
    clean_url = validate_local_base_url(base_url)
    root_url = _local_root_url(clean_url)
    url = f"{root_url}/v1/chat/completions"
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if local_api_key:
        headers["Authorization"] = f"Bearer {local_api_key}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST", headers=headers)
    try:
        with _local_urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw_err = exc.read().decode("utf-8", errors="ignore")
        try:
            err_obj = json.loads(raw_err).get("error")
            msg = err_obj.get("message", raw_err[:200]) if isinstance(err_obj, dict) else str(err_obj or raw_err[:200])
        except Exception:
            msg = raw_err[:200] or f"HTTP {exc.code}"
        raise LocalLLMError(f"Erreur serveur local ({exc.code}) : {msg}", status_code=exc.code, raw_message=msg) from exc
    except urllib.error.URLError as exc:
        raise LocalLLMError(f"Serveur local injoignable : {exc.reason}", status_code=None, raw_message=str(exc.reason)) from exc


def _is_tools_unsupported_error(exc: LocalLLMError) -> bool:
    if exc.status_code not in (400, 422, 500):
        return False
    low = (exc.raw_message or str(exc)).lower()
    return any(tok in low for tok in ("tool", "function", "does not support", "not supported"))


def test_local_connection(base_url: str, model: str, local_api_key: str = "") -> dict[str, Any]:
    clean_url = validate_local_base_url(base_url)
    model_clean = (model or "").strip()
    if not model_clean:
        raise ValueError("Sélectionnez ou saisissez un nom de modèle local à tester.")
    t0 = time.monotonic()
    res = _call_local_openai_chat(
        clean_url,
        {
            "model": model_clean,
            "messages": [{"role": "user", "content": "Réponds uniquement par : OK"}],
            "max_tokens": 64,
            "temperature": 0.0,
        },
        local_api_key=local_api_key,
        timeout=45,
    )
    latency_ms = int((time.monotonic() - t0) * 1000)
    choices = res.get("choices") or []
    raw_txt = ""
    if choices and isinstance(choices[0], dict):
        raw_txt = str((choices[0].get("message") or {}).get("content") or "")
    text = _strip_think_tags(raw_txt)
    return {
        "ok": True,
        "provider": "local",
        "model": model_clean,
        "requested_model": model_clean,
        "failover_used": False,
        "latency_ms": latency_ms,
        "message": f"Connexion modèle local validée ({model_clean} · {latency_ms} ms) — réponse : {text or 'OK'}",
    }


def _parse_tool_args(raw_args: Any) -> dict[str, Any]:
    if isinstance(raw_args, dict):
        return raw_args
    if isinstance(raw_args, str) and raw_args.strip():
        try:
            parsed = json.loads(raw_args)
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            return {}
    return {}


def run_local_copilot_turn(
    *,
    question: str,
    ws_payload: dict[str, Any],
    frozen_map: dict[int, dict[str, Any]] | None,
    history: list[dict[str, Any]],
    local_base_url: str,
    local_model: str,
    local_api_key: str = "",
    local_private_context: bool = False,
    context_tag: str = "general",
    context_note: str = "",
) -> dict[str, Any]:
    """Exécute un tour Copilot sur un LLM local (OpenAI-compatible / Ollama via Tailscale), sans jamais basculer vers le cloud."""
    active_sc = ws_payload["active_scenario"]
    base_pilotes = active_sc["pilotes"]
    daily = ws_payload["daily"]
    h13s = active_sc["h13s"]
    privacy_mode = "private_local" if local_private_context else "anonymized"

    def offline_response(reason: str) -> dict[str, Any]:
        txt = answer_copilot(
            question,
            ws_payload["model"],
            daily,
            h13s,
            ws_payload["week_schedule"],
            active_sc["budget_2026"],
            active_sc["name"],
            ws_payload["audit_logs"],
        )
        prefix = f"> **Mode hors-ligne** : {reason}\n\n" if reason else ""
        return {
            "reply": prefix + txt,
            "mode": "offline",
            "provider": "local",
            "model": "moteur-cgnc-local",
            "requested_model": local_model or "local",
            "failover_used": False,
            "privacy_mode": privacy_mode,
            "tools_unsupported": False,
            "proposed_actions": [],
            "simulations": [],
            "usage": {"input_tokens": 0, "output_tokens": 0},
            "tools_used": [],
            "fallback_reason": reason,
        }

    if not local_base_url or not local_model:
        return offline_response("serveur local Mac non configuré (cliquez sur **⚙ Réglages** → **💻 Local**).")

    try:
        clean_url = validate_local_base_url(local_base_url)
    except ValueError as exc:
        return offline_response(f"{exc} (aucun envoi cloud).")

    ctx = (
        build_local_private_context(ws_payload, active_context=context_tag)
        if local_private_context
        else build_anonymized_context(ws_payload, active_context=context_tag)
    )
    sys_prompt = _build_system_prompt(ctx, context_note=context_note, private_local=local_private_context)

    messages: list[dict[str, Any]] = [{"role": "system", "content": sys_prompt}]
    for msg in history[-10:]:
        role = "assistant" if msg.get("role") == "assistant" else "user"
        txt = str(msg.get("content", "")).strip()
        if txt:
            messages.append({"role": role, "content": txt[:4000]})
    messages.append({"role": "user", "content": question.strip()[:4000]})

    proposed_actions: list[dict[str, Any]] = []
    simulations: list[dict[str, Any]] = []
    tools_used: list[str] = []
    in_tok = 0
    out_tok = 0
    final_text = ""
    tools_enabled = True
    tools_unsupported = False

    try:
        for turn_idx in range(4):
            payload: dict[str, Any] = {
                "model": local_model,
                "messages": messages,
                "temperature": 0.2,
                "max_tokens": 2048,
            }
            if tools_enabled:
                payload["tools"] = _OPENAI_TOOLS
                payload["tool_choice"] = "auto"

            try:
                resp = _call_local_openai_chat(clean_url, payload, local_api_key=local_api_key, timeout=95)
            except LocalLLMError as exc:
                if turn_idx == 0 and tools_enabled and _is_tools_unsupported_error(exc):
                    tools_enabled = False
                    tools_unsupported = True
                    payload.pop("tools", None)
                    payload.pop("tool_choice", None)
                    resp = _call_local_openai_chat(clean_url, payload, local_api_key=local_api_key, timeout=95)
                else:
                    raise

            usage = resp.get("usage") or {}
            in_tok += int(usage.get("prompt_tokens") or 0)
            out_tok += int(usage.get("completion_tokens") or 0)

            choices = resp.get("choices") or []
            if not choices:
                break
            assistant_msg = (choices[0].get("message") or {}) if isinstance(choices[0], dict) else {}
            tool_calls = assistant_msg.get("tool_calls") or []
            if not tool_calls:
                final_text = _strip_think_tags(str(assistant_msg.get("content") or ""))
                break

            messages.append(
                {
                    "role": "assistant",
                    "content": assistant_msg.get("content") or "",
                    "tool_calls": tool_calls,
                }
            )
            for tc in tool_calls:
                fn = tc.get("function") or {}
                fname = str(fn.get("name") or "")
                args = _parse_tool_args(fn.get("arguments"))
                call_id = str(tc.get("id") or f"call_{fname}_{turn_idx}")
                tools_used.append(fname)
                if fname == "simulate_what_if":
                    sim = run_what_if_simulation(
                        base_pilotes,
                        daily,
                        h13s,
                        frozen_map,
                        args.get("pilotes_overrides") or {},
                        str(args.get("stress_id") or "ref"),
                    )
                    simulations.append(sim)
                    result_obj: dict[str, Any] = sim
                elif fname == "propose_action":
                    act = build_proposed_action(
                        str(args.get("action_type") or ""),
                        str(args.get("title") or ""),
                        str(args.get("rationale") or ""),
                        args.get("payload") or {},
                        base_pilotes,
                        daily,
                        h13s,
                        frozen_map,
                    )
                    if act:
                        proposed_actions.append(act)
                        result_obj = {"queued": True, "action": act}
                    else:
                        result_obj = {"queued": False, "error": "Paramètres d'action invalides"}
                else:
                    result_obj = {"error": f"Outil inconnu : {fname}"}
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call_id,
                        "name": fname,
                        "content": json.dumps(result_obj, ensure_ascii=False),
                    }
                )

        if not final_text:
            if proposed_actions:
                final_text = "J'ai préparé l'action demandée ci-dessous. Vérifiez l'aperçu d'impact puis cliquez sur **Appliquer** pour l'enregistrer."
            else:
                final_text = "Analyse locale terminée sans contenu textuel supplémentaire."

        return {
            "reply": final_text,
            "mode": "local",
            "provider": "local",
            "model": local_model,
            "requested_model": local_model,
            "failover_used": False,
            "privacy_mode": privacy_mode,
            "tools_unsupported": tools_unsupported,
            "proposed_actions": proposed_actions,
            "simulations": simulations,
            "usage": {"input_tokens": in_tok, "output_tokens": out_tok},
            "tools_used": sorted(set(tools_used)),
            "fallback_reason": "",
        }
    except Exception as exc:
        return offline_response(f"serveur local injoignable ({str(exc)[:180]}). Réponse calculée localement (aucun envoi cloud).")

