"""Import multi-formats des relevés bancaires (AWB / BCP : CSV, MT940, OFX, PDF), déduplication et rapprochement assisté."""
from __future__ import annotations

import csv
import hashlib
import io
import re
import unicodedata
import zlib
from typing import Any


def _extract_pdf_text(raw_bytes: bytes) -> str:
    """Extrait le texte d'un PDF (flux bruts ou compressés FlateDecode) sans dépendance externe."""
    chunks: list[bytes] = [raw_bytes]
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw_bytes, flags=re.DOTALL):
        stream = m.group(1)
        try:
            chunks.append(zlib.decompress(stream))
        except zlib.error:
            chunks.append(stream)
    lines: list[str] = []
    for ch in chunks:
        txt = ch.decode("latin-1", errors="ignore")
        for m in re.finditer(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", txt):
            val = m.group(1).replace(r"\(", "(").replace(r"\)", ")").replace(r"\\", "\\")
            if val.strip():
                lines.append(val.strip())
    return "\n".join(lines)


BANK_TEST_KIT_SPECS: list[dict[str, str]] = [
    {
        "id": "awb_s1_csv",
        "bank": "AWB",
        "filename": "Releve_AWB_MenaraPrefa_S1.csv",
        "format": "CSV",
        "label": "Relevé AWB S1 (CSV — 5 lignes dont 1 doublon)",
        "description": "Contient Ciments du Sud (Loi 69-21), SIMPL-TVA, LCN SGTM, frais bancaires et 1 doublon délibéré.",
    },
    {
        "id": "bcp_s1_mt940",
        "bank": "BCP",
        "filename": "Releve_BCP_MenaraPrefa_S1.mt940",
        "format": "MT940",
        "label": "Relevé BCP S1 (SWIFT MT940 — 3 lignes)",
        "description": "Contient Acier Maghreb Négoce (Loi 69-21), TransHaouz Logistique (Loi 69-21) et commissions BCP.",
    },
]

_AWB_TEST_CSV = """Date operation;Date valeur;Libelle;Reference;Debit;Credit;Solde
21/12/2026;21/12/2026;VIR CIMENTS DU SUD SA FACT 2026-412;VIR-AWB-001;2450000,00;;28950000,00
21/12/2026;21/12/2026;VIR CIMENTS DU SUD SA FACT 2026-412;VIR-AWB-001;2450000,00;;28950000,00
22/12/2026;22/12/2026;PREL DGI SIMPL-TVA NOV 2026;DGI-TVA-1126;4120000,00;;24830000,00
24/12/2026;24/12/2026;REM LCN SGTM CHANTIER HAOUZ;LCN-SGTM-884;;4680000,00;29510000,00
24/12/2026;24/12/2026;FRAIS TENUE COMPTE ET COMMISSIONS AWB;COM-AWB-1226;4850,00;;29505150,00
"""

_BCP_TEST_MT940 = """:20:BCP-MENARA-202612
:25:101780211110051412000018
:28C:00245/001
:60F:C261220MAD22800000,00
:61:2612221222D1820000,00NTRFREF-ACIER-6921
:86:VIR ACIER MAGHREB NEGOCE ARMATURES LOI 69-21
:61:2612231223D910000,00NTRFREF-HAOUZ-FRET
:86:VIR TRANSHAOUZ LOGISTIQUE FRET MARRAKECH
:61:2612231223D3200,00NCOMCOMM-BCP-12
:86:COMMISSIONS MOUVEMENT BCP DEC 2026
:62F:C261223MAD20066800,00
-
"""


def get_bank_test_kit_file(kit_id: str) -> tuple[str, str, bytes]:
    """Retourne (bank, filename, content_bytes) pour un fichier du kit de test bancaire."""
    if kit_id == "awb_s1_csv":
        return "AWB", "Releve_AWB_MenaraPrefa_S1.csv", _AWB_TEST_CSV.encode("utf-8")
    if kit_id == "bcp_s1_mt940":
        return "BCP", "Releve_BCP_MenaraPrefa_S1.mt940", _BCP_TEST_MT940.encode("utf-8")
    raise ValueError(f"Kit bancaire inconnu : {kit_id}")


def _strip_accents(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text or "")
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def _norm_tokens(text: str) -> set[str]:
    clean = _strip_accents(text).lower()
    stop = {"vir", "virement", "prel", "prelevement", "rem", "fact", "ref", "mad", "maroc", "sarl", "loi", "2026", "2025"}
    toks = {t for t in re.findall(r"[a-z0-9]{3,}", clean) if t not in stop}
    return toks


def _parse_amount_fr(raw: str | None) -> float | None:
    if raw is None:
        return None
    s = str(raw).strip().replace("\u00a0", "").replace("\u202f", "").replace(" ", "")
    if not s or s in ("-", "—"):
        return None
    s = re.sub(r"(?i)(mad|dh)$", "", s).strip()
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def _norm_date(raw: str | None) -> str:
    s = (raw or "").strip()
    if not s:
        return "2026-12-20"
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m = re.match(r"^(\d{2})[/.-](\d{2})[/.-](\d{4})", s)
    if m:
        return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    m = re.match(r"^(\d{2})[/.-](\d{2})[/.-](\d{2})$", s)
    if m:
        return f"20{m.group(3)}-{m.group(2)}-{m.group(1)}"
    m = re.match(r"^(\d{4})(\d{2})(\d{2})", s)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m = re.match(r"^(\d{2})(\d{2})(\d{2})$", s)
    if m:
        return f"20{m.group(1)}-{m.group(2)}-{m.group(3)}"
    return s[:10]


def detect_bank_code(filename: str, text_sample: str = "", explicit: str = "AUTO") -> str:
    exp = (explicit or "AUTO").strip().upper()
    if exp in ("AWB", "BCP"):
        return exp
    hay = f"{filename} {text_sample[:800]}".lower()
    if any(k in hay for k in ("bcp", "banque populaire", "chaabi", "101780", "514120")):
        return "BCP"
    if any(k in hay for k in ("awb", "attijari", "wafabank", "514110")):
        return "AWB"
    return "AWB"


def compute_tx_dedup_hash(bank: str, tx_date: str, amount_mad: float, direction: str, label: str, reference: str = "") -> str:
    norm_lbl = re.sub(r"\s+", " ", _strip_accents(label).lower()).strip()[:80]
    norm_ref = re.sub(r"\s+", "", _strip_accents(reference).lower()).strip()[:32]
    key = f"{bank.upper()}|{tx_date}|{abs(amount_mad):.2f}|{direction.upper()}|{norm_lbl}|{norm_ref}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]


def _parse_csv_statement(content: bytes, bank: str) -> dict[str, Any]:
    text = content.decode("utf-8-sig", errors="replace")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if len(lines) < 2:
        raise ValueError("Fichier CSV bancaire vide ou sans écritures.")
    delim = ";" if lines[0].count(";") >= lines[0].count(",") else ","
    reader = csv.DictReader(io.StringIO("\n".join(lines)), delimiter=delim)
    fieldnames = reader.fieldnames or []

    def _find_col(*needles: str) -> str | None:
        for fn in fieldnames:
            norm = _strip_accents(fn).lower()
            if any(n in norm for n in needles):
                return fn
        return None

    col_date = _find_col("date op", "date", "jour")
    col_val = _find_col("valeur", "val")
    col_lbl = _find_col("libelle", "motif", "designation", "description", "tiers", "memo")
    col_ref = _find_col("ref", "piece", "num")
    col_deb = _find_col("debit", "sortie", "decaissement")
    col_cred = _find_col("credit", "entree", "encaissement")
    col_amt = _find_col("montant", "amount", "somme")
    col_bal = _find_col("solde", "balance")

    txs: list[dict[str, Any]] = []
    closing_balance: float | None = None
    for row in reader:
        tx_date = _norm_date(row.get(col_date) if col_date else "")
        val_date = _norm_date(row.get(col_val) if col_val else tx_date)
        label = (row.get(col_lbl) or "").strip() if col_lbl else ""
        ref = (row.get(col_ref) or "").strip() if col_ref else ""
        deb = _parse_amount_fr(row.get(col_deb)) if col_deb else None
        cred = _parse_amount_fr(row.get(col_cred)) if col_cred else None
        amt = _parse_amount_fr(row.get(col_amt)) if col_amt else None
        bal = _parse_amount_fr(row.get(col_bal)) if col_bal else None
        if bal is not None:
            closing_balance = bal

        direction = "OUT"
        val_mad = 0.0
        if cred is not None and abs(cred) > 0:
            direction = "IN"
            val_mad = abs(cred)
        elif deb is not None and abs(deb) > 0:
            direction = "OUT"
            val_mad = abs(deb)
        elif amt is not None and abs(amt) > 0:
            direction = "IN" if amt > 0 else "OUT"
            val_mad = abs(amt)
        else:
            continue

        if not label:
            label = ref or f"Mouvement {bank}"
        txs.append(
            {
                "bank": bank,
                "tx_date": tx_date,
                "value_date": val_date,
                "label": label[:180],
                "reference": ref[:64],
                "amount_mad": round(val_mad, 2),
                "direction": direction,
                "dedup_hash": compute_tx_dedup_hash(bank, tx_date, val_mad, direction, label, ref),
            }
        )

    if not txs:
        raise ValueError("Aucune écriture bancaire exploitable détectée dans le CSV.")
    dates = sorted(t["tx_date"] for t in txs)
    return {
        "bank": bank,
        "format": "CSV",
        "period_start": dates[0],
        "period_end": dates[-1],
        "opening_balance": None,
        "closing_balance": round(closing_balance, 2) if closing_balance is not None else None,
        "transactions": txs,
    }


def _parse_mt940_statement(content: bytes, bank: str) -> dict[str, Any]:
    text = content.decode("utf-8-sig", errors="replace")
    opening_balance: float | None = None
    closing_balance: float | None = None
    m60 = re.search(r":60[FM]:([CD])(\d{6})([A-Z]{3})([\d,]+)", text)
    if m60:
        sign = 1.0 if m60.group(1) == "C" else -1.0
        opening_balance = sign * (_parse_amount_fr(m60.group(4)) or 0.0)
    m62 = re.search(r":62[FM]:([CD])(\d{6})([A-Z]{3})([\d,]+)", text)
    if m62:
        sign = 1.0 if m62.group(1) == "C" else -1.0
        closing_balance = sign * (_parse_amount_fr(m62.group(4)) or 0.0)

    txs: list[dict[str, Any]] = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i].strip()
        if ln.startswith(":61:"):
            body = ln[4:]
            m = re.match(r"^(\d{6})(\d{4})?(R?[CD])([A-Z]?)([\d,]+)([A-Z0-9]{4})?(.*)$", body)
            if m:
                val_date = _norm_date(m.group(1))
                dc = m.group(3)
                amt = _parse_amount_fr(m.group(5)) or 0.0
                ref = (m.group(7) or "").strip()
                direction = "IN" if dc in ("C", "RD") else "OUT"
                narr_parts: list[str] = []
                j = i + 1
                while j < len(lines) and (lines[j].startswith(":86:") or (not lines[j].startswith(":") and lines[j].strip() not in ("", "-"))):
                    part = lines[j][4:] if lines[j].startswith(":86:") else lines[j]
                    narr_parts.append(part.strip())
                    j += 1
                label = " ".join(p for p in narr_parts if p).strip() or ref or f"Mouvement MT940 {bank}"
                if amt > 0:
                    txs.append(
                        {
                            "bank": bank,
                            "tx_date": val_date,
                            "value_date": val_date,
                            "label": label[:180],
                            "reference": ref[:64],
                            "amount_mad": round(amt, 2),
                            "direction": direction,
                            "dedup_hash": compute_tx_dedup_hash(bank, val_date, amt, direction, label, ref),
                        }
                    )
                i = j
                continue
        i += 1

    if not txs:
        raise ValueError("Aucune écriture :61: détectée dans le relevé MT940.")
    dates = sorted(t["tx_date"] for t in txs)
    return {
        "bank": bank,
        "format": "MT940",
        "period_start": dates[0],
        "period_end": dates[-1],
        "opening_balance": round(opening_balance, 2) if opening_balance is not None else None,
        "closing_balance": round(closing_balance, 2) if closing_balance is not None else None,
        "transactions": txs,
    }


