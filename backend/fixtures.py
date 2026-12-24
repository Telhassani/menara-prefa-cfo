"""Kit de données de test réalistes CGNC Maroc (Menara Préfa Global) pour l'assistant d'import guidé."""
from __future__ import annotations

from typing import Any

# Lignes de balance structurées : (compte, libellé, débit, crédit)
# L'équilibre Débit == Crédit est garanti automatiquement via le compte de report/résultat.
def _build_balance_csv(rows: list[tuple[str, str, float, float]], balance_diff_to_add: float = 0.0) -> bytes:
    total_deb = sum(r[2] for r in rows)
    total_crd = sum(r[3] for r in rows)
    gap = round(total_deb - total_crd, 2)

    final_rows = list(rows)
    if abs(gap) > 0.005:
        # Ajuster via 1181 (Résultat net en instance d'affectation / équilibrage ouverture)
        if gap > 0:
            final_rows.append(("1191", "Résultat net de l'exercice (créditeur)", 0.0, gap))
        else:
            final_rows.append(("1199", "Résultat net de l'exercice (débiteur)", abs(gap), 0.0))

    if abs(balance_diff_to_add) > 0.005:
        # Anomalie volontaire Débit > Crédit pour tester le contrôle bloquant
        final_rows.append(("6585", "Écart technique non lettré (test anomalie)", balance_diff_to_add, 0.0))

    def fmt(val: float) -> str:
        return f"{val:.2f}".replace(".", ",")

    lines = ["Compte;Libellé;Débit;Crédit"]
    for acc, lbl, deb, crd in final_rows:
        lines.append(f"{acc};{lbl};{fmt(deb)};{fmt(crd)}")
    return ("\ufeff" + "\n".join(lines) + "\n").encode("utf-8")


