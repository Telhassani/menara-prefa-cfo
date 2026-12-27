"""Connecteur ERP (X-ERP-Key), Balance Âgée AR/AP réelle (DSO/DPO) et Analytique Familles Béton Préfabriqué."""
from __future__ import annotations

import csv
import hashlib
import io
import secrets
import unicodedata
from typing import Any


PRECAST_FAMILIES = (
    "Poutrelles / Hourdis",
    "Bordures / Pavés",
    "Agglos",
    "BPE",
)

ERP_TEST_KIT_SPECS: list[dict[str, str]] = [
    {
        "id": "erp_aged_ar_ap_csv",
        "dataset": "aged_balances",
        "filename": "Balance_Agee_ERP_MenaraPrefa.csv",
        "label": "Balance Âgée AR/AP ERP (CSV — 8 tiers)",
        "description": "Extrait ERP clients BTP (SGTM, TGCC, Somagec, Jet) & fournisseurs (Ciments du Sud, Acier Maghreb).",
    },
    {
        "id": "erp_families_beton_csv",
        "dataset": "analytics_families",
        "filename": "Analytique_Familles_Beton_2026.csv",
        "label": "Analytique Familles Béton 2026 (CSV — 4 familles)",
        "description": "Budget vs Réel CA et coûts directs par famille préfa (Poutrelles/Hourdis, Bordures/Pavés, Agglos, BPE).",
    },
]

_ERP_AGED_CSV = """side;tiers;ice;bucket_0_30;bucket_31_60;bucket_61_90;bucket_90_plus
AR;SGTM — Chantiers Haouz;001521004000018;24500000;11200000;4800000;1400000
AR;TGCC — Marrakech Centre;001598221000034;19800000;8900000;3600000;950000
AR;Jet Contractors;001644009000022;14200000;6100000;2900000;1850000
AR;Somagec Sud;001701445000051;11600000;4400000;1900000;720000
AR;Retenues Garantie BTP (3427);—;15400000;3800000;2100000;3100000
AP;Ciments du Sud SA;001548291000042;28400000;9200000;2450000;0
AP;Acier Maghreb Négoce;002193448000018;16200000;6800000;1820000;0
AP;Carrières de l'Atlas;000984112000095;9400000;3100000;620000;0
"""

_ERP_FAMILIES_CSV = """family;ca_budget;ca_reel;cout_budget;cout_reel
Poutrelles / Hourdis;265000000;278400000;174900000;180960000
Bordures / Pavés;168000000;162500000;112560000;110500000
Agglos;112000000;118900000;79520000;83230000
BPE;155000000;164200000;113150000;118224000
"""


def get_erp_test_kit_file(kit_id: str) -> tuple[str, str, bytes]:
    if kit_id == "erp_aged_ar_ap_csv":
        return "aged_balances", "Balance_Agee_ERP_MenaraPrefa.csv", _ERP_AGED_CSV.encode("utf-8")
    if kit_id == "erp_families_beton_csv":
        return "analytics_families", "Analytique_Familles_Beton_2026.csv", _ERP_FAMILIES_CSV.encode("utf-8")
    raise ValueError(f"Kit ERP inconnu : {kit_id}")


def hash_erp_key(raw_key: str) -> str:
    return hashlib.sha256((raw_key or "").strip().encode("utf-8")).hexdigest()


def generate_erp_key() -> tuple[str, str, str]:
    """Retourne (clé_en_clair, sha256_hash, préfixe_affichable)."""
    raw = f"mp_erp_{secrets.token_hex(18)}"
    return raw, hash_erp_key(raw), raw[:14]


def _norm(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(c)).lower().strip()


def _num(raw: Any) -> float:
    if raw is None or raw == "":
        return 0.0
    if isinstance(raw, (int, float)):
        return float(raw)
    s = str(raw).replace("\u00a0", "").replace(" ", "").replace(",", ".").strip()
    try:
        return float(s)
    except ValueError:
        return 0.0


def parse_erp_csv(content: bytes, dataset: str) -> list[dict[str, Any]]:
    text = content.decode("utf-8-sig", errors="replace")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if len(lines) < 2:
        raise ValueError("Fichier CSV ERP vide.")
    delim = ";" if lines[0].count(";") >= lines[0].count(",") else ","
    reader = csv.DictReader(io.StringIO("\n".join(lines)), delimiter=delim)
    out: list[dict[str, Any]] = []

    if dataset == "aged_balances":
        for row in reader:
            row_l = {_norm(k): v for k, v in row.items() if k}
            side = (row_l.get("side") or row_l.get("type") or "AR").strip().upper()
            if side not in ("AR", "AP"):
                side = "AP" if "fourn" in side.lower() else "AR"
            tiers = (row_l.get("tiers") or row_l.get("compte") or row_l.get("nom") or "").strip()
            if not tiers:
                continue
            b0 = max(0.0, _num(row_l.get("bucket_0_30") or row_l.get("0_30") or row_l.get("non_echu")))
            b1 = max(0.0, _num(row_l.get("bucket_31_60") or row_l.get("31_60")))
            b2 = max(0.0, _num(row_l.get("bucket_61_90") or row_l.get("61_90")))
            b3 = max(0.0, _num(row_l.get("bucket_90_plus") or row_l.get("90_plus") or row_l.get(">90")))
            out.append({
                "side": side,
                "tiers": tiers[:120],
                "ice": (row_l.get("ice") or "—").strip()[:32],
                "bucket_0_30": round(b0, 2),
                "bucket_31_60": round(b1, 2),
                "bucket_61_90": round(b2, 2),
                "bucket_90_plus": round(b3, 2),
                "total_mad": round(b0 + b1 + b2 + b3, 2),
            })
        if not out:
            raise ValueError("Aucune ligne de balance âgée AR/AP valide trouvée dans le CSV.")
        return out

    if dataset == "analytics_families":
        for row in reader:
            row_l = {_norm(k): v for k, v in row.items() if k}
            fam = (row_l.get("family") or row_l.get("famille") or "").strip()
            if not fam:
                continue
            out.append({
                "family": fam[:80],
                "ca_budget": round(max(0.0, _num(row_l.get("ca_budget"))), 2),
                "ca_reel": round(max(0.0, _num(row_l.get("ca_reel"))), 2),
                "cout_budget": round(max(0.0, _num(row_l.get("cout_budget"))), 2),
                "cout_reel": round(max(0.0, _num(row_l.get("cout_reel"))), 2),
            })
        if not out:
            raise ValueError("Aucune famille analytique béton trouvée dans le CSV.")
        return out

    raise ValueError(f"Jeu de données ERP non supporté : {dataset}")


