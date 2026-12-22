"""Importateurs réels (.csv Balance, .xlsx Modèle CGNC v2, .pdf Liasses/Relevés) sans dépendance externe."""
from __future__ import annotations

import csv
import io
import re
import zipfile
import xml.etree.ElementTree as ET
from typing import Any


def _to_float(val: Any) -> float:
    if val is None:
        return 0.0
    s = str(val).strip().replace("\xa0", "").replace(" ", "")
    if not s or s in ("-", "—"):
        return 0.0
    if "," in s and "." not in s:
        s = s.replace(",", ".")
    elif "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return 0.0


def parse_csv_balance(raw_bytes: bytes, mappings: dict[str, str]) -> dict[str, Any]:
    """Parse une balance générale CSV, applique le mapping CGNC et détecte la convention Classes 6–7."""
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1", errors="replace")

    sample = text[:2048]
    delimiter = ";" if sample.count(";") >= sample.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    if not reader.fieldnames:
        raise ValueError("Fichier CSV vide ou en-têtes introuvables.")

    def find_col(candidates: tuple[str, ...]) -> str | None:
        for fn in reader.fieldnames or []:
            low = fn.strip().lower()
            if any(c in low for c in candidates):
                return fn
        return None

    col_acc = find_col(("compte", "account", "code", "cgnc", "numero", "numéro")) or reader.fieldnames[0]
    col_lbl = find_col(("libelle", "libellé", "intitule", "intitulé", "label", "nom")) or (reader.fieldnames[1] if len(reader.fieldnames) > 1 else col_acc)
    col_deb = find_col(("debit", "débit"))
    col_crd = find_col(("credit", "crédit"))
    col_net = find_col(("solde", "montant", "net", "balance"))

    lines: list[dict[str, Any]] = []
    tot_deb = 0.0
    tot_crd = 0.0
    mapped_count = 0
    cl67_nonzero = 0
    v7121_val = 0.0

    for row in reader:
        raw_acc = str(row.get(col_acc) or "").strip()
        if not raw_acc or not re.match(r"^[0-9]{3,8}", raw_acc):
            continue
        label = str(row.get(col_lbl) or raw_acc).strip()
        deb = _to_float(row.get(col_deb)) if col_deb else 0.0
        crd = _to_float(row.get(col_crd)) if col_crd else 0.0
        net = _to_float(row.get(col_net)) if (col_net and not col_deb and not col_crd) else (deb - crd)
        if col_net and not col_deb and not col_crd:
            deb = net if net > 0 else 0.0
            crd = abs(net) if net < 0 else 0.0

        mapped = mappings.get(raw_acc, raw_acc)
        if mapped != raw_acc:
            mapped_count += 1
        tot_deb += deb
        tot_crd += crd

        if raw_acc.startswith(("6", "7")) and abs(net) > 0.01:
            cl67_nonzero += 1
        if raw_acc.startswith("7121"):
            v7121_val += abs(net)

        lines.append({
            "raw_account": raw_acc,
            "mapped_cgnc": mapped,
            "label": label,
            "debit": round(deb, 2),
            "credit": round(crd, 2),
            "net_balance": round(net, 2),
        })

    if not lines:
        raise ValueError("Aucune ligne de compte CGNC valide détectée dans le CSV.")

    # Auto-détection 2 signaux Classes 6–7
    convention = "Cumul depuis ouverture" if (cl67_nonzero >= 2 and v7121_val >= 50000000) else "A-Nouveau / Période mensuelle"
    diff = round(tot_deb - tot_crd, 2)
    balanced = abs(diff) <= 1.0

    return {
        "status": "IMPORT VALIDE" if balanced else "ÉCART DÉBIT/CRÉDIT",
        "convention": convention,
        "line_count": len(lines),
        "mapped_count": mapped_count,
        "total_debit": round(tot_deb, 2),
        "total_credit": round(tot_crd, 2),
        "balance_diff": diff,
        "balanced": balanced,
        "lines": lines,
    }