def _parse_ofx_statement(content: bytes, bank: str) -> dict[str, Any]:
    text = content.decode("utf-8-sig", errors="replace")
    blocks = re.findall(r"<STMTTRN>(.*?)</STMTTRN>", text, flags=re.IGNORECASE | re.DOTALL)
    txs: list[dict[str, Any]] = []
    for blk in blocks:
        def _tag(name: str) -> str:
            m = re.search(rf"<{name}>([^\r\n<]+)", blk, flags=re.IGNORECASE)
            return m.group(1).strip() if m else ""

        dt = _norm_date(_tag("DTPOSTED"))
        amt = _parse_amount_fr(_tag("TRNAMT"))
        if amt is None or abs(amt) == 0:
            continue
        direction = "IN" if amt > 0 else "OUT"
        name = _tag("NAME")
        memo = _tag("MEMO")
        ref = _tag("FITID")
        label = " · ".join(p for p in (name, memo) if p) or ref or f"Mouvement OFX {bank}"
        txs.append(
            {
                "bank": bank,
                "tx_date": dt,
                "value_date": dt,
                "label": label[:180],
                "reference": ref[:64],
                "amount_mad": round(abs(amt), 2),
                "direction": direction,
                "dedup_hash": compute_tx_dedup_hash(bank, dt, abs(amt), direction, label, ref),
            }
        )

    bal_m = re.search(r"<LEDGERBAL>.*?<BALAMT>([^\r\n<]+)", text, flags=re.IGNORECASE | re.DOTALL)
    closing_balance = _parse_amount_fr(bal_m.group(1)) if bal_m else None
    if not txs:
        raise ValueError("Aucune écriture <STMTTRN> détectée dans le fichier OFX.")
    dates = sorted(t["tx_date"] for t in txs)
    return {
        "bank": bank,
        "format": "OFX",
        "period_start": dates[0],
        "period_end": dates[-1],
        "opening_balance": None,
        "closing_balance": round(closing_balance, 2) if closing_balance is not None else None,
        "transactions": txs,
    }