_ROWS_2025: list[tuple[str, str, float, float]] = [
    # Classe 1 — Financement permanent
    ("1111", "Capital social Menara Préfa Global", 0.0, 120_000_000.0),
    ("1140", "Réserve légale", 0.0, 12_000_000.0),
    ("1152", "Réserves facultatives", 0.0, 68_500_000.0),
    ("1161", "Report à nouveau créditeur", 0.0, 24_300_000.0),
    ("1481", "Emprunts auprès des établissements de crédit (AWB/BCP)", 0.0, 94_000_000.0),
    ("1511", "Provisions pour litiges chantiers", 0.0, 4_200_000.0),
    # Classe 2 — Actif immobilisé
    ("2230", "Fonds commercial / logiciels ERP préfa", 8_400_000.0, 0.0),
    ("2310", "Terrains industriels Marrakech (Sidi Ghanem / Tamansourt)", 46_000_000.0, 0.0),
    ("2321", "Bâtiments usines & centrales à béton", 92_500_000.0, 0.0),
    ("2332", "Matériel et outillage industriel (moules & ponts roulants)", 188_400_000.0, 0.0),
    ("2340", "Matériel de transport (toupies & semi-remorques)", 42_600_000.0, 0.0),
    ("2351", "Mobilier, matériel informatique et laboratoire", 9_800_000.0, 0.0),
    ("2832", "Amortissements des constructions", 0.0, 28_600_000.0),
    ("2833", "Amortissements matériel et outillage", 0.0, 94_200_000.0),
    ("2834", "Amortissements matériel de transport", 0.0, 22_900_000.0),
    # Classe 3 — Actif circulant (hors trésorerie)
    ("3111", "Stocks ciment, granulats et adjuvants", 34_800_000.0, 0.0),
    ("3121", "Stocks aciers et armatures préfa", 22_400_000.0, 0.0),
    ("3151", "Stocks produits finis (poutrelles, hourdis, bordures)", 48_900_000.0, 0.0),
    ("3421", "Clients ordinaires BTP & promoteurs", 142_600_000.0, 0.0),
    ("3423", "Clients — retenues de garantie BTP", 18_400_000.0, 0.0),
    ("3425", "Clients — effets à recevoir (LCN)", 29_500_000.0, 0.0),
    ("34552", "État — TVA récupérable sur charges", 11_200_000.0, 0.0),
    ("345600", "TVA récupérable immobilisations (code ERP interne)", 4_850_000.0, 0.0),
    ("3491", "Charges constatées d'avance", 3_150_000.0, 0.0),
    # Classe 4 — Passif circulant (hors trésorerie)
    ("4411", "Fournisseurs ciments, aciers et agrégats", 0.0, 96_800_000.0),
    ("4415", "Fournisseurs — effets à payer", 0.0, 14_200_000.0),
    ("441800", "Fournisseurs factures non parvenues (code ERP interne)", 0.0, 7_600_000.0),
    ("4432", "Rémunérations dues au personnel", 0.0, 4_100_000.0),
    ("4441", "Caisse Nationale de Sécurité Sociale (CNSS)", 0.0, 2_850_000.0),
    ("4452", "État — Impôt sur les sociétés & IR retenu", 0.0, 6_900_000.0),
    ("4455", "État — TVA facturée", 0.0, 19_400_000.0),
    # Classe 5 — Trésorerie
    ("5141", "Attijariwafa Bank — Compte courant Marrakech", 31_400_000.0, 0.0),
    ("5142", "Banque Centrale Populaire (BCP) — Compte courant", 22_800_000.0, 0.0),
    ("5161", "Caisse centrale usine Marrakech", 380_000.0, 0.0),
    # Classe 6 — Charges (Total 612 = 222 700 000 DH)
    ("61211", "Achats de matières premières — Ciment", 118_500_000.0, 0.0),
    ("61212", "Achats de matières premières — Acier & armatures", 64_200_000.0, 0.0),
    ("61213", "Achats de matières premières — Granulats & sable", 31_400_000.0, 0.0),
    ("612900", "Achats non stockés / adjuvants spéciaux (code ERP)", 8_600_000.0, 0.0),
    ("6131", "Locations d'engins et matériel de chantier", 19_800_000.0, 0.0),
    ("6133", "Entretien et réparations usines", 14_200_000.0, 0.0),
    ("6134", "Primes d'assurance flotte & RC décennale", 6_500_000.0, 0.0),
    ("6142", "Transports sur ventes et fret chantiers", 38_400_000.0, 0.0),
    ("6167", "Impôts, taxes et droits assimilés", 5_100_000.0, 0.0),
    ("6171", "Rémunérations du personnel", 72_600_000.0, 0.0),
    ("6174", "Charges sociales (CNSS, AMO, retraite)", 16_400_000.0, 0.0),
    ("6193", "Dotations d'exploitation aux amortissements", 29_500_000.0, 0.0),
    ("6311", "Intérêts des emprunts et dettes", 5_600_000.0, 0.0),
    ("6701", "Impôts sur les bénéfices (IS exercice)", 29_800_000.0, 0.0),
    # Classe 7 — Produits (Total CA = 651 200 000 DH)
    ("71211", "Ventes préfabriqués structure (poutrelles/dalles)", 0.0, 392_400_000.0),
    ("71212", "Ventes assainissement & voirie (buses/bordures)", 0.0, 178_300_000.0),
    ("71213", "Ventes béton prêt à l'emploi (BPE) & services", 0.0, 80_500_000.0),
    ("7132", "Variation de stocks de produits finis", 0.0, 6_400_000.0),
    ("7381", "Intérêts et produits assimilés (placements DAT)", 0.0, 1_850_000.0),
]