def parse_xlsx_file(raw_bytes: bytes) -> dict[str, Any]:
    """Parse un classeur .xlsx (dont Modele-Marocain-CGNC-v2.xlsx) via zipfile + XML stdlib."""
    buf = io.BytesIO(raw_bytes)
    if not zipfile.is_zipfile(buf):
        raise ValueError("Le fichier fourni n'est pas une archive .xlsx valide.")

    buf.seek(0)
    with zipfile.ZipFile(buf, "r") as zf:
        names = set(zf.namelist())
        if "xl/workbook.xml" not in names:
            raise ValueError("Structure Excel invalide (xl/workbook.xml absent).")

        # Shared strings
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            sroot = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sroot.findall(".//{*}si"):
                shared.append("".join(t.text or "" for t in si.findall(".//{*}t")))

        # Sheet names & relationships
        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        rel_map: dict[str, str] = {}
        if "xl/_rels/workbook.xml.rels" in names:
            rroot = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
            for rel in rroot.findall(".//{*}Relationship"):
                rid = rel.attrib.get("Id", "")
                target = rel.attrib.get("Target", "").lstrip("/")
                if target and not target.startswith("xl/"):
                    target = "xl/" + target
                rel_map[rid] = target

        sheets: list[tuple[str, str]] = []
        for sh in wb_root.findall(".//{*}sheet"):
            sname = sh.attrib.get("name", "Feuille")
            rid = sh.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id", "")
            sheets.append((sname, rel_map.get(rid, "")))

        formula_count = 0
        extracted_pilotes: dict[str, float] = {}
        pilot_codes = {"61211": "a61211", "61212": "a61212", "61213": "a61213", "61219": "a61219"}

        for sname, target in sheets:
            if not target or target not in names:
                continue
            xml_bytes = zf.read(target)
            formula_count += xml_bytes.count(b"<f")

            if "pilotes" in sname.lower():
                sroot = ET.fromstring(xml_bytes)
                for row_el in sroot.findall(".//{*}row"):
                    vals: list[str] = []
                    formula_nums: list[float] = []
                    for c in row_el.findall("{*}c"):
                        ctype = c.attrib.get("t", "")
                        v_el = c.find("{*}v")
                        f_el = c.find("{*}f")
                        is_el = c.find("{*}is")
                        if ctype == "inlineStr" and is_el is not None:
                            vals.append("".join(t.text or "" for t in is_el.findall(".//{*}t")))
                        elif v_el is not None and v_el.text is not None:
                            if ctype == "s":
                                idx = int(v_el.text)
                                vals.append(shared[idx] if 0 <= idx < len(shared) else "")
                            else:
                                vals.append(v_el.text)
                        if f_el is not None and f_el.text:
                            m_num = re.match(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*\*", f_el.text)
                            if m_num:
                                formula_nums.append(float(m_num.group(1)))
                    row_joined = " ".join(vals)
                    for code, pkey in pilot_codes.items():
                        if code in row_joined and pkey not in extracted_pilotes:
                            candidates = formula_nums + [_to_float(x) for x in vals if re.match(r"^[0-9]+(?:\.[0-9]+)?$", x.strip())]
                            for num in candidates:
                                if 0.005 <= num <= 0.60:
                                    extracted_pilotes[pkey] = round(num * 100.0, 2)
                                    break

        sheet_names = [s[0] for s in sheets]
        is_cgnc_v2 = any("cpc" in s.lower() for s in sheet_names) and any("pilotes" in s.lower() for s in sheet_names)

        return {
            "status": "MODÈLE CGNC SYNCHRONISÉ" if is_cgnc_v2 else "CLASSEUR ANALYSÉ",
            "convention": f"Classeur Excel CGNC v2 ({len(sheet_names)} onglets)" if is_cgnc_v2 else f"Classeur Excel ({len(sheet_names)} onglets)",
            "sheet_count": len(sheet_names),
            "sheets": sheet_names[:35],
            "formula_count": formula_count,
            "extracted_pilotes": extracted_pilotes,
        }


def parse_pdf_file(raw_bytes: bytes) -> dict[str, Any]:
    """Inspecte un document PDF (liasse fiscale, relevé AWB/BCP, attestation) sans dépendance externe."""
    if not raw_bytes.startswith(b"%PDF"):
        raise ValueError("Le fichier fourni n'est pas un PDF valide (en-tête %PDF manquant).")

    pages = len(re.findall(rb"/Type\s*/Page\b", raw_bytes))
    text_sample = raw_bytes[:120000].decode("latin-1", errors="ignore")
    keywords = [k for k in ("Bilan", "CPC", "TVA", "SIMPL", "CNSS", "Damancom", "Attijariwafa", "BCP", "Liasse", "ICE") if k.lower() in text_sample.lower()]
    years_found = sorted(set(re.findall(r"\b(202[2-8])\b", text_sample)))
    return {
        "status": "PDF ARCHIVÉ",
        "convention": f"PDF ({max(1, pages)} page{'s' if pages > 1 else ''})",
        "pages": max(1, pages),
        "keywords": keywords,
        "years_detected": years_found,
    }