def _parse_pdf_statement(content: bytes, bank: str) -> dict[str, Any]:
    text = _extract_pdf_text(content)
    txs: list[dict[str, Any]] = []
    closing_balance: float | None = None
    for raw_line in text.splitlines():
        ln = raw_line.strip()
        if not ln:
            continue
        m_solde = re.search(r"(?i)solde\s*(?:final|cloture|clôture|au\s+\d{2}/\d{2}/\d{4})?[^\d-]*([+-]?\d[\d\s.,]{2,})", ln)
        if m_solde:
            b = _parse_amount_fr(m_solde.group(1))
            if b is not None:
                closing_balance = b
            continue
        m = re.match(r"^(\d{2}[/.-]\d{2}[/.-]\d{2,4})\s+(.+?)\s+([+-]?\d[\d\s.,]*\d)(?:\s*(C|D|CR|DB))?$", ln)
        if not m:
            continue
        dt = _norm_date(m.group(1))
        label = m.group(2).strip()
        amt = _parse_amount_fr(m.group(3))
        dc = (m.group(4) or "").upper()
        if amt is None or abs(amt) == 0:
            continue
        if dc in ("C", "CR"):
            direction = "IN"
        elif dc in ("D", "DB"):
            direction = "OUT"
        else:
            direction = "IN" if amt > 0 else "OUT"
        txs.append(
            {
                "bank": bank,
                "tx_date": dt,
                "value_date": dt,
                "label": label[:180],
                "reference": "",
                "amount_mad": round(abs(amt), 2),
                "direction": direction,
                "dedup_hash": compute_tx_dedup_hash(bank, dt, abs(amt), direction, label, ""),
            }
        )
    if not txs:
        raise ValueError("Aucune écriture bancaire reconnue dans le relevé PDF.")
    dates = sorted(t["tx_date"] for t in txs)
    return {
        "bank": bank,
        "format": "PDF",
        "period_start": dates[0],
        "period_end": dates[-1],
        "opening_balance": None,
        "closing_balance": round(closing_balance, 2) if closing_balance is not None else None,
        "transactions": txs,
    }