_ROWS_2024: list[tuple[str, str, float, float]] = [
    ("1111", "Capital social Menara Préfa Global", 0.0, 120_000_000.0),
    ("1140", "Réserve légale", 0.0, 12_000_000.0),
    ("1152", "Réserves facultatives", 0.0, 56_000_000.0),
    ("1161", "Report à nouveau créditeur", 0.0, 18_400_000.0),
    ("1481", "Emprunts établissements de crédit (AWB/BCP)", 0.0, 108_000_000.0),
    ("1511", "Provisions pour litiges chantiers", 0.0, 3_600_000.0),
    ("2230", "Fonds commercial / logiciels ERP préfa", 7_900_000.0, 0.0),
    ("2310", "Terrains industriels Marrakech", 46_000_000.0, 0.0),
    ("2321", "Bâtiments usines & centrales à béton", 90_000_000.0, 0.0),
    ("2332", "Matériel et outillage industriel", 174_000_000.0, 0.0),
    ("2340", "Matériel de transport", 39_800_000.0, 0.0),
    ("2351", "Mobilier et matériel informatique", 8_900_000.0, 0.0),
    ("2832", "Amortissements des constructions", 0.0, 24_200_000.0),
    ("2833", "Amortissements matériel et outillage", 0.0, 76_400_000.0),
    ("2834", "Amortissements matériel de transport", 0.0, 18_700_000.0),
    ("3111", "Stocks ciment, granulats et adjuvants", 31_200_000.0, 0.0),
    ("3121", "Stocks aciers et armatures préfa", 19_800_000.0, 0.0),
    ("3151", "Stocks produits finis préfa", 42_500_000.0, 0.0),
    ("3421", "Clients ordinaires BTP & promoteurs", 131_400_000.0, 0.0),
    ("3423", "Clients — retenues de garantie BTP", 16_900_000.0, 0.0),
    ("3425", "Clients — effets à recevoir (LCN)", 25_600_000.0, 0.0),
    ("34552", "État — TVA récupérable sur charges", 9_800_000.0, 0.0),
    ("3491", "Charges constatées d'avance", 2_700_000.0, 0.0),
    ("4411", "Fournisseurs ciments, aciers et agrégats", 0.0, 88_400_000.0),
    ("4415", "Fournisseurs — effets à payer", 0.0, 12_600_000.0),
    ("4432", "Rémunérations dues au personnel", 0.0, 3_800_000.0),
    ("4441", "CNSS à payer", 0.0, 2_550_000.0),
    ("4452", "État — Impôts & taxes", 0.0, 6_100_000.0),
    ("4455", "État — TVA facturée", 0.0, 17_800_000.0),
    ("5141", "Attijariwafa Bank — Compte courant", 26_100_000.0, 0.0),
    ("5142", "BCP — Compte courant", 19_400_000.0, 0.0),
    ("5161", "Caisse centrale usine Marrakech", 310_000.0, 0.0),
    ("61211", "Achats de matières premières — Ciment", 109_800_000.0, 0.0),
    ("61212", "Achats de matières premières — Acier", 59_600_000.0, 0.0),
    ("61213", "Achats de matières premières — Granulats", 29_100_000.0, 0.0),
    ("61219", "Autres matières consommables", 7_900_000.0, 0.0),
    ("6131", "Locations d'engins", 18_200_000.0, 0.0),
    ("6133", "Entretien et réparations usines", 12_900_000.0, 0.0),
    ("6142", "Transports sur ventes", 35_700_000.0, 0.0),
    ("6167", "Impôts et taxes", 4_750_000.0, 0.0),
    ("6171", "Rémunérations du personnel", 68_400_000.0, 0.0),
    ("6174", "Charges sociales", 15_300_000.0, 0.0),
    ("6193", "Dotations aux amortissements", 27_400_000.0, 0.0),
    ("6311", "Intérêts des emprunts", 6_350_000.0, 0.0),
    ("6701", "Impôts sur les bénéfices (IS)", 26_100_000.0, 0.0),
    ("71211", "Ventes préfabriqués structure", 0.0, 364_200_000.0),
    ("71212", "Ventes assainissement & voirie", 0.0, 165_800_000.0),
    ("71213", "Ventes béton prêt à l'emploi (BPE)", 0.0, 74_600_000.0),
    ("7132", "Variation de stocks de produits finis", 0.0, 4_900_000.0),
    ("7381", "Intérêts et produits assimilés", 0.0, 1_450_000.0),
]


def _build_minimal_pdf() -> bytes:
    """Construit un PDF 1.4 valide lisible contenant les mots-clés fiscaux CGNC Maroc 2025."""
    text_lines = [
        "MENARA PREFA GLOBAL SA - MARRAKECH",
        "Liasse Fiscale 2025 - Referentiel CGNC Maroc",
        "ICE : 001524891000047 - IF : 40182914 - RC : 84210",
        "Bilan Actif / Passif arrete au 31/12/2025 (SIMPL-IS)",
        "CPC 2025 : Chiffre d'affaires HT = 651 200 000 DH",
        "Achats consommes (612) = 222 700 000 DH",
        "TVA declaree SIMPL-TVA et cotisations CNSS Damancom",
        "Banques principales : Attijariwafa Bank (AWB) et BCP",
        "Document de test synthetique pour archive PDF DAF",
    ]
    stream_ops = ["BT", "/F1 11 Tf", "50 760 Td", "18 TL"]
    for i, line in enumerate(text_lines):
        escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        if i == 0:
            stream_ops.append(f"({escaped}) Tj")
        else:
            stream_ops.append(f"T* ({escaped}) Tj")
    stream_ops.append("ET")
    stream_bytes = "\n".join(stream_ops).encode("latin-1")

    objs: list[bytes] = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        f"4 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii") + stream_bytes + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]

    buf = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = [0]
    for obj in objs:
        offsets.append(len(buf))
        buf.extend(obj)
    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(buf)


