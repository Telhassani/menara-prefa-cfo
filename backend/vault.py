"""Coffre Documentaire DAF (quota strict 150 Mo VPS) & extraction hybride OCR PDF (TVA, CNSS, IS, Liasse)."""
from __future__ import annotations

import io
import re
import unicodedata
import zipfile
from pathlib import Path
from typing import Any

from backend.banks import _extract_pdf_text
from backend.db import get_db_path

VAULT_QUOTA_BYTES = 150 * 1024 * 1024  # 150 Mo stricts sur VPS Hostinger
ALLOWED_POLES = ("TVA", "CNSS", "IS", "BANQUE", "LIASSE", "FACTURE")

_MONTH_NAMES_FR = [
    ("janvier", 0), ("janv", 0), ("fevrier", 1), ("fev", 1), ("mars", 2),
    ("avril", 3), ("avr", 3), ("mai", 4), ("juin", 5), ("juillet", 6), ("juil", 6),
    ("aout", 7), ("septembre", 8), ("sept", 8), ("octobre", 9), ("oct", 9),
    ("novembre", 10), ("nov", 10), ("decembre", 11), ("dec", 11),
]


def get_vault_dir() -> Path:
    d = get_db_path().parent / "vault"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _make_simple_pdf(lines: list[str]) -> bytes:
    """Génère un PDF 1.4 valide minimal lisible par tout lecteur PDF et par l'extracteur texte stdlib."""
    safe_lines = [ln.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for ln in lines]
    stream_cmds = ["BT", "/F1 11 Tf", "50 760 Td", "16 TL"]
    for idx, ln in enumerate(safe_lines):
        if idx == 0:
            stream_cmds.append(f"({ln}) Tj")
        else:
            stream_cmds.append(f"T* ({ln}) Tj")
    stream_cmds.append("ET")
    stream_bytes = "\n".join(stream_cmds).encode("latin-1", errors="replace")

    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        f"4 0 obj << /Length {len(stream_bytes)} >> stream\n".encode("ascii") + stream_bytes + b"\nendstream endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii"))
    return bytes(out)


VAULT_TEST_KIT_SPECS: list[dict[str, str]] = [
    {
        "id": "quittance_tva_jun26",
        "pole": "TVA",
        "filename": "Quittance_SIMPL_TVA_Juin2026.pdf",
        "label": "Quittance SIMPL-TVA Juin 2026 (PDF)",
        "description": "Quittance DGI SIMPL-TVA Juin 2026 — 5 420 000,00 MAD (ICE Menara Préfa).",
    },
    {
        "id": "bordereau_cnss_jun26",
        "pole": "CNSS",
        "filename": "Bordereau_CNSS_Damancom_Juin2026.pdf",
        "label": "Bordereau CNSS Damancom Juin 2026 (PDF)",
        "description": "Bordereau Damancom Paie/CNSS Juin 2026 — 4 360 000,00 MAD.",
    },
    {
        "id": "acompte_is_t3_26",
        "pole": "IS",
        "filename": "Acompte_IS_T3_2026.pdf",
        "label": "Acompte Provisionnel IS T3 2026 (PDF)",
        "description": "Quittance 3e acompte IS LF 50-25 (T3 2026) — 7 250 000,00 MAD.",
    },
]


def get_vault_test_kit_file(kit_id: str) -> tuple[str, str, bytes]:
    if kit_id == "quittance_tva_jun26":
        pdf = _make_simple_pdf([
            "DIRECTION GENERALE DES IMPOTS - SIMPL-TVA",
            "Contribuable : MENARA PREFA GLOBAL SARL - MARRAKECH",
            "ICE : 001524891000012",
            "Periode : Juin 2026",
            "Echeance : 20/07/2026",
            "Montant TVA nette a payer : 5 420 000,00 MAD",
            "Statut : Quittance Telepaiement Validee",
        ])
        return "TVA", "Quittance_SIMPL_TVA_Juin2026.pdf", pdf
    if kit_id == "bordereau_cnss_jun26":
        pdf = _make_simple_pdf([
            "CAISSE NATIONALE DE SECURITE SOCIALE - DAMANCOM",
            "Affilie : MENARA PREFA GLOBAL - MARRAKECH",
            "ICE : 001524891000012",
            "Bordereau Paie & Cotisations : Juin 2026",
            "Echeance : 10/07/2026",
            "Total a payer : 4 360 000,00 MAD",
        ])
        return "CNSS", "Bordereau_CNSS_Damancom_Juin2026.pdf", pdf
    if kit_id == "acompte_is_t3_26":
        pdf = _make_simple_pdf([
            "DIRECTION GENERALE DES IMPOTS - SIMPL-IS (LF 50-25)",
            "Societe : MENARA PREFA GLOBAL",
            "ICE : 001524891000012",
            "Nature : 3eme Acompte Provisionnel IS - T3 2026",
            "Echeance : 30/09/2026",
            "Montant a payer : 7 250 000,00 MAD",
        ])
        return "IS", "Acompte_IS_T3_2026.pdf", pdf
    raise ValueError(f"Document kit coffre inconnu : {kit_id}")


def _strip_accents(s: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(ch))