def parse_bank_statement(filename: str, content: bytes, explicit_bank: str = "AUTO") -> dict[str, Any]:
    """Détecte le format (CSV, MT940, OFX, PDF) et extrait les écritures bancaires normalisées."""
    ext = ("." + filename.rsplit(".", 1)[-1].lower()) if "." in filename else ""
    text_head = content[:2000].decode("utf-8", errors="ignore")
    bank = detect_bank_code(filename, text_head, explicit_bank)

    if ext == ".pdf" or content.startswith(b"%PDF"):
        return _parse_pdf_statement(content, bank)
    if ext in (".ofx", ".qfx") or "<OFX>" in text_head.upper() or "<STMTTRN>" in text_head.upper():
        return _parse_ofx_statement(content, bank)
    if ext in (".mt940", ".sta", ".mt9") or ":61:" in text_head:
        return _parse_mt940_statement(content, bank)
    return _parse_csv_statement(content, bank)


def score_bank_matches(
    transactions: list[dict[str, Any]],
    week_schedule: list[dict[str, Any]],
) -> dict[int, dict[str, Any]]:
    """Propose le meilleur rapprochement (score 0-100%) entre chaque mouvement non rapproché et l'échéancier S1."""
    unpaid = [w for w in week_schedule if not w.get("is_paid")]
    suggestions: dict[int, dict[str, Any]] = {}
    for tx in transactions:
        if tx.get("status") != "UNMATCHED":
            continue
        tx_in = tx.get("direction") == "IN"
        tx_amt = float(tx.get("amount_mad") or 0.0)
        tx_toks = _norm_tokens(f"{tx.get('label', '')} {tx.get('reference', '')}")
        best: dict[str, Any] | None = None
        for sched in unpaid:
            if bool(sched.get("is_in")) != tx_in:
                continue
            s_amt = float(sched.get("montant") or 0.0)
            if s_amt <= 0:
                continue
            diff_ratio = abs(tx_amt - s_amt) / s_amt
            if diff_ratio <= 0.0001:
                amt_pts = 55
            elif diff_ratio <= 0.01:
                amt_pts = 45
            elif diff_ratio <= 0.05:
                amt_pts = 30
            elif diff_ratio <= 0.10:
                amt_pts = 15
            else:
                amt_pts = 0

            bank_pts = 10 if (tx.get("bank") or "").upper() == (sched.get("banque") or "").upper() else 0

            s_tiers_toks = _norm_tokens(sched.get("tiers", ""))
            s_all_toks = _norm_tokens(f"{sched.get('tiers', '')} {sched.get('nature', '')}")
            overlap_tiers = tx_toks & s_tiers_toks
            overlap_all = tx_toks & s_all_toks
            if s_tiers_toks and (len(overlap_tiers) >= 2 or len(overlap_tiers) / len(s_tiers_toks) >= 0.5):
                txt_pts = 35
            elif overlap_all:
                txt_pts = min(30, int(round(35 * len(overlap_all) / max(1, len(s_all_toks)))))
            else:
                txt_pts = 0

            total = amt_pts + bank_pts + txt_pts
            if total < 55:
                continue
            reasons = []
            if amt_pts == 55:
                reasons.append("montant exact")
            elif amt_pts >= 30:
                reasons.append("montant proche")
            if bank_pts:
                reasons.append(f"banque {tx.get('bank')}")
            if txt_pts >= 25:
                reasons.append("tiers reconnu")
            cand = {
                "schedule_id": int(sched["id"]),
                "tiers": sched["tiers"],
                "due_date": sched["due_date"],
                "banque": sched["banque"],
                "montant": s_amt,
                "is_in": bool(sched.get("is_in")),
                "is_loi69": bool(sched.get("is_loi69")),
                "score": min(100, total),
                "reason": " · ".join(reasons) or "correspondance",
            }
            if best is None or cand["score"] > best["score"]:
                best = cand
        if best is not None:
            suggestions[int(tx["id"])] = best
    return suggestions


