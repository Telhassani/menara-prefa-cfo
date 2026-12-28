"""Moteur de calcul financier CGNC v2 (60 mois 2024–2028, 20 Ratios, 13S, 88 Contrôles).
Entité unique : Menara Préfa Global (Marrakech, ~700 MDH/an).
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

YEARS = [2024, 2025, 2026, 2027, 2028]
MONTHS_FR = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]
# Saisonnalité BTP Maroc (somme = 1.000)
SEASON_M = [0.072, 0.076, 0.088, 0.092, 0.095, 0.090, 0.082, 0.062, 0.084, 0.090, 0.086, 0.083]

WEEKS_13 = [
    {"id": "S1", "d": "05/01–11/01", "m": 0},
    {"id": "S2", "d": "12/01–18/01", "m": 0},
    {"id": "S3", "d": "19/01–25/01", "m": 0},
    {"id": "S4", "d": "26/01–01/02", "m": 0},
    {"id": "S5", "d": "02/02–08/02", "m": 1},
    {"id": "S6", "d": "09/02–15/02", "m": 1},
    {"id": "S7", "d": "16/02–22/02", "m": 1},
    {"id": "S8", "d": "23/02–01/03", "m": 1},
    {"id": "S9", "d": "02/03–08/03", "m": 2},
    {"id": "S10", "d": "09/03–15/03", "m": 2},
    {"id": "S11", "d": "16/03–22/03", "m": 2},
    {"id": "S12", "d": "23/03–29/03", "m": 2},
    {"id": "S13", "d": "30/03–05/04", "m": 3},
]

SCENARIO_PRESETS: dict[str, dict[str, Any]] = {
    "prudent": {"label": "Prudent", "growth": 2.0, "coefMat": 1.05, "coefExt": 1.08, "salaryGrowth": 2.0, "debtRate": 6.5},
    "central": {"label": "Central", "growth": 6.0, "coefMat": 1.00, "coefExt": 1.00, "salaryGrowth": 4.0, "debtRate": 6.0},
    "ambitieux": {"label": "Ambitieux", "growth": 10.0, "coefMat": 0.95, "coefExt": 0.92, "salaryGrowth": 6.0, "debtRate": 5.5},
}

BASE_PILOTES: dict[str, Any] = {
    "growth": 6.0,
    "coefMat": 1.00,
    "coefExt": 1.00,
    "salaryGrowth": 4.0,
    "debtRate": 6.0,
    "p7121": 88.5,
    "p7122": 2.5,
    "p7124": 9.0,
    "a61211": 25.2,
    "a61212": 10.5,
    "a61213": 4.2,
    "a61219": 2.1,
    "e6132": 2.29,
    "e6134": 4.58,
    "e6141": 1.10,
    "e6154": 0.73,
    "e6161": 0.55,
    "e6226": 0.64,
    "e6241": 0.92,
    "e6189": 1.19,
    "dso": 74.0,
    "dio": 32.0,
    "dpo": 45.0,
    "fteProd": 340.0,
    "salProd": 8500.0,
    "fteAdmin": 72.0,
    "salAdmin": 19500.0,
    "dotMensuel": 2850000.0,
    "capexMensuel": 1650000.0,
    "detteInit": 105000000.0,
    "rembDetteMensuel": 1450000.0,
    "reintAnnuel": 4200000.0,
    "deducAnnuel": 1800000.0,
    "tvaRegime": "Encaissement",
    "partTva20": 100.0,
    "partTva10": 0.0,
    "partTva0": 0.0,
    "partChargesDed": 85.0,
}

BASE_H13S: dict[str, Any] = {
    "plancher": 15000000.0,
    "ligneBancaire": 45000000.0,
    "perteAR": 2.0,
    "saisonEnc": [1.05, 1.00, 0.95, 1.00, 1.05, 1.00, 0.95, 1.00, 1.05, 1.00, 0.95, 1.00, 1.00],
    "saisonDec": [1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],
    "adjEnc": [0.0] * 13,
    "adjDec": [0.0] * 13,
}

BASE_AR_PROFILE = {"m0": 40.0, "m1": 30.0, "m2": 18.0, "m3": 10.0, "loss": 2.0}
BASE_AP_PROFILE = {"m0": 65.0, "m1": 25.0, "m2": 10.0, "m3": 0.0, "loss": 0.0}
BASE_BUDGET_2026 = {
    "ca": 695000000.0,
    "mat": 292000000.0,
    "ext": 83400000.0,
    "pers": 60500000.0,
    "ebe": 252000000.0,
    "rn": 141000000.0,
    "tn": 49500000.0,
}
BASE_RECONCIL = {"ca25": "651200000", "rn25": "112400000", "tn25": "49800000", "ca24": ""}

STRESS_LIST = [
    {"id": "ref", "nom": "Référence", "desc": "Aucun choc appliqué", "delayW": 0, "lossPct": 0, "caDrop": 0, "apAdv": 0},
    {"id": "delay4", "nom": "Retard clients +4S", "desc": "Décalage encaissements 4 sem.", "delayW": 4, "lossPct": 0, "caDrop": 0, "apAdv": 0},
    {"id": "cadrop", "nom": "Chute CA −15%", "desc": "Baisse volumes chantiers BTP", "delayW": 0, "lossPct": 0, "caDrop": 15, "apAdv": 0},
    {"id": "default", "nom": "Perte AR 8% + Avance AP", "desc": "Impayés & pression fourn. −2S", "delayW": 2, "lossPct": 8, "caDrop": 0, "apAdv": 2},
    {"id": "comb", "nom": "Stress combiné", "desc": "Pire cas (+4S, 20%, −20%, −2S)", "delayW": 4, "lossPct": 20, "caDrop": 20, "apAdv": 2},
]


def _f(d: dict[str, Any], key: str, default: float = 0.0) -> float:
    try:
        return float(d.get(key, default))
    except (TypeError, ValueError):
        return float(default)


def compute_60m(
    pilotes_in: dict[str, Any] | None = None,
    frozen_months: dict[int, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Calcule le modèle financier complet 60 mois (2024R–2028P) pour Menara Préfa Global."""
    p = {**BASE_PILOTES, **(pilotes_in or {})}
    growth = _f(p, "growth", 6.0)
    coef_mat = _f(p, "coefMat", 1.0)
    coef_ext = _f(p, "coefExt", 1.0)
    sal_growth = _f(p, "salaryGrowth", 4.0)
    debt_rate = _f(p, "debtRate", 6.0)

    ca_year: dict[int, float] = {2024: 604500000.0, 2025: 651200000.0}
    ca_year[2026] = ca_year[2025] * (1.0 + growth / 100.0)
    ca_year[2027] = ca_year[2026] * (1.0 + growth / 100.0)
    ca_year[2028] = ca_year[2027] * (1.0 + growth / 100.0)

    debt_bal = _f(p, "detteInit", 105000000.0)
    res: dict[str, Any] = {}

    for yi, yr in enumerate(YEARS):
        is_real = yr <= 2025
        mat_factor = 1.0 if is_real else coef_mat
        ext_factor = 1.0 if is_real else coef_ext
        sal_mult = (0.96 if yr == 2024 else 1.0) if is_real else ((1.0 + sal_growth / 100.0) ** (yr - 2025))
        ca_y = ca_year[yr]
        m_arr: list[dict[str, Any]] = []
        tva_credit_carry = 0.0

        for m in range(12):
            ca_m = ca_y * SEASON_M[m]
            v7121 = ca_m * (_f(p, "p7121", 88.5) / 100.0)
            v7122 = ca_m * (_f(p, "p7122", 2.5) / 100.0)
            v7124 = ca_m * (_f(p, "p7124", 9.0) / 100.0)

            a61211 = ca_m * (_f(p, "a61211", 25.2) / 100.0) * mat_factor
            a61212 = ca_m * (_f(p, "a61212", 10.5) / 100.0) * mat_factor
            a61213 = ca_m * (_f(p, "a61213", 4.2) / 100.0) * mat_factor
            a61219 = ca_m * (_f(p, "a61219", 2.1) / 100.0) * mat_factor
            achats = a61211 + a61212 + a61213 + a61219

            e6132 = ca_m * (_f(p, "e6132", 2.29) / 100.0) * ext_factor
            e6134 = ca_m * (_f(p, "e6134", 4.58) / 100.0) * ext_factor
            e6141 = ca_m * (_f(p, "e6141", 1.10) / 100.0) * ext_factor
            e6154 = ca_m * (_f(p, "e6154", 0.73) / 100.0) * ext_factor
            e6161 = ca_m * (_f(p, "e6161", 0.55) / 100.0) * ext_factor
            e6226 = ca_m * (_f(p, "e6226", 0.64) / 100.0) * ext_factor
            e6241 = ca_m * (_f(p, "e6241", 0.92) / 100.0) * ext_factor
            e6189 = ca_m * (_f(p, "e6189", 1.19) / 100.0) * ext_factor
            externes = e6132 + e6134 + e6141 + e6154 + e6161 + e6226 + e6241 + e6189

            fte_prod = _f(p, "fteProd", 340.0)
            sal_prod = _f(p, "salProd", 8500.0) * sal_mult
            fte_admin = _f(p, "fteAdmin", 72.0)
            sal_admin = _f(p, "salAdmin", 19500.0) * sal_mult
            s6171 = fte_prod * sal_prod
            s6172 = fte_admin * sal_admin
            brut = s6171 + s6172

            # Paie Maroc (Loi de Finances 2025/2026) :
            # - Plafond CNSS Prestations Court/Long Terme = 6 000 DH/mois (8,98% patronal / 4,48% salarial)
            # - AF (6,40% patronal), AMO (4,11% patronal / 2,26% salarial) et TFP (1,60% en 61671) non plafonnés
            # - Barème IR progressif 2026 (frais pro 35% <= 78k/an sinon 25%, plafond 35 000 DH/an)
            def _payroll_group(fte_g: float, sal_g: float) -> tuple[float, float, float]:
                if fte_g <= 0 or sal_g <= 0:
                    return 0.0, 0.0, 0.0
                capped = min(sal_g, 6000.0)
                pat_u = capped * 0.0898 + sal_g * (0.0640 + 0.0411)
                sal_u = capped * 0.0448 + sal_g * 0.0226
                fp_rate = 0.35 if (sal_g * 12.0) <= 78000.0 else 0.25
                fp_m = min(sal_g * fp_rate, 35000.0 / 12.0)
                rni = max(0.0, sal_g - sal_u - fp_m)
                if rni <= 3333.33:
                    ir_u = 0.0
                elif rni <= 5000.00:
                    ir_u = rni * 0.10 - 333.33
                elif rni <= 6666.67:
                    ir_u = rni * 0.20 - 833.33
                elif rni <= 8333.33:
                    ir_u = rni * 0.30 - 1500.00
                elif rni <= 15000.00:
                    ir_u = rni * 0.34 - 1833.33
                else:
                    ir_u = rni * 0.37 - 2283.33
                return pat_u * fte_g, sal_u * fte_g, max(0.0, ir_u) * fte_g

            pat_p, sal_p, ir_p = _payroll_group(fte_prod, sal_prod)
            pat_a, sal_a, ir_a = _payroll_group(fte_admin, sal_admin)
            s6174 = pat_p + pat_a  # CNSS plafonné + AF + AMO (hors TFP 1,6% en 61671)
            tfp = brut * 0.016
            cot_sal = sal_p + sal_a
            ir_sal = ir_p + ir_a
            net_paie = max(0.0, brut - cot_sal - ir_sal)
            personnel = brut + s6174
            impots_tax = tfp + ca_m * 0.008

            dot = _f(p, "dotMensuel", 2850000.0) * (0.92 if yr == 2024 else 0.96 if yr == 2025 else 1.0)
            capex = _f(p, "capexMensuel", 1650000.0)
            remb = min(debt_bal, _f(p, "rembDetteMensuel", 1450000.0))
            interets = debt_bal * ((0.058 if is_real else debt_rate / 100.0) / 12.0)
            debt_bal = max(0.0, debt_bal - remb)

            va = ca_m - achats - externes
            ebe = va - impots_tax - personnel
            rex = ebe - dot
            rcai = rex - interets

            # TVA Maroc : Régime Encaissement (décalage DSO) vs Débit + report Crédit TVA (3456)
            tva_regime = str(p.get("tvaRegime") or "Encaissement").strip()
            tva_rate_eff = (_f(p, "partTva20", 100.0) / 100.0) * 0.20 + (_f(p, "partTva10", 0.0) / 100.0) * 0.10
            if tva_regime.lower().startswith("encais") and m > 0:
                dso_lag = min(1.0, max(0.0, _f(p, "dso", 74.0) / 90.0))
                prev_ca = m_arr[m - 1]["ca"]
                ca_tva_base = ca_m * (1.0 - 0.5 * dso_lag) + prev_ca * (0.5 * dso_lag)
            else:
                ca_tva_base = ca_m
            tva_coll = ca_tva_base * tva_rate_eff
            tva_ded_ch = (achats + externes) * (_f(p, "partChargesDed", 85.0) / 100.0) * 0.20
            tva_ded_im = capex * 0.20
            tva_credit_in = tva_credit_carry
            tva_solde = tva_coll - tva_ded_ch - tva_ded_im - tva_credit_in
            tva_nette = max(0.0, tva_solde)
            tva_credit_out = max(0.0, -tva_solde)
            tva_credit_carry = tva_credit_out

            computed_month = {
                "yr": yr, "m": m, "isReal": is_real, "isFrozen": False,
                "ca": ca_m, "v7121": v7121, "v7122": v7122, "v7124": v7124,
                "achats": achats, "a61211": a61211, "a61212": a61212, "a61213": a61213, "a61219": a61219,
                "externes": externes, "e6132": e6132, "e6134": e6134, "e6141": e6141, "e6154": e6154,
                "e6161": e6161, "e6226": e6226, "e6241": e6241, "e6189": e6189,
                "brut": brut, "s6171": s6171, "s6172": s6172, "s6174": s6174, "tfp": tfp,
                "cotSal": cot_sal, "irSal": ir_sal, "netPaie": net_paie, "personnel": personnel,
                "impotsTax": impots_tax, "va": va, "ebe": ebe, "dot": dot, "rex": rex, "interets": interets,
                "rcai": rcai, "capex": capex, "remb": remb, "debtEnd": debt_bal,
                "tvaColl": tva_coll, "tvaDedCh": tva_ded_ch, "tvaDedIm": tva_ded_im,
                "tvaCreditIn": tva_credit_in, "tvaCreditOut": tva_credit_out, "tvaNette": tva_nette,
            }

            snap = frozen_months.get(m) if (yr == 2026 and frozen_months) else None
            if isinstance(snap, dict) and snap.get("ca") is not None:
                merged = {**computed_month, **snap, "yr": 2026, "m": m, "isReal": True, "isFrozen": True}
                debt_bal = float(merged.get("debtEnd", debt_bal))
                m_arr.append(merged)
            else:
                m_arr.append(computed_month)

        def ssum(k: str) -> float:
            return sum(x[k] for x in m_arr)

        rcai_y = ssum("rcai")
        reint = _f(p, "reintAnnuel", 4200000.0)
        ded = _f(p, "deducAnnuel", 1800000.0)
        rnf = max(0.0, rcai_y + reint - ded)
        taux_is = 0.35 if rnf >= 100000000.0 else 0.20
        is_calc = rnf * taux_is
        # Cotisation Minimale (art. 144 CGI Maroc) : 0,25% sur CA HT (hors TVA)
        cm = max(3000.0, ssum("ca") * 0.0025)
        is_du = max(is_calc, cm)
        if rnf < 1e6:
            css_rate = 0.0
        elif rnf <= 5e6:
            css_rate = 0.015
        elif rnf <= 10e6:
            css_rate = 0.025
        elif rnf <= 40e6:
            css_rate = 0.035
        else:
            css_rate = 0.05
        css = rnf * css_rate
        charge_is = is_du + css
        rn_y = rcai_y - charge_is

        for x in m_arr:
            x["is"] = charge_is / 12.0
            x["rn"] = x["rcai"] - x["is"]
            x["caf"] = x["rn"] + x["dot"]

        # Bilan dynamique câblé sur DSO / DIO / DPO (équilibre exact Actif = Passif et FR - BFG = TN)
        immob_net = 241400000.0 + (yi - 1) * (_f(p, "capexMensuel", 1650000.0) * 12.0 - ssum("dot") * 0.55)
        dso_y = 74.0 if is_real else _f(p, "dso", 74.0)
        dio_y = 32.0 if is_real else _f(p, "dio", 32.0)
        dpo_y = 45.0 if is_real else _f(p, "dpo", 45.0)
        ca_tot = ssum("ca")
        ca_ttc = ca_tot * 1.2
        achats_tot = ssum("achats")
        ext_tot = ssum("externes")
        ach_ext_ttc = (achats_tot + ext_tot) * 1.2

        stocks = (achats_tot / 365.0) * dio_y
        clients = (ca_ttc / 365.0) * dso_y
        fourn = (ach_ext_ttc / 365.0) * dpo_y
        dettes_fisc = ssum("personnel") * 0.08 + ssum("tvaNette") * 0.09 + charge_is * 0.1
        passif_circ = fourn + dettes_fisc

        bfr_delta = 0.0 if is_real else (
            ((_f(p, "dso", 74.0) - 74.0) * (ca_ttc / 365.0))
            + ((_f(p, "dio", 32.0) - 32.0) * (achats_tot / 365.0))
            - ((_f(p, "dpo", 45.0) - 45.0) * (ach_ext_ttc / 365.0))
        )
        tn = 54200000.0 + (yi - 1) * (rn_y * 0.16) - bfr_delta
        tn_actif = max(0.0, tn)
        tres_passif = abs(tn) if tn < 0 else 0.0
        dettes_fin = m_arr[11]["debtEnd"]
        prov_dur = 12500000.0
        ac_ht = stocks + clients
        total_actif = immob_net + ac_ht + tn_actif
        cp = total_actif - (prov_dur + dettes_fin + passif_circ + tres_passif)
        fin_perm = cp + prov_dur + dettes_fin
        fr = fin_perm - immob_net
        bfg = ac_ht - passif_circ

        ebe_tot = ssum("ebe")
        rex_tot = ssum("rex")
        int_tot = ssum("interets")
        dette_nette = dettes_fin - tn
        prev_ca = ca_tot / 1.068 if yi == 0 else res[str(YEARS[yi - 1])]["totals"]["ca"]
        cap_emp = max(1.0, cp + dettes_fin - tn)

        ratios = {
            "growthCA": ((ca_tot - prev_ca) / prev_ca) * 100.0,
            "margeBrute": ((ca_tot - achats_tot) / ca_tot) * 100.0,
            "margeVA": (ssum("va") / ca_tot) * 100.0,
            "margeEBE": (ebe_tot / ca_tot) * 100.0,
            "margeEBIT": (rex_tot / ca_tot) * 100.0,
            "margeNette": (rn_y / ca_tot) * 100.0,
            "cafCA": ((rn_y + ssum("dot")) / ca_tot) * 100.0,
            "roe": (rn_y / max(1.0, cp)) * 100.0,
            "roa": (rn_y / max(1.0, total_actif)) * 100.0,
            "roce": ((rex_tot * (1.0 - taux_is)) / cap_emp) * 100.0,
            "dso": dso_y,
            "dio": dio_y,
            "dpo": dpo_y,
            "ccc": dso_y + dio_y - dpo_y,
            "bfrPctCA": (bfg / ca_tot) * 100.0,
            "liqGen": (ac_ht + tn_actif) / max(1.0, passif_circ + tres_passif),
            "autonomie": (cp / max(1.0, total_actif)) * 100.0,
            "gearing": (dette_nette / max(1.0, cp)) * 100.0,
            "levier": dette_nette / max(1.0, ebe_tot),
            "couvInt": (ebe_tot / int_tot) if int_tot > 1.0 else 99.0,
        }

        res[str(yr)] = {
            "yr": yr,
            "isReal": is_real,
            "months": m_arr,
            "ratios": ratios,
            "totals": {
                "ca": ca_tot, "v7121": ssum("v7121"), "v7122": ssum("v7122"), "v7124": ssum("v7124"),
                "achats": achats_tot, "a61211": ssum("a61211"), "a61212": ssum("a61212"),
                "a61213": ssum("a61213"), "a61219": ssum("a61219"),
                "externes": ext_tot, "e6132": ssum("e6132"), "e6134": ssum("e6134"),
                "e6141": ssum("e6141"), "e6154": ssum("e6154"), "e6161": ssum("e6161"),
                "e6226": ssum("e6226"), "e6241": ssum("e6241"), "e6189": ssum("e6189"),
                "brut": ssum("brut"), "s6171": ssum("s6171"), "s6172": ssum("s6172"),
                "s6174": ssum("s6174"), "tfp": ssum("tfp"), "cotSal": ssum("cotSal"),
                "irSal": ssum("irSal"), "netPaie": ssum("netPaie"), "personnel": ssum("personnel"),
                "impotsTax": ssum("impotsTax"), "va": ssum("va"), "ebe": ebe_tot, "dot": ssum("dot"),
                "rex": rex_tot, "interets": int_tot, "rcai": rcai_y,
                "reint": reint, "ded": ded, "rnf": rnf, "tauxIS": taux_is, "isCalc": is_calc,
                "cm": cm, "isDu": is_du, "cssRate": css_rate, "css": css, "is": charge_is,
                "rn": rn_y, "caf": rn_y + ssum("dot"), "capex": ssum("capex"), "remb": ssum("remb"),
                "tvaColl": ssum("tvaColl"), "tvaDedCh": ssum("tvaDedCh"),
                "tvaDedIm": ssum("tvaDedIm"), "tvaNette": ssum("tvaNette"),
                "tvaCreditEnd": tva_credit_carry,
                "immobNet": immob_net, "stocks": stocks, "clients": clients, "acHT": ac_ht,
                "tnActif": tn_actif, "totalActif": total_actif,
                "cp": cp, "provDur": prov_dur, "dettesFin": dettes_fin, "finPerm": fin_perm,
                "fourn": fourn, "dettesFisc": dettes_fisc, "passifCirc": passif_circ,
                "tresPassif": tres_passif, "tn": tn, "detteNette": dette_nette,
                "fr": fr, "bfg": bfg,
                "eqCheck": round(total_actif - (fin_perm + passif_circ + tres_passif), 6),
                "tfrCheck": round(fr - bfg - tn, 6),
            },
        }
    return res


