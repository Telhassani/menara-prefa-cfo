"""Copilot IA DAF — Gemini 3.8 Flash / 3.5 Flash-Lite (REST stdlib) + Tool Calling Python CGNC + confidentialité stricte."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any, Callable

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
    }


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


def _build_system_prompt(anon_ctx: dict[str, Any], context_note: str = "") -> str:
    extra = f"\nFocus écran actuel : {context_note.strip()}" if context_note.strip() else ""
    return (
        "Tu es le **Copilot IA DAF Senior** de **Menara Préfa Global** (Marrakech, industrie du béton préfabriqué, ~700 MDH/an, filiale de Menara Holding).\n"
        "Tu maîtrises parfaitement le **CGNC Maroc**, la **Loi de Finances 50-25** (IS seuil 100 MDH, CM 0,25%, CSS), la **Loi 69-21** (délais de paiement 60j/120j), **SIMPL-TVA**, **CNSS Damancom**, **BFR / 13 semaines** et la gouvernance DAF.\n\n"
        "### Règles impératives\n"
        "1. **Langue & ton** : réponds toujours en **français exécutif**, clair, concis, structuré en Markdown (titres courts, puces, tableaux comparatifs pour les chiffres, valeurs en **MDH**, **%** ou **jours**).\n"
        "2. **Exactitude mathématique** : dès que l'utilisateur pose une question « What-if » ou de sensibilité (ex. ciment +2%, DSO +10j, croissance, taux dette, réintégrations IS), **appelle OBLIGATOIREMENT `simulate_what_if`** et cite les résultats exacts retournés par le moteur Python. Ne fais jamais d'approximation mentale si un outil s'applique.\n"
        "3. **Actions directes** : si l'utilisateur te demande de modifier un pilote, créer/cloner ou activer un scénario, ajouter une tâche DAF ou ajouter un flux S1, **appelle `propose_action`**. Ne prétends jamais que l'action est déjà appliquée : précise qu'il suffit de cliquer sur **Appliquer** dans la carte ci-dessous.\n"
        "4. **Confidentialité zéro fuite** : tu ne reçois volontairement aucun nom de client, fournisseur, ICE ou numéro de compte bancaire. Pour les e-mails de relance, mémos ou flux types, utilise des balises explicites comme `[Nom Client]`, `[Montant]`, `[Échéance]`, sauf si le DAF tape lui-même un nom dans sa demande.\n"
        "5. **Livrables Conseil** : lorsque demandé, rédige des notes prêtes à copier/exporter (synthèse clôture, flash Conseil Menara Holding, e-mail de relance).\n"
        f"{extra}\n\n"
        "### Agrégats financiers anonymisés en direct (SQLite)\n"
        f"```json\n{json.dumps(anon_ctx, ensure_ascii=False)}\n```"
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
            "model": active_model,
            "requested_model": model,
            "failover_used": active_model != model,
            "proposed_actions": proposed_actions,
            "simulations": simulations,
            "usage": {"input_tokens": in_tok, "output_tokens": out_tok},
            "tools_used": sorted(set(tools_used)),
            "fallback_reason": "",
        }
    except Exception as exc:
        return offline_response(f"appel Gemini indisponible ({str(exc)[:180]}). Réponse calculée localement.")