def compute_aged_summary(rows: list[dict[str, Any]], model_2026: dict[str, Any]) -> dict[str, Any]:
    """Calcule les totaux AR/AP par tranche d'âge et le DSO / DPO réel vs modèle 2026P."""
    ar_rows = [r for r in rows if r["side"] == "AR"]
    ap_rows = [r for r in rows if r["side"] == "AP"]

    def _agg(items: list[dict[str, Any]]) -> dict[str, float]:
        b0 = sum(float(x["bucket_0_30"]) for x in items)
        b1 = sum(float(x["bucket_31_60"]) for x in items)
        b2 = sum(float(x["bucket_61_90"]) for x in items)
        b3 = sum(float(x["bucket_90_plus"]) for x in items)
        tot = b0 + b1 + b2 + b3
        return {
            "bucket_0_30": round(b0, 2),
            "bucket_31_60": round(b1, 2),
            "bucket_61_90": round(b2, 2),
            "bucket_90_plus": round(b3, 2),
            "overdue_60_plus": round(b2 + b3, 2),
            "total": round(tot, 2),
        }

    ar_tot = _agg(ar_rows)
    ap_tot = _agg(ap_rows)
    t26 = model_2026["totals"]
    r26 = model_2026["ratios"]
    ca_ttc = max(1.0, float(t26["ca"]) * 1.20)
    ach_ext_ttc = max(1.0, (float(t26["achats"]) + float(t26["externes"])) * 1.20)
    dso_real = round((ar_tot["total"] / ca_ttc) * 365.0, 1) if ar_tot["total"] > 0 else float(r26["dso"])
    dpo_real = round((ap_tot["total"] / ach_ext_ttc) * 365.0, 1) if ap_tot["total"] > 0 else float(r26["dpo"])

    top_ar = sorted(ar_rows, key=lambda x: float(x["bucket_61_90"]) + float(x["bucket_90_plus"]), reverse=True)[:5]
    top_ap = sorted(ap_rows, key=lambda x: float(x["bucket_61_90"]) + float(x["bucket_90_plus"]), reverse=True)[:5]

    return {
        "rows": rows,
        "ar": ar_tot,
        "ap": ap_tot,
        "dso_real": dso_real,
        "dso_model": round(float(r26["dso"]), 1),
        "dpo_real": dpo_real,
        "dpo_model": round(float(r26["dpo"]), 1),
        "top_ar_overdue": top_ar,
        "top_ap_overdue": top_ap,
    }


def compute_families_analytics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Calcule CA, Marge Brute et écarts Budget vs Réel pour les 4 familles béton préfabriqué."""
    items: list[dict[str, Any]] = []
    tot_ca_b = tot_ca_r = tot_c_b = tot_c_r = 0.0
    for r in rows:
        ca_b = float(r["ca_budget"])
        ca_r = float(r["ca_reel"])
        c_b = float(r["cout_budget"])
        c_r = float(r["cout_reel"])
        mb_b = ca_b - c_b
        mb_r = ca_r - c_r
        tot_ca_b += ca_b
        tot_ca_r += ca_r
        tot_c_b += c_b
        tot_c_r += c_r
        items.append({
            "family": r["family"],
            "ca_budget": round(ca_b, 2),
            "ca_reel": round(ca_r, 2),
            "ca_var": round(ca_r - ca_b, 2),
            "ca_var_pct": round(((ca_r - ca_b) / ca_b) * 100.0, 1) if ca_b else 0.0,
            "cout_budget": round(c_b, 2),
            "cout_reel": round(c_r, 2),
            "marge_budget": round(mb_b, 2),
            "marge_reel": round(mb_r, 2),
            "marge_pct_budget": round((mb_b / ca_b) * 100.0, 1) if ca_b else 0.0,
            "marge_pct_reel": round((mb_r / ca_r) * 100.0, 1) if ca_r else 0.0,
            "marge_var": round(mb_r - mb_b, 2),
        })
    tot_mb_b = tot_ca_b - tot_c_b
    tot_mb_r = tot_ca_r - tot_c_r
    return {
        "items": items,
        "totals": {
            "ca_budget": round(tot_ca_b, 2),
            "ca_reel": round(tot_ca_r, 2),
            "ca_var": round(tot_ca_r - tot_ca_b, 2),
            "ca_var_pct": round(((tot_ca_r - tot_ca_b) / tot_ca_b) * 100.0, 1) if tot_ca_b else 0.0,
            "marge_budget": round(tot_mb_b, 2),
            "marge_reel": round(tot_mb_r, 2),
            "marge_pct_budget": round((tot_mb_b / tot_ca_b) * 100.0, 1) if tot_ca_b else 0.0,
            "marge_pct_reel": round((tot_mb_r / tot_ca_r) * 100.0, 1) if tot_ca_r else 0.0,
            "marge_var": round(tot_mb_r - tot_mb_b, 2),
        },
    }