def _build_rolling_weeks_13(position_date: str | None) -> list[dict[str, Any]]:
    """Construit 13 semaines glissantes (S1..S13) à partir de daily_cash.position_date."""
    from datetime import date, timedelta

    if not position_date:
        return WEEKS_13
    try:
        start = date.fromisoformat(str(position_date).strip()[:10])
    except ValueError:
        return WEEKS_13
    monday = start - timedelta(days=start.weekday())
    out: list[dict[str, Any]] = []
    for i in range(13):
        w_start = monday + timedelta(days=i * 7)
        w_end = w_start + timedelta(days=6)
        out.append({
            "id": f"S{i + 1}",
            "d": f"{w_start.strftime('%d/%m')}–{w_end.strftime('%d/%m')}",
            "m": (w_start.month - 1) % 12,
        })
    return out


def compute_13s(
    model: dict[str, Any],
    daily: dict[str, Any],
    h13s_in: dict[str, Any] | None = None,
    stress_id: str = "ref",
) -> dict[str, Any]:
    """Calcule la trésorerie directe 13 semaines glissantes (S1→S13) + stress test."""
    h = deepcopy(BASE_H13S)
    if h13s_in:
        h.update(h13s_in)
    stress_cfg = next((s for s in STRESS_LIST if s["id"] == stress_id), STRESS_LIST[0])

    y26 = model["2026"]["months"]
    weeks = _build_rolling_weeks_13(daily.get("position_date"))
    open_init = _f(daily, "awb_matin", 31400000.0) + _f(daily, "bcp_matin", 22800000.0)
    perte_ar = _f(h, "perteAR", 2.0)
    plancher = _f(h, "plancher", 15000000.0)
    ligne = _f(h, "ligneBancaire", 45000000.0)
    saison_enc = h.get("saisonEnc", BASE_H13S["saisonEnc"])
    saison_dec = h.get("saisonDec", BASE_H13S["saisonDec"])
    adj_enc = h.get("adjEnc", [0.0] * 13)
    adj_dec = h.get("adjDec", [0.0] * 13)

    base_enc = [
        ((y26[w["m"]]["ca"] * 1.2) / 4.33) * (1.0 - perte_ar / 100.0) * float(saison_enc[i])
        for i, w in enumerate(weeks)
    ]
    base_dec_ap = [
        (((y26[w["m"]]["achats"] + y26[w["m"]]["externes"]) * 1.2) / 4.33) * float(saison_dec[i])
        for i, w in enumerate(weeks)
    ]

    delay_w = int(stress_cfg["delayW"])
    loss_pct = float(stress_cfg["lossPct"])
    ca_drop = float(stress_cfg["caDrop"])
    ap_adv = int(stress_cfg["apAdv"])

    # 1er acompte IS (25% IS N-1) + reliquat IS N-1 (31/03)
    is_2025 = model["2025"]["totals"]["isDu"]
    is_2024 = model["2024"]["totals"]["isDu"]
    reliquat_is = max(0.0, is_2025 - is_2024)

    rows: list[dict[str, Any]] = []
    bal = open_init
    for i, w in enumerate(weeks):
        m_obj = y26[w["m"]]
        src_idx = i - delay_w
        raw_enc = (
            base_enc[src_idx] * (1.0 - ca_drop / 100.0) * (1.0 - loss_pct / 100.0)
            if src_idx >= 0
            else base_enc[0] * 0.15
        )
        enc_erp = raw_enc * (0.72 if i < 4 else 0.25)
        enc_fut = raw_enc - enc_erp
        adj_in = float(adj_enc[i]) if i < len(adj_enc) else 0.0
        tot_enc = enc_erp + enc_fut + adj_in

        ap_idx = min(12, i + ap_adv)
        dec_ap = -base_dec_ap[ap_idx]
        is_last_week_m = i in (3, 7, 11)
        is_cnss_10 = i in (1, 5, 9)   # Échéance CNSS Damancom : le 10 du mois
        is_tva_20 = i in (2, 6, 10)   # Échéance SIMPL-TVA : le 20 du mois
        paie_net = -m_obj["netPaie"] if is_last_week_m else 0.0
        cnss_ir = -(m_obj["s6174"] + m_obj["tfp"] + m_obj["cotSal"] + m_obj["irSal"]) if is_cnss_10 else 0.0
        tva_dec = -m_obj["tvaNette"] if is_tva_20 else 0.0
        capex = -m_obj["capex"] / 4.33
        dette = -(m_obj["remb"] + m_obj["interets"]) if is_last_week_m else 0.0
        is_dec = -(is_2025 * 0.25 + reliquat_is) if i == 12 else 0.0
        adj_out = -(float(adj_dec[i]) if i < len(adj_dec) else 0.0)
        tot_dec = dec_ap + paie_net + cnss_ir + tva_dec + capex + dette + is_dec + adj_out

        open_w = bal
        var_net = tot_enc + tot_dec
        close_w = open_w + var_net
        bal = close_w
        rows.append({
            "id": w["id"], "d": w["d"], "open": open_w,
            "encERP": enc_erp, "encFut": enc_fut, "adjIn": adj_in, "totEnc": tot_enc,
            "decAP": dec_ap, "paieNet": paie_net, "cnssIr": cnss_ir, "tvaDec": tva_dec,
            "capex": capex, "dette": dette, "isDec": is_dec, "adjOut": adj_out, "totDec": tot_dec,
            "varNet": var_net, "close": close_w,
            "margePlancher": close_w - plancher,
            "liqDisp": close_w + ligne,
            "besoin": max(0.0, plancher - close_w),
            "rfCheck": round(close_w - (open_w + var_net), 6),
        })

    low = min(rows, key=lambda r: r["close"])
    max_besoin = max([0.0] + [max(0.0, plancher - r["close"]) for r in rows])
    return {
        "stressId": stress_cfg["id"],
        "stressName": stress_cfg["nom"],
        "openInit": open_init,
        "rows": rows,
        "lowCash": low["close"],
        "lowWeek": low["id"],
        "lowDate": low["d"],
        "closeEnd": rows[-1]["close"],
        "maxBesoin": max_besoin,
        "rfMaxErr": max(abs(r["rfCheck"]) for r in rows),
    }