def _parse_money(raw: str) -> float | None:
    s = raw.replace("\u00a0", "").replace("\u202f", "").replace(" ", "").strip()
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return round(float(s), 2)
    except ValueError:
        return None


def extract_vault_fields(
    filename: str,
    raw_bytes: bytes,
    explicit_pole: str = "AUTO",
    explicit_year: int | None = None,
    explicit_month: int | None = None,
) -> dict[str, Any]:
    """Extraction déterministe (sans dépendance externe) des champs fiscaux & comptables depuis PDF/texte."""
    if raw_bytes.startswith(b"%PDF") or filename.lower().endswith(".pdf"):
        text = _extract_pdf_text(raw_bytes)
    else:
        text = raw_bytes.decode("utf-8", errors="ignore")

    norm = _strip_accents(f"{filename}\n{text}").lower()

    # 1) Pôle
    pole = (explicit_pole or "AUTO").strip().upper()
    if pole not in ALLOWED_POLES:
        if "tva" in norm or "simpl-tva" in norm:
            pole = "TVA"
        elif "cnss" in norm or "damancom" in norm or "paie" in norm:
            pole = "CNSS"
        elif "acompte" in norm or "simpl-is" in norm or re.search(r"\bis\b", norm):
            pole = "IS"
        elif "awb" in norm or "bcp" in norm or "releve" in norm:
            pole = "BANQUE"
        elif "liasse" in norm or "bilan" in norm or "cpc" in norm:
            pole = "LIASSE"
        else:
            pole = "FACTURE"

    # 2) ICE (15 chiffres Maroc)
    m_ice = re.search(r"\b(\d{15})\b", text)
    ice = m_ice.group(1) if m_ice else ""

    # 3) Exercice fiscal
    fiscal_year = explicit_year
    if not fiscal_year:
        m_yr = re.search(r"\b(202[4-9])\b", norm)
        fiscal_year = int(m_yr.group(1)) if m_yr else 2026

    # 4) Mois / Trimestre
    period_month = explicit_month
    target_period_index: int | None = None
    if pole == "IS":
        m_q = re.search(r"\b(?:t|q)([1-4])\b", norm)
        if m_q:
            q_idx = int(m_q.group(1)) - 1
            target_period_index = q_idx
            if period_month is None:
                period_month = q_idx * 3 + 2
    if period_month is None:
        for m_name, m_idx in _MONTH_NAMES_FR:
            if re.search(rf"\b{m_name}\b", norm):
                period_month = m_idx
                break
    if period_month is None:
        period_month = 0
    if target_period_index is None:
        target_period_index = min(3, period_month // 3) if pole == "IS" else max(0, min(11, period_month))

    # 5) Échéance
    m_due = re.search(r"(?:echeance|date limite|avant le)[^\d]*(\d{2}/\d{2}/\d{4})", norm)
    due_date = m_due.group(1) if m_due else ""

    # 6) Montant MAD
    amount_mad: float | None = None
    m_amt = re.search(r"(?:montant|total|net\s+a\s+payer|tva\s+nette)[^\d]{0,35}(\d[\d\s.,]{2,})\s*(?:mad|dh)?", norm)
    if m_amt:
        amount_mad = _parse_money(m_amt.group(1))
    if amount_mad is None:
        m_any = re.search(r"(\d[\d\s.,]{2,})\s*(?:mad|dh)\b", norm)
        if m_any:
            amount_mad = _parse_money(m_any.group(1))

    target_recu_module = "tva" if pole == "TVA" else ("paie" if pole == "CNSS" else ("is" if pole == "IS" else None))
    return {
        "pole": pole,
        "fiscal_year": int(fiscal_year),
        "period_month": int(max(0, min(11, period_month))),
        "amount_mad": amount_mad,
        "ice": ice,
        "due_date": due_date,
        "target_recu_module": target_recu_module,
        "target_period_index": int(target_period_index),
        "excerpt": " ".join(text.split())[:280],
    }


def compute_vault_quota(docs: list[dict[str, Any]]) -> dict[str, Any]:
    used = sum(int(d.get("size_bytes") or 0) for d in docs)
    pct = round((used / VAULT_QUOTA_BYTES) * 100.0, 2) if VAULT_QUOTA_BYTES else 0.0
    return {
        "used_bytes": used,
        "quota_bytes": VAULT_QUOTA_BYTES,
        "used_mb": round(used / (1024 * 1024), 2),
        "quota_mb": round(VAULT_QUOTA_BYTES / (1024 * 1024), 1),
        "percent": pct,
        "warning_80": pct >= 80.0,
    }


def export_vault_zip(docs: list[dict[str, Any]]) -> bytes:
    """Assemble tous les fichiers présents dans le coffre en archive ZIP structurée {exercice}/{pole}/{fichier}."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for d in docs:
            p_str = d.get("stored_path")
            if not p_str:
                continue
            p = Path(p_str)
            if not p.exists() or not p.is_file():
                continue
            arcname = f"{d.get('fiscal_year', 2026)}/{d.get('pole', 'DIVERS')}/{d.get('filename', p.name)}"
            zf.write(p, arcname=arcname)
    return buf.getvalue()