def compute_bank_13s_actuals(
    statements: list[dict[str, Any]],
    transactions: list[dict[str, Any]],
    plan13_ref: dict[str, Any],
) -> dict[str, Any]:
    """Calcule le suivi Réalisé vs Prévu S1 et les derniers soldes de clôture AWB / BCP."""
    latest_closing: dict[str, float | None] = {"AWB": None, "BCP": None}
    for st in statements:
        b = (st.get("bank") or "").upper()
        if b in latest_closing and latest_closing[b] is None and st.get("closing_balance") is not None:
            latest_closing[b] = float(st["closing_balance"])

    realized_in = sum(float(t["amount_mad"]) for t in transactions if t["direction"] == "IN" and t["status"] != "IGNORED")
    realized_out = sum(float(t["amount_mad"]) for t in transactions if t["direction"] == "OUT" and t["status"] != "IGNORED")
    matched_cnt = sum(1 for t in transactions if t["status"] == "MATCHED")
    unmatched_cnt = sum(1 for t in transactions if t["status"] == "UNMATCHED")
    ignored_cnt = sum(1 for t in transactions if t["status"] == "IGNORED")

    s1 = (plan13_ref.get("rows") or [{}])[0]
    forecast_in = float(s1.get("totEnc") or 0.0)
    forecast_out = abs(float(s1.get("totDec") or 0.0))
    return {
        "latest_closing": latest_closing,
        "realized_in": round(realized_in, 2),
        "realized_out": round(realized_out, 2),
        "realized_net": round(realized_in - realized_out, 2),
        "forecast_s1_in": round(forecast_in, 2),
        "forecast_s1_out": round(forecast_out, 2),
        "forecast_s1_net": round(forecast_in - forecast_out, 2),
        "matched_count": matched_cnt,
        "unmatched_count": unmatched_cnt,
        "ignored_count": ignored_cnt,
        "total_count": len(transactions),
        "reconcil_rate": round((matched_cnt / len(transactions)) * 100, 1) if transactions else 0.0,
    }