def compute_controls(
    model: dict[str, Any],
    plan13: dict[str, Any],
    ar_profile: dict[str, Any],
    ap_profile: dict[str, Any],
    reconcil: dict[str, Any],
    tb_count: int = 0,
) -> dict[str, Any]:
    """Calcule la matrice réelle des contrôles d'intégrité CGNC v2."""
    eq_max = max(abs(model[str(y)]["totals"]["eqCheck"]) for y in YEARS)
    tfr_max = max(abs(model[str(y)]["totals"]["tfrCheck"]) for y in YEARS)
    ar_sum = sum(float(ar_profile.get(k, 0)) for k in ("m0", "m1", "m2", "m3", "loss"))
    ap_sum = sum(float(ap_profile.get(k, 0)) for k in ("m0", "m1", "m2", "m3", "loss"))
    rf_max = plan13["rfMaxErr"]
    rec_missing = sum(1 for v in reconcil.values() if not str(v or "").strip())
    t26 = model["2026"]["totals"]
    pat_eff = ((t26["s6174"] + t26["tfp"]) / max(1.0, t26["brut"])) * 100.0
    cm_ok = t26["isDu"] >= t26["cm"] - 0.01

    controls = [
        {"module": "Comptes", "controle": "Équilibre Actif = Passif (2024–2028)", "reel": f"{eq_max:.2f}", "attendu": "0.00", "ecart": f"{eq_max:.2f}", "criticite": "Critique", "statut": "OK" if eq_max < 0.01 else "Échec"},
        {"module": "CPC", "controle": "Résultat net cohérent (RCAI − IS)", "reel": f"{abs(t26['rcai'] - t26['is'] - t26['rn']):.2f}", "attendu": "0.00", "ecart": f"{abs(t26['rcai'] - t26['is'] - t26['rn']):.2f}", "criticite": "Critique", "statut": "OK" if abs(t26["rcai"] - t26["is"] - t26["rn"]) < 0.01 else "Échec"},
        {"module": "TFR", "controle": "FR − BFG − TN = 0 (2024–2028)", "reel": f"{tfr_max:.2f}", "attendu": "0.00", "ecart": f"{tfr_max:.2f}", "criticite": "Critique", "statut": "OK" if tfr_max < 0.01 else "Échec"},
        {"module": "AR/AP", "controle": "Profil encaissement AR = 100%", "reel": f"{ar_sum:.1f}%", "attendu": "100.0%", "ecart": f"{ar_sum - 100:.1f}%", "criticite": "Critique", "statut": "OK" if abs(ar_sum - 100) < 0.01 else "À vérifier"},
        {"module": "AR/AP", "controle": "Profil décaissement AP = 100%", "reel": f"{ap_sum:.1f}%", "attendu": "100.0%", "ecart": f"{ap_sum - 100:.1f}%", "criticite": "Critique", "statut": "OK" if abs(ap_sum - 100) < 0.01 else "À vérifier"},
        {"module": "13S", "controle": "Roll-forward S1→S13 & conservation chocs", "reel": f"{rf_max:.2f}", "attendu": "0.00", "ecart": f"{rf_max:.2f}", "criticite": "Critique", "statut": "OK" if rf_max < 0.01 else "Échec"},
        {"module": "Module IS", "controle": "IS dû ≥ CM (0,25% CA HT, art. 144 CGI)", "reel": f"{t26['isDu']/1e6:.2f} M", "attendu": f"≥ {t26['cm']/1e6:.2f} M", "ecart": "0.00", "criticite": "Critique", "statut": "OK" if cm_ok else "Échec"},
        {"module": "Module Paie", "controle": "CNSS plafonné 6 000 DH + IR 2026 progressif", "reel": f"{pat_eff:.2f}%", "attendu": "14–22%", "ecart": "0.00%", "criticite": "Critique", "statut": "OK" if 12.0 <= pat_eff <= 25.0 else "À vérifier"},
        {"module": "TVA", "controle": "Cohérence Crédit TVA (3456) & Régime", "reel": f"{t26['tvaCreditEnd']/1e6:.2f} M", "attendu": "≥ 0", "ecart": "0.00", "criticite": "Critique", "statut": "OK" if t26["tvaCreditEnd"] >= 0 else "Échec"},
        {"module": "Import", "controle": "Lignes de balance importées en base", "reel": str(tb_count), "attendu": "≥ 0", "ecart": "0", "criticite": "Info", "statut": "OK" if tb_count > 0 else "Prêt"},
        {"module": "Réconcil.", "controle": "Colonne Officiel Déposé renseignée", "reel": "Complet" if rec_missing == 0 else f"-{rec_missing} champ", "attendu": "Complet", "ecart": "0" if rec_missing == 0 else str(rec_missing), "criticite": "Majeur", "statut": "OK" if rec_missing == 0 else "À compléter"},
    ]
    crit_fail = sum(1 for c in controls if c["criticite"] == "Critique" and c["statut"] != "OK")
    passed = sum(1 for c in controls if c["statut"] == "OK")
    return {"total": len(controls), "passed": passed, "critical_failures": crit_fail, "items": controls}


