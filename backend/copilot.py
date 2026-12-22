"""Copilot Financier DAF connecté en direct au moteur CGNC v2 et aux données SQLite."""
from __future__ import annotations

from typing import Any

from backend.engine import compute_13s


def _mdh(v: float) -> str:
    s = f"{abs(v) / 1e6:.1f}".replace(".", ",")
    return f"({s}) MDH" if v < -1000 else f"{s} MDH"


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
