"""Modules métier BTP / Béton Préfabriqué (Sprint C — Menara Préfa Global) :
- Marchés BTP, Retenues de Garantie (CGNC 3423) & Cautions (ETIC B9)
- Portefeuille LCN / Effets de Commerce & Impayés (calculateur d'agios)
- Registre Immobilisations & Amortissements (ETIC B2 / B2 bis)
- Tableaux ETIC dynamiques (B2, B5, B6, B9, B14, C5)
- Exports XML SIMPL-TVA & Loi 69-21 (DGI Maroc)
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import date
from typing import Any


def seed_sprint_c_if_empty(conn: Any, ts: str) -> None:
    """Pré-remplit les tables Sprint C (BTP, LCN, Immobilisations) si vides."""
    if conn.execute("SELECT COUNT(*) FROM btp_contracts").fetchone()[0] == 0:
        conn.executemany(
            """
            INSERT INTO btp_contracts(
                code_marche, client, projet, montant_ht, avancement_pct,
                retenue_pct, retenue_mad, caution_type, caution_mad,
                date_reception_def, statut, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            [
                ("MP-2026-01", "SGTM Maroc", "Plateforme Logistique Haouz — Poutrelles & Dalles", 84_000_000.0, 72.0, 10.0, 6_048_000.0, "Caution Définitive AWB", 4_200_000.0, "2027-03-31", "EN_COURS", ts),
                ("MP-2026-02", "TGCC", "Résidences Marrakech Palmeraie — Prédalles & Hourdis", 62_500_000.0, 88.0, 10.0, 5_500_000.0, "Caution Retenue BCP", 3_125_000.0, "2026-11-30", "RECEPTION_PROVISOIRE", ts),
                ("MP-2026-03", "Jet Contractors", "Extension Aéroport Menara — BPE & Bordures", 48_000_000.0, 65.0, 10.0, 3_120_000.0, "Caution Définitive AWB", 2_400_000.0, "2027-06-30", "EN_COURS", ts),
                ("MP-2025-14", "Somagec Sud", "Aménagement Route Ourika — Pavés & Caniveaux", 36_000_000.0, 100.0, 10.0, 3_600_000.0, "Caution Retenue AWB", 1_800_000.0, "2026-09-15", "RECEPTION_PROVISOIRE", ts),
                ("MP-2025-09", "Autoroutes du Maroc", "Ouvrages Hydrauliques A3 — Buses Armées", 54_000_000.0, 100.0, 10.0, 0.0, "Mainlevée obtenue", 0.0, "2026-02-28", "MAINLEVEE", ts),
            ],
        )

    if conn.execute("SELECT COUNT(*) FROM lcn_portfolio").fetchone()[0] == 0:
        conn.executemany(
            """
            INSERT INTO lcn_portfolio(
                ref_effet, tireur, banque, montant_mad, echeance,
                taux_escompte_pct, jours_escompte, agios_mad, statut, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            [
                ("LCN-AWB-2601", "SGTM Maroc", "AWB", 4_850_000.0, "2026-07-31", 5.25, 45, round(4_850_000.0 * 0.0525 * 45 / 360.0, 2), "ESCOMPTE", ts),
                ("LCN-BCP-2602", "TGCC", "BCP", 3_600_000.0, "2026-08-15", 5.45, 60, round(3_600_000.0 * 0.0545 * 60 / 360.0, 2), "EN_PORTEFEUILLE", ts),
                ("LCN-AWB-2603", "Jet Contractors", "AWB", 2_950_000.0, "2026-08-30", 5.25, 75, round(2_950_000.0 * 0.0525 * 75 / 360.0, 2), "EN_PORTEFEUILLE", ts),
                ("LCN-BCP-2604", "Al Omrane Marrakech", "BCP", 2_180_000.0, "2026-06-30", 5.45, 15, round(2_180_000.0 * 0.0545 * 15 / 360.0, 2), "ENCAISSE", ts),
                ("LCN-AWB-2605", "Sotravo Sud SARL", "AWB", 1_420_000.0, "2026-05-30", 5.25, 30, round(1_420_000.0 * 0.0525 * 30 / 360.0, 2), "IMPAYE", ts),
            ],
        )

    if conn.execute("SELECT COUNT(*) FROM fixed_assets").fetchone()[0] == 0:
        conn.executemany(
            """
            INSERT INTO fixed_assets(
                code_cgnc, designation, categorie, valeur_brute,
                date_acquisition, duree_ans, cumul_amort, dea_annuelle, vna, updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            [
                ("2331", "Centrale à Béton BPE — Sidi Ghanem", "Installations techniques", 92_000_000.0, "2021-01-15", 15, 30_666_667.0, 6_133_333.0, 61_333_333.0, ts),
                ("2332", "Bancs de Précontrainte Poutrelles (6 pistes)", "Matériel & outillage", 74_000_000.0, "2022-03-01", 10, 29_600_000.0, 7_400_000.0, 44_400_000.0, ts),
                ("2332", "Moules Vibrants Bordures / Pavés / Agglos", "Matériel & outillage", 46_000_000.0, "2023-06-01", 5, 27_600_000.0, 9_200_000.0, 18_400_000.0, ts),
                ("2340", "Flotte Toupies Béton & Camions Grues (24 unités)", "Matériel de transport", 68_000_000.0, "2022-09-01", 8, 29_750_000.0, 8_500_000.0, 38_250_000.0, ts),
                ("2321", "Bâtiments Usine & Ponts Roulants 20T", "Constructions", 112_000_000.0, "2019-01-01", 25, 31_360_000.0, 4_480_000.0, 80_640_000.0, ts),
            ],
        )


def compute_btp_summary(contracts: list[dict[str, Any]]) -> dict[str, Any]:
    total_marches = sum(float(c.get("montant_ht", 0.0)) for c in contracts)
    total_retenues = sum(float(c.get("retenue_mad", 0.0)) for c in contracts if c.get("statut") != "MAINLEVEE")
    total_cautions = sum(float(c.get("caution_mad", 0.0)) for c in contracts if c.get("statut") != "MAINLEVEE")
    actifs = sum(1 for c in contracts if c.get("statut") != "MAINLEVEE")
    recep_prov = sum(1 for c in contracts if c.get("statut") == "RECEPTION_PROVISOIRE")
    return {
        "count": len(contracts),
        "active_count": actifs,
        "reception_provisoire_count": recep_prov,
        "total_marches_ht": round(total_marches, 2),
        "total_retenues_3423": round(total_retenues, 2),
        "total_cautions_b9": round(total_cautions, 2),
    }


def compute_lcn_summary(lcns: list[dict[str, Any]]) -> dict[str, Any]:
    en_port = sum(float(x.get("montant_mad", 0.0)) for x in lcns if x.get("statut") == "EN_PORTEFEUILLE")
    escompte = sum(float(x.get("montant_mad", 0.0)) for x in lcns if x.get("statut") == "ESCOMPTE")
    encaisse = sum(float(x.get("montant_mad", 0.0)) for x in lcns if x.get("statut") == "ENCAISSE")
    impaye = sum(float(x.get("montant_mad", 0.0)) for x in lcns if x.get("statut") == "IMPAYE")
    agios = sum(float(x.get("agios_mad", 0.0)) for x in lcns if x.get("statut") in ("EN_PORTEFEUILLE", "ESCOMPTE"))
    return {
        "count": len(lcns),
        "en_portefeuille_mad": round(en_port, 2),
        "escompte_mad": round(escompte, 2),
        "encaisse_mad": round(encaisse, 2),
        "impaye_mad": round(impaye, 2),
        "impaye_count": sum(1 for x in lcns if x.get("statut") == "IMPAYE"),
        "agios_estimes_mad": round(agios, 2),
    }


def compute_assets_summary(assets: list[dict[str, Any]]) -> dict[str, Any]:
    brut = sum(float(a.get("valeur_brute", 0.0)) for a in assets)
    cumul = sum(float(a.get("cumul_amort", 0.0)) for a in assets)
    dea = sum(float(a.get("dea_annuelle", 0.0)) for a in assets)
    vna = sum(float(a.get("vna", 0.0)) for a in assets)
    return {
        "count": len(assets),
        "valeur_brute_totale": round(brut, 2),
        "cumul_amort_total": round(cumul, 2),
        "dea_annuelle_totale": round(dea, 2),
        "vna_totale": round(vna, 2),
        "taux_usure_pct": round((cumul / max(1.0, brut)) * 100.0, 1),
    }


def compute_dynamic_etic(
    model_2026: dict[str, Any],
    contracts: list[dict[str, Any]],
    assets: list[dict[str, Any]],
    bank_facilities: list[dict[str, Any]],
    pilotes: dict[str, Any],
) -> dict[str, Any]:
    """Construit les vrais tableaux ETIC CGNC dynamiques (B2, B5, B6, B9, B14, C5)."""
    t26 = model_2026["totals"]
    a_sum = compute_assets_summary(assets)
    btp_sum = compute_btp_summary(contracts)

    b2_rows = [
        {
            "code": a["code_cgnc"],
            "rubrique": a["designation"],
            "brut": a["valeur_brute"],
            "amort": a["cumul_amort"],
            "dea": a["dea_annuelle"],
            "vna": a["vna"],
        }
        for a in assets
    ]

    clients_net = max(0.0, t26["clients"] - btp_sum["total_retenues_3423"])
    b5_rows = [
        {"code": "3421", "rubrique": "Clients ordinaires & BTP (facturés)", "total": round(clients_net, 2), "moins_1_an": round(clients_net * 0.92, 2), "plus_1_an": round(clients_net * 0.08, 2)},
        {"code": "3423", "rubrique": "Clients — Retenues de garantie BTP", "total": btp_sum["total_retenues_3423"], "moins_1_an": round(btp_sum["total_retenues_3423"] * 0.45, 2), "plus_1_an": round(btp_sum["total_retenues_3423"] * 0.55, 2)},
        {"code": "3456", "rubrique": "État — Crédit de TVA reportable", "total": round(t26.get("tvaCreditEnd", 0.0), 2), "moins_1_an": round(t26.get("tvaCreditEnd", 0.0), 2), "plus_1_an": 0.0},
    ]

    b6_rows = [
        {"code": "1481", "rubrique": "Emprunts auprès des établissements de crédit", "total": round(t26["dettesFin"], 2), "moins_1_an": round(t26["remb"], 2), "plus_1_an": round(max(0.0, t26["dettesFin"] - t26["remb"]), 2)},
        {"code": "4411", "rubrique": "Fournisseurs & comptes rattachés", "total": round(t26["fourn"], 2), "moins_1_an": round(t26["fourn"], 2), "plus_1_an": 0.0},
        {"code": "444/445", "rubrique": "Dettes sociales (CNSS) & fiscales (TVA, IS, IR)", "total": round(t26["dettesFisc"], 2), "moins_1_an": round(t26["dettesFisc"], 2), "plus_1_an": 0.0},
    ]

    b9_rows = [
        {
            "nature": f"Cautions bancaires — {b['bank_name']} ({b['bank_code']})",
            "montant": float(b.get("cautions", 0.0)),
            "reference": f"Ligne {b.get('cgnc_code', '514100')} · Taux {b.get('rate_pct', 5.4)} %",
        }
        for b in bank_facilities
    ]
    b9_rows.append({
        "nature": "Total Cautions Marchés BTP suivis (détail chantiers)",
        "montant": btp_sum["total_cautions_b9"],
        "reference": f"{btp_sum['active_count']} marchés actifs",
    })

    b14_rows = [
        {"rubrique": "Résultat net comptable avant impôt (RCAI)", "montant": round(t26["rcai"], 2)},
        {"rubrique": "(+) Réintégrations fiscales (amendes, plafonds, etc.)", "montant": round(t26["reint"], 2)},
        {"rubrique": "(−) Déductions fiscales", "montant": round(-t26["ded"], 2)},
        {"rubrique": "Résultat Net Fiscal (RNF)", "montant": round(t26["rnf"], 2)},
        {"rubrique": f"IS calculé ({round(t26['tauxIS'] * 100)} % — seuil 100 MDH LF 50-25)", "montant": round(t26["isCalc"], 2)},
        {"rubrique": "Cotisation Minimale (0,25 % CA HT, art. 144 CGI)", "montant": round(t26["cm"], 2)},
        {"rubrique": "IS dû + CSS (Compte 670000)", "montant": round(t26["is"], 2)},
    ]

    fte_p = int(round(float(pilotes.get("fteProd", 340))))
    fte_a = int(round(float(pilotes.get("fteAdmin", 72))))
    c5_rows = [
        {"categorie": "Personnel de Production (Usines Préfa & BPE)", "effectif": fte_p, "masse_brut": round(t26["s6171"], 2)},
        {"categorie": "Encadrement, Administratif & Commercial", "effectif": fte_a, "masse_brut": round(t26["s6172"], 2)},
        {"categorie": "Total Menara Préfa Global", "effectif": fte_p + fte_a, "masse_brut": round(t26["brut"], 2)},
    ]

    return {
        "B2": {"titre": "B2 / B2 bis — Tableau des Immobilisations & Amortissements", "rows": b2_rows, "totals": a_sum},
        "B5": {"titre": "B5 — État des Créances (incl. Retenues de Garantie 3423)", "rows": b5_rows},
        "B6": {"titre": "B6 — État des Dettes", "rows": b6_rows},
        "B9": {"titre": "B9 — Engagements Financiers & Cautions BTP", "rows": b9_rows},
        "B14": {"titre": "B14 — Détermination du Résultat Net Fiscal (IS)", "rows": b14_rows},
        "C5": {"titre": "C5 — Datation, Effectifs & Masse Salariale", "rows": c5_rows},
    }


def build_simpl_tva_xml(ws: dict[str, Any], year: int = 2026) -> bytes:
    """Génère un fichier XML structuré compatible télédéclaration SIMPL-TVA (DGI Maroc)."""
    root = ET.Element("DeclarationTVA", attrib={"exercice": str(year), "norme": "SIMPL-TVA-DGI"})
    id_el = ET.SubElement(root, "IdentifiantFiscal")
    ET.SubElement(id_el, "RaisonSociale").text = "MENARA PREFA GLOBAL SA"
    ET.SubElement(id_el, "Ville").text = "MARRAKECH"
    ET.SubElement(id_el, "Regime").text = str(ws["active_scenario"]["pilotes"].get("tvaRegime", "Encaissement"))
    ET.SubElement(id_el, "DateGeneration").text = date.today().isoformat()

    periodes = ET.SubElement(root, "PeriodesMensuelles")
    m26 = ws["model"][str(year)]["months"]
    recu_tva = ws.get("recu", {}).get("tva", [None] * 12)
    for idx, m in enumerate(m26):
        p_el = ET.SubElement(periodes, "Periode", attrib={"mois": f"{idx + 1:02d}"})
        ET.SubElement(p_el, "ChiffreAffairesHT").text = f"{m['ca']:.2f}"
        ET.SubElement(p_el, "TVACollectee").text = f"{m['tvaColl']:.2f}"
        ET.SubElement(p_el, "TVADeductibleCharges").text = f"{m['tvaDedCh']:.2f}"
        ET.SubElement(p_el, "TVADeductibleImmos").text = f"{m['tvaDedIm']:.2f}"
        ET.SubElement(p_el, "CreditTVAReporte").text = f"{m.get('tvaCreditIn', 0.0):.2f}"
        ET.SubElement(p_el, "TVADue").text = f"{m['tvaNette']:.2f}"
        if idx < len(recu_tva) and recu_tva[idx] is not None:
            ET.SubElement(p_el, "MontantRecuSIMPL").text = f"{float(recu_tva[idx]):.2f}"

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def build_loi6921_xml(ws: dict[str, Any]) -> bytes:
    """Génère un fichier XML structuré de déclaration Délais de Paiement (Loi 69-21 — DGI Maroc)."""
    root = ET.Element("DeclarationDelaisPaiement", attrib={"loi": "69-21", "exercice": "2026"})
    ent = ET.SubElement(root, "Entreprise")
    ET.SubElement(ent, "RaisonSociale").text = "MENARA PREFA GLOBAL SA"
    ET.SubElement(ent, "DateGeneration").text = date.today().isoformat()

    factures = ET.SubElement(root, "FacturesEnRetard")
    for w in ws.get("week_schedule", []):
        if w.get("is_loi69") and not w.get("is_paid"):
            f_el = ET.SubElement(factures, "Facture")
            ET.SubElement(f_el, "Fournisseur").text = str(w.get("tiers", ""))
            ET.SubElement(f_el, "Nature").text = str(w.get("nature", ""))
            ET.SubElement(f_el, "DateEcheance").text = str(w.get("due_date", ""))
            ET.SubElement(f_el, "Anciennete").text = str(w.get("anciennete", ""))
            ET.SubElement(f_el, "MontantTTC").text = f"{abs(float(w.get('montant', 0.0))):.2f}"

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)