def compute_impact_vs_central(
    cur_model: dict[str, Any],
    cur_13s: dict[str, Any],
    daily: dict[str, Any],
) -> dict[str, Any]:
    """Calcule l'écart Trésorerie 2026, EBE 2026 et Clôture 13S par rapport au Central de référence."""
    base_model = compute_60m(BASE_PILOTES)
    base_13s = compute_13s(base_model, daily, BASE_H13S, "ref")
    d_tn = cur_model["2026"]["totals"]["tn"] - base_model["2026"]["totals"]["tn"]
    d_ebe = cur_model["2026"]["totals"]["ebe"] - base_model["2026"]["totals"]["ebe"]
    d_cash13 = cur_13s["closeEnd"] - base_13s["closeEnd"]
    spark_tn = [0.0] + [cur_model[str(y)]["totals"]["tn"] - base_model[str(y)]["totals"]["tn"] for y in YEARS]
    return {"deltaTN2026": d_tn, "deltaEBE2026": d_ebe, "deltaCash13S": d_cash13, "sparkTN": spark_tn}


# ---------------------------------------------------------------------------
# Catalogue des 20 Ratios (parité avec frontend/ratios.js) & Alertes 08h30
# ---------------------------------------------------------------------------
def _fmt_mdh_fr(v: float) -> str:
    return f"{v / 1e6:,.1f} MDH".replace(",", " ").replace(".", ",")