TEST_KIT_SPECS: list[dict[str, Any]] = [
    {
        "id": "balance_2025_realiste",
        "filename": "Balance_Generale_MenaraPrefa_2025R.csv",
        "title": "Balance Générale 2025R (Réaliste)",
        "description": "CA 651,2 MDH · Achats 612 = 222,7 MDH · Équilibrée (0 DH) avec 3 codes ERP non mappés (612900, 345600, 441800).",
        "fiscal_year": "2025",
        "mime_type": "text/csv; charset=utf-8",
        "badge": "Équilibrée · 3 à mapper",
        "badge_tone": "warn",
    },
    {
        "id": "balance_2024_realiste",
        "filename": "Balance_Generale_MenaraPrefa_2024R.csv",
        "title": "Balance Générale 2024R (Historique)",
        "description": "CA 604,6 MDH · Comptes CGNC standards équilibrés (0 DH) pour tester le comparatif pluriannuel.",
        "fiscal_year": "2024",
        "mime_type": "text/csv; charset=utf-8",
        "badge": "Équilibrée · CGNC",
        "badge_tone": "ok",
    },
    {
        "id": "balance_anomalie_test",
        "filename": "Balance_Anomalie_Desequilibree_Test.csv",
        "title": "Balance Anomalie (Déséquilibrée)",
        "description": "Contient un écart volontaire +1 250 000 DH (Débit > Crédit) pour vérifier le blocage d'import.",
        "fiscal_year": "2026",
        "mime_type": "text/csv; charset=utf-8",
        "badge": "Test bloquant · +1,25 MDH",
        "badge_tone": "err",
    },
    {
        "id": "liasse_fiscale_2025_pdf",
        "filename": "Liasse_Fiscale_2025_MenaraPrefa_Test.pdf",
        "title": "Liasse Fiscale 2025 (PDF Test)",
        "description": "PDF minimal valide avec Bilan, CPC, Liasse Fiscale 2025, ICE, SIMPL-TVA et CNSS Damancom.",
        "fiscal_year": "2025",
        "mime_type": "application/pdf",
        "badge": "Archive PDF · 2025",
        "badge_tone": "info",
    },
]


def get_test_kit_file(kit_id: str) -> tuple[str, bytes, str, str]:
    """Retourne (filename, content_bytes, mime_type, fiscal_year) pour un identifiant du Kit Test."""
    if kit_id == "balance_2025_realiste":
        return (
            "Balance_Generale_MenaraPrefa_2025R.csv",
            _build_balance_csv(_ROWS_2025, balance_diff_to_add=0.0),
            "text/csv; charset=utf-8",
            "2025",
        )
    if kit_id == "balance_2024_realiste":
        return (
            "Balance_Generale_MenaraPrefa_2024R.csv",
            _build_balance_csv(_ROWS_2024, balance_diff_to_add=0.0),
            "text/csv; charset=utf-8",
            "2024",
        )
    if kit_id == "balance_anomalie_test":
        return (
            "Balance_Anomalie_Desequilibree_Test.csv",
            _build_balance_csv(_ROWS_2025, balance_diff_to_add=1_250_000.0),
            "text/csv; charset=utf-8",
            "2026",
        )
    if kit_id == "liasse_fiscale_2025_pdf":
        return (
            "Liasse_Fiscale_2025_MenaraPrefa_Test.pdf",
            _build_minimal_pdf(),
            "application/pdf",
            "2025",
        )
    raise ValueError(f"Fichier du Kit Test introuvable : {kit_id}")