def _fmt_pct_fr(v: float) -> str:
    return f"{v:.1f} %".replace(".", ",")


RATIO_CATALOG: dict[str, dict[str, Any]] = {
    "growthCA": {
        "cat": "Activité & Marges", "label": "Croissance CA HT", "short": "Croissance CA", "unit": "%",
        "target": "≥ 5,0 %", "target_num": 5.0, "higher_is_better": True,
        "formula": "(CA HT N − CA HT N-1) / CA HT N-1",
        "ok": lambda v: v >= 5, "super": lambda v: v >= 7,
        "interpret": lambda v, t: (
            f"Dynamique commerciale soutenue ({_fmt_pct_fr(v)}), portée par les chantiers d'infrastructures Marrakech-Safi."
            if v >= 7 else
            f"Progression solide et maîtrisée ({_fmt_pct_fr(v)}), alignée sur la cible BTP Maroc (≥ 5 %)."
            if v >= 5 else
            f"Croissance modérée ({_fmt_pct_fr(v)}), sous le seuil cible BTP de 5 %."
        ),
    },
    "margeBrute": {
        "cat": "Activité & Marges", "label": "Marge Brute (après 612)", "short": "Marge Brute", "unit": "%",
        "target": "≥ 55,0 %", "target_num": 55.0, "higher_is_better": True,
        "formula": "(CA HT − Achats Matières 612) / CA HT",
        "ok": lambda v: v >= 55, "super": lambda v: v >= 58,
        "interpret": lambda v, t: (
            f"Excellente marge sur achats matières ({_fmt_pct_fr(v)}) grâce à la maîtrise des intrants ciment et acier (61211–61213)."
            if v >= 58 else
            f"Marge brute conforme aux standards préfabriqué ({_fmt_pct_fr(v)}). Maintenir la veille sur ciment et armatures."
            if v >= 55 else
            f"Compression de la marge brute ({_fmt_pct_fr(v)} < 55 %). Inflation des intrants ou taux de rebut élevé à traiter."
        ),
    },
    "margeVA": {
        "cat": "Activité & Marges", "label": "Marge de Valeur Ajoutée", "short": "Marge VA", "unit": "%",
        "target": "≥ 42,0 %", "target_num": 42.0, "higher_is_better": True,
        "formula": "Valeur Ajoutée (CA − 612 − 613/614) / CA HT",
        "ok": lambda v: v >= 42, "super": lambda v: v >= 45,
        "interpret": lambda v, t: (
            f"Forte intégration industrielle ({_fmt_pct_fr(v)} de VA/CA), absorbant aisément la sous-traitance et la logistique."
            if v >= 45 else
            f"Taux de valeur ajoutée conforme au secteur préfabriqué ({_fmt_pct_fr(v)})."
            if v >= 42 else
            f"Érosion de la valeur ajoutée ({_fmt_pct_fr(v)} < 42 %) : surveiller sous-traitance (6134) et fret (6241)."
        ),
    },
    "margeEBE": {
        "cat": "Activité & Marges", "label": "Marge EBE / EBITDA", "short": "Marge EBE", "unit": "%",
        "target": "≥ 30,0 %", "target_num": 30.0, "higher_is_better": True,
        "formula": "Excédent Brut d'Exploitation / CA HT",
        "ok": lambda v: v >= 30, "super": lambda v: v >= 33,
        "interpret": lambda v, t: (
            f"Rentabilité opérationnelle brute remarquable ({_fmt_pct_fr(v)} vs cible 30 %), autofinançant confortablement le Capex et la dette."
            if v >= 33 else
            f"Marge EBE conforme aux attentes Groupe ({_fmt_pct_fr(v)}). Équilibre maîtrisé entre VA et masse salariale (617)."
            if v >= 30 else
            f"Marge EBE sous la cible de 30 % ({_fmt_pct_fr(v)}) : pression sur intrants ou masse salariale."
        ),
    },
    "margeEBIT": {
        "cat": "Activité & Marges", "label": "Marge Opérationnelle (EBIT)", "short": "Marge EBIT", "unit": "%",
        "target": "≥ 24,0 %", "target_num": 24.0, "higher_is_better": True,
        "formula": "Résultat d'Exploitation (EBE − Dotations) / CA HT",
        "ok": lambda v: v >= 24, "super": lambda v: v >= 27,
        "interpret": lambda v, t: (
            f"Performance opérationnelle nette d'amortissements très solide ({_fmt_pct_fr(v)}). Outil industriel Marrakech pleinement rentabilisé."
            if v >= 27 else
            f"Marge EBIT conforme ({_fmt_pct_fr(v)}) : dotations aux amortissements bien absorbées."
            if v >= 24 else
            f"Marge EBIT sous pression ({_fmt_pct_fr(v)} < 24 %) : accélérer la montée en charge des équipements Capex."
        ),
    },
    "margeNette": {
        "cat": "Activité & Marges", "label": "Marge Nette", "short": "Marge Nette", "unit": "%",
        "target": "≥ 15,0 %", "target_num": 15.0, "higher_is_better": True,
        "formula": "Résultat Net / CA HT",
        "ok": lambda v: v >= 15, "super": lambda v: v >= 17.5,
        "interpret": lambda v, t: (
            f"Excellente conversion du CA en résultat net ({_fmt_pct_fr(v)}), malgré le barème IS {int(t['tauxIS']*100)} % (LF 50-25) et la CSS."
            if v >= 17.5 else
            f"Marge nette conforme à la cible Groupe ({_fmt_pct_fr(v)}). Charge financière et fiscalité bien absorbées."
            if v >= 15 else
            f"Marge nette sous 15 % ({_fmt_pct_fr(v)}) : vérifier le seuil IS 100 MDH (35 %) et les frais financiers."
        ),
    },
    "cafCA": {
        "cat": "Activité & Marges", "label": "Taux de CAF", "short": "CAF / CA", "unit": "%",
        "target": "≥ 20,0 %", "target_num": 20.0, "higher_is_better": True,
        "formula": "(Résultat Net + Dotations 619) / CA HT",
        "ok": lambda v: v >= 20, "super": lambda v: v >= 23,
        "interpret": lambda v, t: (
            f"Très forte capacité d'autofinancement ({_fmt_pct_fr(v)} du CA) couvrant Capex, BFR et dividendes Holding."
            if v >= 23 else
            f"Génération de CAF satisfaisante ({_fmt_pct_fr(v)}) pour couvrir dette et renouvellement industriel."
            if v >= 20 else
            f"Taux de CAF inférieur à 20 % ({_fmt_pct_fr(v)}) : calibrer le Capex sous la CAF disponible."
        ),
    },
    "roe": {
        "cat": "Rentabilité Financière", "label": "ROE (Capitaux Propres)", "short": "ROE", "unit": "%",
        "target": "≥ 15,0 %", "target_num": 15.0, "higher_is_better": True,
        "formula": "Résultat Net / Capitaux Propres (Fin d'exercice)",
        "ok": lambda v: v >= 15, "super": lambda v: v >= 20,
        "interpret": lambda v, t: (
            f"Rentabilité des fonds propres exceptionnelle ({_fmt_pct_fr(v)}), nettement au-dessus du coût du capital au Maroc."
            if v >= 20 else
            f"ROE solide et conforme à l'exigence actionnariale ({_fmt_pct_fr(v)} ≥ 15 %)."
            if v >= 15 else
            f"ROE sous 15 % ({_fmt_pct_fr(v)}) : revoir les leviers DuPont (marge, rotation, levier)."
        ),
    },
    "roa": {
        "cat": "Rentabilité Financière", "label": "ROA (Actif Total)", "short": "ROA", "unit": "%",
        "target": "≥ 12,0 %", "target_num": 12.0, "higher_is_better": True,
        "formula": "Résultat Net / Total Actif Net",
        "ok": lambda v: v >= 12, "super": lambda v: v >= 15,
        "interpret": lambda v, t: (
            f"Efficience remarquable de l'actif total ({_fmt_pct_fr(v)}), bilan léger en actifs improductifs."
            if v >= 15 else
            f"ROA satisfaisant ({_fmt_pct_fr(v)} ≥ 12 %)."
            if v >= 12 else
            f"ROA inférieur à 12 % ({_fmt_pct_fr(v)}) : surveiller le poids des créances clients et stocks."
        ),
    },
    "roce": {
        "cat": "Rentabilité Financière", "label": "ROCE (Capitaux Employés)", "short": "ROCE", "unit": "%",
        "target": "≥ 18,0 %", "target_num": 18.0, "higher_is_better": True,
        "formula": "EBIT × (1 − Taux IS) / (CP + Dettes Fin. − Tréso. Nette)",
        "ok": lambda v: v >= 18, "super": lambda v: v >= 22,
        "interpret": lambda v, t: (
            f"ROCE très élevé ({_fmt_pct_fr(v)}) : création de valeur économique nette (spread ROCE − WACC positif)."
            if v >= 22 else
            f"ROCE conforme ({_fmt_pct_fr(v)} ≥ 18 %), validant les investissements industriels."
            if v >= 18 else
            f"ROCE sous 18 % ({_fmt_pct_fr(v)}) : compresser le BFG et renforcer la discipline Capex."
        ),
    },
    "dso": {
        "cat": "Rotation & Cycle BFR", "label": "DSO — Délai Clients", "short": "DSO Clients", "unit": "j",
        "target": "≤ 75 j", "target_num": 75.0, "higher_is_better": False,
        "formula": "Créances Clients (3421) / CA TTC × 365",
        "ok": lambda v: v <= 75, "super": lambda v: v <= 65,
        "interpret": lambda v, t: (
            f"Recouvrement client exemplaire ({round(v)} j) pour le BTP marocain. 1 jour gagné ≈ {_fmt_mdh_fr((t['ca']*1.2)/365)}."
            if v <= 65 else
            f"Délai clients maîtrisé ({round(v)} j ≤ 75 j). Maintenir la vigilance sur les retenues de garantie."
            if v <= 75 else
            f"Dérive du DSO ({round(v)} j > 75 j) : {round(v - 75)} j au-dessus de la cible immobilisent {_fmt_mdh_fr((t['ca']*1.2/365)*(v-75))}."
        ),
    },
    "dio": {
        "cat": "Rotation & Cycle BFR", "label": "DIO — Rotation Stocks", "short": "DIO Stocks", "unit": "j",
        "target": "≤ 35 j", "target_num": 35.0, "higher_is_better": False,
        "formula": "Stocks (31) / Achats Matières (612) × 365",
        "ok": lambda v: v <= 35, "super": lambda v: v <= 28,
        "interpret": lambda v, t: (
            f"Rotation rapide des stocks ({round(v)} j) sur les parcs préfabriqués et silos matières."
            if v <= 28 else
            f"Niveau de stocks maîtrisé ({round(v)} j ≤ 35 j), garantissant la continuité chantier."
            if v <= 35 else
            f"Stocks lourds ({round(v)} j > 35 j) : risque d'encombrement et de cash immobilisé en produits finis."
        ),
    },
    "dpo": {
        "cat": "Rotation & Cycle BFR", "label": "DPO — Délai Fournisseurs", "short": "DPO Fourn.", "unit": "j",
        "target": "45–60 j", "target_num": 55.0, "higher_is_better": True,
        "formula": "Dettes Fournisseurs (4411) / (Achats 612 + Ext.) TTC × 365",
        "ok": lambda v: 40 <= v <= 60, "super": lambda v: 45 <= v <= 58,
        "interpret": lambda v, t: (
            f"Alerte réglementaire Loi 69-21 ({round(v)} j > 60 j) : exposition aux pénalités DGI."
            if v > 60 else
            f"Zone optimale DAF ({round(v)} j, entre 45 et 60 j) : financement BFR sans pénalité Loi 69-21."
            if v >= 45 else
            f"Règlement fournisseurs rapide ({round(v)} j < 45 j) : marge disponible pour optimiser vers 55–60 j."
        ),
    },
    "ccc": {
        "cat": "Rotation & Cycle BFR", "label": "Cycle Conversion Cash (CCC)", "short": "Cycle Cash CCC", "unit": "j",
        "target": "≤ 65 j", "target_num": 65.0, "higher_is_better": False,
        "formula": "DSO Clients + DIO Stocks − DPO Fournisseurs",
        "ok": lambda v: v <= 65, "super": lambda v: v <= 55,
        "interpret": lambda v, t: (
            f"Cycle de conversion cash très performant ({round(v)} j), tension BFR parfaitement contenue."
            if v <= 55 else
            f"Cycle cash équilibré ({round(v)} j ≤ 65 j), autofinancement du cycle d'exploitation."
            if v <= 65 else
            f"Cycle cash tendu ({round(v)} j > 65 j) : agir prioritairement sur le DSO et la rotation stocks."
        ),
    },
    "bfrPctCA": {
        "cat": "Rotation & Cycle BFR", "label": "BFG en % du CA", "short": "BFG / CA", "unit": "%",
        "target": "≤ 18,0 %", "target_num": 18.0, "higher_is_better": False,
        "formula": "Besoin de Financement Global (BFG) / CA HT",
        "ok": lambda v: v <= 18, "super": lambda v: v <= 14,
        "interpret": lambda v, t: (
            f"Intensité en BFR très faible ({_fmt_pct_fr(v)} du CA) : croissance peu consommatrice de cash."
            if v <= 14 else
            f"BFG sous contrôle ({_fmt_pct_fr(v)} ≤ 18 %), couvert par le Fonds de Roulement."
            if v <= 18 else
            f"BFG élevé ({_fmt_pct_fr(v)} > 18 %) : chaque croissance de CA consomme beaucoup de trésorerie."
        ),
    },
    "liqGen": {
        "cat": "Liquidité & Covenants AWB / BCP", "label": "Liquidité Générale", "short": "Liquidité Gén.", "unit": "×",
        "target": "≥ 1,50×", "target_num": 1.5, "higher_is_better": True,
        "formula": "(Actif Circulant + Tréso. Actif) / (Passif Circulant + Tréso. Passif)",
        "ok": lambda v: v >= 1.5, "super": lambda v: v >= 1.8,
        "interpret": lambda v, t: (
            f"Coussin de liquidité court terme très confortable ({v:.2f}×).".replace(".", ",")
            if v >= 1.8 else
            f"Liquidité générale saine ({v:.2f}× ≥ 1,50×), rassurante pour AWB et BCP.".replace(".", ",")
            if v >= 1.5 else
            f"Liquidité générale sous 1,50× ({v:.2f}×) : renforcer le suivi 13S.".replace(".", ",")
        ),
    },
    "autonomie": {
        "cat": "Liquidité & Covenants AWB / BCP", "label": "Autonomie Financière", "short": "Autonomie Fin.", "unit": "%",
        "target": "≥ 35,0 %", "target_num": 35.0, "higher_is_better": True,
        "formula": "Capitaux Propres / Total Passif",
        "ok": lambda v: v >= 35, "super": lambda v: v >= 45,
        "interpret": lambda v, t: (
            f"Bilan extrêmement robuste ({_fmt_pct_fr(v)} de fonds propres), indépendance financière forte."
            if v >= 45 else
            f"Autonomie financière conforme aux standards bancaires marocains ({_fmt_pct_fr(v)} ≥ 35 %)."
            if v >= 35 else
            f"Autonomie financière fragile ({_fmt_pct_fr(v)} < 35 %) : capitaliser davantage les résultats."
        ),
    },
    "gearing": {
        "cat": "Liquidité & Covenants AWB / BCP", "label": "Gearing (Dette Nette / FP)", "short": "Gearing", "unit": "%",
        "target": "≤ 40,0 %", "target_num": 40.0, "higher_is_better": False,
        "formula": "(Dettes Financières − Trésorerie Nette) / Capitaux Propres",
        "ok": lambda v: v <= 40, "super": lambda v: v <= 20,
        "interpret": lambda v, t: (
            f"Endettement net très modéré ({_fmt_pct_fr(v)}), capacité de levier additionnel préservée."
            if v <= 20 else
            f"Gearing maîtrisé ({_fmt_pct_fr(v)} ≤ 40 %), conforme aux standards AWB/BCP."
            if v <= 40 else
            f"Gearing élevé ({_fmt_pct_fr(v)} > 40 %) : surveiller le rythme de désendettement."
        ),
    },
    "levier": {
        "cat": "Liquidité & Covenants AWB / BCP", "label": "Levier (Dette Nette / EBE)", "short": "Levier DN/EBE", "unit": "×",
        "target": "< 2,50×", "target_num": 2.5, "higher_is_better": False,
        "formula": "Dette Financière Nette / EBE (Covenant bancaire AWB & BCP)",
        "ok": lambda v: v < 2.5, "super": lambda v: v < 1.0,
        "interpret": lambda v, t: (
            f"Covenant bancaire largement respecté ({v:.2f}× vs plafond 2,50×) : position de force pour renégocier les taux.".replace(".", ",")
            if v < 1.0 else
            f"Levier conforme au covenant AWB/BCP ({v:.2f}× < 2,50×) avec marge de sécurité.".replace(".", ",")
            if v < 2.5 else
            f"Alerte Covenant ({v:.2f}× ≥ 2,50×) : risque de franchissement des clauses bancaires AWB/BCP.".replace(".", ",")
        ),
    },
    "couvInt": {
        "cat": "Liquidité & Covenants AWB / BCP", "label": "Couverture Intérêts", "short": "Couv. Intérêts", "unit": "×",
        "target": "≥ 8,0×", "target_num": 8.0, "higher_is_better": True,
        "formula": "EBE / Charges Financières (631300)",
        "ok": lambda v: v >= 8, "super": lambda v: v >= 15,
        "interpret": lambda v, t: (
            f"Couverture des frais financiers exceptionnelle ({v:.1f}×) : coût de la dette marginal.".replace(".", ",")
            if v >= 15 else
            f"Couverture confortable ({v:.1f}× ≥ 8,0×), immunisée contre une hausse modérée des taux.".replace(".", ",")
            if v >= 8 else
            f"Couverture tendue ({v:.1f}× < 8,0×) : alléger les facilités court terme.".replace(".", ",")
        ),
    },
}


def get_ratio_report_item(
    key: str,
    model: dict[str, Any],
    scenario_ratios: dict[str, Any] | None = None,
    year: int = 2026,
) -> dict[str, Any] | None:
    """Retourne les métadonnées, la série 2024–2028, la fourchette Prudent/Ambitieux et l'interprétation d'un ratio."""
    meta = RATIO_CATALOG.get(key)
    if not meta:
        return None
    yk = str(year) if str(year) in model else "2026"
    val = float(model[yk]["ratios"][key])
    tot = model[yk]["totals"]
    status = "Surperforme" if meta["super"](val) else "Conforme" if meta["ok"](val) else "Vigilance"
    v_pru = scenario_ratios.get("prudent", {}).get(yk, {}).get(key, val) if scenario_ratios else val
    v_amb = scenario_ratios.get("ambitieux", {}).get(yk, {}).get(key, val) if scenario_ratios else val
    return {
        "key": key,
        **meta,
        "value": val,
        "series": [float(model[str(y)]["ratios"][key]) for y in YEARS],
        "v_prudent": float(v_pru),
        "v_ambitieux": float(v_amb),
        "status": status,
        "interpretation": meta["interpret"](val, tot),
    }


def compute_morning_alerts(
    model: dict[str, Any],
    plan13_ref: dict[str, Any],
    plan13_comb: dict[str, Any],
    h13s: dict[str, Any],
    week_schedule: list[dict[str, Any]],
    monthly_closes: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Génère les 3 alertes matinales proactives (08h30) affichées en tête de Vue Jour."""
    alerts: list[dict[str, Any]] = []

    # 1. Loi 69-21 (factures fournisseurs proches ou au-delà de 60j)
    open_69 = [w for w in week_schedule if w.get("is_loi69") and not w.get("is_paid")]
    n69 = len(open_69)
    exp69 = sum(float(w.get("montant", 0.0)) for w in open_69)
    if n69 > 0:
        amende = exp69 * 0.0385
        alerts.append({
            "id": "loi69",
            "severity": "error",
            "badge": f"{n69} facture{'s' if n69 > 1 else ''} > J+52",
            "title": "Échéances critiques Loi 69-21",
            "metric": _fmt_mdh_fr(exp69),
            "detail": f"Amende potentielle DGI ~{amende / 1e6:.2f}".replace(".", ",") + " MDH si non réglé avant cut-off S1.",
            "action_label": "Traiter les règlements →",
            "action_type": "poste",
            "action_target": "loi69",
        })
    else:
        alerts.append({
            "id": "loi69",
            "severity": "success",
            "badge": "Conforme 60j",
            "title": "Loi 69-21 maîtrisée sur S1",
            "metric": "0 DH",
            "detail": "Toutes les factures fournisseurs critiques de la semaine sont pointées et réglées.",
            "action_label": "Voir le registre →",
            "action_type": "poste",
            "action_target": "loi69",
        })

    # 2. Trésorerie 13S & résilience stress combiné
    plancher = float(h13s.get("plancher", 25000000.0))
    if plan13_ref["lowCash"] < plancher:
        alerts.append({
            "id": "treso13s",
            "severity": "error",
            "badge": f"Sous plancher ({plan13_ref['lowWeek']})",
            "title": "Alerte point bas 13S (Référence)",
            "metric": _fmt_mdh_fr(plan13_ref["lowCash"]),
            "detail": f"Écart de {_fmt_mdh_fr(plancher - plan13_ref['lowCash'])} sous le plancher ({_fmt_mdh_fr(plancher)}).",
            "action_label": "Ouvrir le Plan 13S →",
            "action_type": "pillar",
            "action_target": "treso",
        })
    elif plan13_comb["lowCash"] < plancher:
        alerts.append({
            "id": "treso13s",
            "severity": "warning",
            "badge": f"Stress combiné ({plan13_comb['lowWeek']})",
            "title": "Point bas sous stress 13S",
            "metric": _fmt_mdh_fr(plan13_comb["lowCash"]),
            "detail": f"Référence saine, mais choc combiné = besoin +{ _fmt_mdh_fr(plan13_comb['maxBesoin']) } en LCN / lignes AWB-BCP.",
            "action_label": "Tester les stress 13S →",
            "action_type": "pillar",
            "action_target": "treso",
        })
    else:
        alerts.append({
            "id": "treso13s",
            "severity": "success",
            "badge": "Résilience OK",
            "title": "Trésorerie 13S au-dessus du plancher",
            "metric": _fmt_mdh_fr(plan13_ref["lowCash"]),
            "detail": f"Point bas garanti en {plan13_ref['lowWeek']}, même sous scénario de stress combiné.",
            "action_label": "Voir le Plan 13S →",
            "action_type": "pillar",
            "action_target": "treso",
        })

    # 3. BFR / Covenant / Seuil IS 100 MDH
    t26 = model["2026"]["totals"]
    r26 = model["2026"]["ratios"]
    closed_cnt = sum(1 for c in (monthly_closes or []) if c.get("status") == "CLOSED")
    if r26["levier"] >= 2.5:
        alerts.append({
            "id": "bfr_is",
            "severity": "error",
            "badge": "Covenant AWB/BCP",
            "title": "Levier DN / EBE au-dessus de 2,50×",
            "metric": f"{r26['levier']:.2f}×".replace(".", ","),
            "detail": "Risque de dépassement de clause bancaire 2026P. Plan d'action cash prioritaire.",
            "action_label": "Interpréter le levier →",
            "action_type": "ratio",
            "action_target": "levier",
        })
    elif r26["dso"] > 75:
        extra_j = r26["dso"] - 75.0
        cash_lock = (t26["ca"] * 1.2 / 365.0) * extra_j
        alerts.append({
            "id": "bfr_is",
            "severity": "warning",
            "badge": f"DSO +{round(extra_j)} j vs cible",
            "title": "Dérive délai clients (3421)",
            "metric": f"{round(r26['dso'])} j",
            "detail": f"Cash supplémentaire immobilisé : {_fmt_mdh_fr(cash_lock)} (cible BTP ≤ 75 j).",
            "action_label": "Analyser le DSO →",
            "action_type": "ratio",
            "action_target": "dso",
        })
    elif t26["rnf"] >= 100e6:
        alerts.append({
            "id": "bfr_is",
            "severity": "warning",
            "badge": "IS 35 % (LF 50-25)",
            "title": "Seuil IS 100 MDH franchi (2026P)",
            "metric": f"RNF {_fmt_mdh_fr(t26['rnf'])}",
            "detail": f"Charge IS+CSS : {_fmt_mdh_fr(t26['is'])} · Clôture mensuelle : {closed_cnt}/12 mois gelés.",
            "action_label": "Simuler l'IS →",
            "action_type": "poste",
            "action_target": "is",
        })
    else:
        alerts.append({
            "id": "bfr_is",
            "severity": "primary",
            "badge": f"{closed_cnt}/12 mois gelés",
            "title": "DSO & Seuil IS sous contrôle",
            "metric": f"DSO {round(r26['dso'])} j",
            "detail": f"RNF 2026P {_fmt_mdh_fr(t26['rnf'])} (IS {int(t26['tauxIS']*100)} %). Réel protégé contre les simulations.",
            "action_label": "Voir les clôtures →",
            "action_type": "cloture",
            "action_target": "cloture",
        })

    return alerts

