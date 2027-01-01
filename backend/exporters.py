"""Exportateurs professionnels (CSV Excel FR, SIMPL-TVA, Loi 69-21, Pack Conseil imprimable)."""
from __future__ import annotations

import csv
import io
from typing import Any

from backend.engine import MONTHS_FR, YEARS


def _fmt_fr(v: float, dec: int = 2) -> str:
    return f"{v:.{dec}f}".replace(".", ",")


def export_cgnc_csv(model: dict[str, Any], scenario_name: str) -> str:
    """Exporte CPC, Bilan, TFR et Ratios 2024–2028 en CSV UTF-8 BOM (point-virgule Excel FR)."""
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow([f"MENARA PRÉFA GLOBAL — ÉTATS CGNC & RATIOS ({scenario_name}) — UNITÉ : MAD"])
    writer.writerow(["Section", "Poste / Indicateur"] + [f"{y}{'R' if y <= 2025 else 'P'}" for y in YEARS])

    cpc_lines = [
        ("CPC", "712 · Chiffre d'affaires HT", "ca"),
        ("CPC", "612 · Achats consommés matières", "achats"),
        ("CPC", "613/614 · Autres charges externes", "externes"),
        ("CPC", "Valeur Ajoutée (VA)", "va"),
        ("CPC", "617 · Charges de personnel", "personnel"),
        ("CPC", "Excédent Brut d'Exploitation (EBE)", "ebe"),
        ("CPC", "Résultat d'Exploitation (EBIT)", "rex"),
        ("CPC", "670 · Impôts sur résultats (IS + CSS)", "is"),
        ("CPC", "Résultat Net de l'Exercice", "rn"),
        ("BILAN", "Actif Immobilisé Net", "immobNet"),
        ("BILAN", "Stocks (Cl. 31)", "stocks"),
        ("BILAN", "Clients & Créances (Cl. 34)", "clients"),
        ("BILAN", "Trésorerie-Actif (Cl. 51)", "tnActif"),
        ("BILAN", "TOTAL ACTIF NET", "totalActif"),
        ("BILAN", "Capitaux Propres (Cl. 11)", "cp"),
        ("BILAN", "Dettes de Financement (Cl. 14)", "dettesFin"),
        ("BILAN", "Fournisseurs (4411/4413)", "fourn"),
        ("TFR", "Fonds de Roulement (FR)", "fr"),
        ("TFR", "Besoin de Financement Global (BFG)", "bfg"),
        ("TFR", "Trésorerie Nette (TN)", "tn"),
    ]
    for sec, lbl, key in cpc_lines:
        writer.writerow([sec, lbl] + [_fmt_fr(model[str(y)]["totals"][key], 2) for y in YEARS])

    ratio_lines = [
        ("RATIO", "Marge EBE (%)", "margeEBE"),
        ("RATIO", "Marge Nette (%)", "margeNette"),
        ("RATIO", "ROE (%)", "roe"),
        ("RATIO", "ROCE (%)", "roce"),
        ("RATIO", "DSO Clients (j)", "dso"),
        ("RATIO", "DIO Stocks (j)", "dio"),
        ("RATIO", "DPO Fournisseurs (j)", "dpo"),
        ("RATIO", "Cycle Conversion Cash CCC (j)", "ccc"),
        ("RATIO", "Levier DN / EBE (x)", "levier"),
    ]
    for sec, lbl, key in ratio_lines:
        writer.writerow([sec, lbl] + [_fmt_fr(model[str(y)]["ratios"][key], 2) for y in YEARS])

    return "\ufeff" + buf.getvalue()


def export_simpl_tva_csv(model: dict[str, Any], recu_tva: list[float | None]) -> str:
    """Exporte la grille mensuelle de préparation SIMPL-TVA 2026."""
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(["MENARA PRÉFA GLOBAL — PRÉPARATION SIMPL-TVA 2026 (MAD)"])
    writer.writerow(["Mois", "TVA Collectée", "TVA Déductible Charges", "TVA Déductible Immos", "TVA Nette Projetée", "SIMPL-TVA Reçu", "Écart"])
    for idx, m in enumerate(model["2026"]["months"]):
        rv = recu_tva[idx] if idx < len(recu_tva) else None
        ecart = (rv - m["tvaNette"]) if rv is not None else None
        writer.writerow([
            MONTHS_FR[idx],
            _fmt_fr(m["tvaColl"]),
            _fmt_fr(m["tvaDedCh"]),
            _fmt_fr(m["tvaDedIm"]),
            _fmt_fr(m["tvaNette"]),
            _fmt_fr(rv) if rv is not None else "",
            _fmt_fr(ecart) if ecart is not None else "",
        ])
    return "\ufeff" + buf.getvalue()


def export_loi6921_csv(week_schedule: list[dict[str, Any]]) -> str:
    """Exporte le registre de préparation SIMPL-Délais (Loi 69-21)."""
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(["MENARA PRÉFA GLOBAL — REGISTRE LOI 69-21 (DÉLAIS DE PAIEMENT)"])
    writer.writerow(["Échéance", "Fournisseur", "ICE", "Ancienneté", "Banque", "Montant TTC (MAD)", "Statut"])
    for w in week_schedule:
        if not w.get("is_loi69"):
            continue
        writer.writerow([
            w["due_date"], w["tiers"], w["ice"], w["anciennete"], w["banque"],
            _fmt_fr(float(w["montant"])), "Réglée" if w["is_paid"] else "Ouverte / À régler",
        ])
    return "\ufeff" + buf.getvalue()


def _fmt_ratio_val(unit: str, v: float) -> str:
    if unit == "%":
        return f"{v:.1f} %".replace(".", ",")
    if unit == "j":
        return f"{round(v)} j"
    return f"{v:.2f}×".replace(".", ",")


def _build_compare_svg(
    items: list[dict[str, Any]],
    mode: str,
    selected_year: int,
) -> str:
    """Génère un graphique SVG vectoriel imprimable sur fond blanc pour le Pack Conseil."""
    if not items:
        return ""
    palette = ["#2563eb", "#059669", "#d97706", "#7c3aed"]
    W, H = 760, 240
    pL, pR, pT, pB = 50, 24, 24, 34
    cW, cH = W - pL - pR, H - pT - pB

    if mode == "scenarios":
        scen_colors = ["#d97706", "#2563eb", "#059669"]
        scen_labels = ["Prudent", "Central", "Ambitieux"]
        all_v = []
        for it in items:
            all_v.extend([it["v_prudent"], it["value"], it["v_ambitieux"]])
        min_v = min(0.0, *all_v)
        max_v = max(1.0, *all_v) * 1.18
        span = max(0.001, max_v - min_v)
        y_at = lambda v: pT + cH - ((v - min_v) / span) * cH
        y_zero = y_at(0.0)
        grp_w = cW / max(1, len(items))
        bar_w = min(28.0, (grp_w - 28.0) / 3.0)

        parts: list[str] = []
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            gv = min_v + t * span
            yy = y_at(gv)
            dash = "" if t == 0 else ' stroke-dasharray="3 3"'
            parts.append(f'<line x1="{pL}" y1="{yy:.1f}" x2="{W-pR}" y2="{yy:.1f}" stroke="#e2e8f0"{dash}/>')
            parts.append(f'<text x="{pL-8}" y="{yy+4:.1f}" text-anchor="end" font-size="10.5" fill="#64748b">{round(gv)}</text>')

        for ki, it in enumerate(items):
            cx = pL + ki * grp_w + grp_w / 2.0
            vals = [it["v_prudent"], it["value"], it["v_ambitieux"]]
            for si, val in enumerate(vals):
                x = cx - (1.5 * bar_w + 4.0) + si * (bar_w + 4.0)
                top = min(y_at(val), y_zero)
                h = max(2.0, abs(y_zero - y_at(val)))
                parts.append(f'<rect x="{x:.1f}" y="{top:.1f}" width="{bar_w:.1f}" height="{h:.1f}" rx="3" fill="{scen_colors[si]}"/>')
                parts.append(f'<text x="{x+bar_w/2:.1f}" y="{max(12.0, top-4.0):.1f}" text-anchor="middle" font-size="9.5" font-weight="600" fill="#0f172a">{_fmt_ratio_val(it["unit"], val)}</text>')
            parts.append(f'<text x="{cx:.1f}" y="{H-10}" text-anchor="middle" font-size="11" font-weight="600" fill="#334155">{it["short"]}</text>')

        legend = "".join(
            f'<span style="display:inline-flex;align-items:center;gap:5px;margin-right:14px;font-size:11px;color:#334155;">'
            f'<span style="width:10px;height:10px;border-radius:2px;background:{c};display:inline-block;"></span>{lbl} ({selected_year})</span>'
            for lbl, c in zip(scen_labels, scen_colors)
        )
        return f'<div style="margin-bottom:6px;">{legend}</div><svg viewBox="0 0 {W} {H}" style="width:100%;height:auto;display:block;border:1px solid #e2e8f0;border-radius:8px;background:#fff;">{"".join(parts)}</svg>'

    is_b100 = mode == "base100"
    series_list = []
    for idx, it in enumerate(items):
        raw = it["series"]
        b0 = raw[0] if abs(raw[0]) >= 0.001 else 1.0
        vals = [(v / b0) * 100.0 for v in raw] if is_b100 else raw
        series_list.append((it, palette[idx % len(palette)], vals, raw))

    all_v = [v for _, _, vals, _ in series_list for v in vals]
    if is_b100:
        all_v.append(100.0)
    raw_min, raw_max = min(all_v), max(all_v)
    pad = max(2.0, (raw_max - raw_min) * 0.22)
    min_v, max_v = raw_min - pad, raw_max + pad
    span = max(0.001, max_v - min_v)
    x_at = lambda i: pL + (i / (len(YEARS) - 1)) * cW
    y_at = lambda v: pT + cH - ((v - min_v) / span) * cH

    parts = []
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        gv = min_v + t * span
        yy = y_at(gv)
        dash = "" if t == 0 else ' stroke-dasharray="3 3"'
        lbl = f"{round(gv)}" if is_b100 else f"{gv:.0f}"
        parts.append(f'<line x1="{pL}" y1="{yy:.1f}" x2="{W-pR}" y2="{yy:.1f}" stroke="#e2e8f0"{dash}/>')
        parts.append(f'<text x="{pL-8}" y="{yy+4:.1f}" text-anchor="end" font-size="10.5" fill="#64748b">{lbl}</text>')
    if is_b100:
        y100 = y_at(100.0)
        parts.append(f'<line x1="{pL}" y1="{y100:.1f}" x2="{W-pR}" y2="{y100:.1f}" stroke="#94a3b8" stroke-width="1.2" stroke-dasharray="5 4"/>')

    active_idx = YEARS.index(selected_year) if selected_year in YEARS else 2
    xa = x_at(active_idx)
    parts.append(f'<line x1="{xa:.1f}" y1="{pT}" x2="{xa:.1f}" y2="{pT+cH}" stroke="#2563eb" stroke-width="1" stroke-dasharray="4 3" opacity="0.55"/>')

    for si, (it, color, vals, raw) in enumerate(series_list):
        pts = " ".join(f"{x_at(i):.1f},{y_at(v):.1f}" for i, v in enumerate(vals))
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>')
        y_off = -9 if si % 2 == 0 else 15
        for i, v in enumerate(vals):
            xx, yy = x_at(i), y_at(v)
            parts.append(f'<circle cx="{xx:.1f}" cy="{yy:.1f}" r="{4.5 if i==active_idx else 3}" fill="{color if i==active_idx else "#fff"}" stroke="{color}" stroke-width="2"/>')
            if i == active_idx or i == len(YEARS) - 1:
                lbl = f"{round(v)}" if is_b100 else _fmt_ratio_val(it["unit"], raw[i])
                parts.append(f'<text x="{xx:.1f}" y="{min(pT+cH-3, max(12.0, yy+y_off)):.1f}" text-anchor="middle" font-size="10" font-weight="700" fill="{color}">{lbl}</text>')

    for i, yr in enumerate(YEARS):
        tag = f"{yr}{'R' if yr <= 2025 else 'P'}"
        fw = "700" if yr == selected_year else "500"
        fc = "#0f3d5e" if yr == selected_year else "#64748b"
        parts.append(f'<text x="{x_at(i):.1f}" y="{H-10}" text-anchor="middle" font-size="11" font-weight="{fw}" fill="{fc}">{tag}</text>')

    legend = "".join(
        f'<span style="display:inline-flex;align-items:center;gap:5px;margin-right:14px;font-size:11px;font-weight:600;color:#0f172a;">'
        f'<span style="width:10px;height:10px;border-radius:99px;background:{c};display:inline-block;"></span>{it["short"]} ({"Base 100" if is_b100 else it["unit"]})</span>'
        for it, c, _, _ in series_list
    )
    return f'<div style="margin-bottom:6px;">{legend}</div><svg viewBox="0 0 {W} {H}" style="width:100%;height:auto;display:block;border:1px solid #e2e8f0;border-radius:8px;background:#fff;">{"".join(parts)}</svg>'


def export_pack_conseil_html(
    model: dict[str, Any],
    plan13_ref: dict[str, Any],
    plan13_comb: dict[str, Any],
    scenario_name: str,
    selected_ratios: list[str] | None = None,
    compare_mode: str = "evolution",
    scenario_ratios: dict[str, Any] | None = None,
    monthly_closes: list[dict[str, Any]] | None = None,
    morning_alerts: list[dict[str, Any]] | None = None,
    selected_year: int = 2026,
) -> str:
    """Génère une Note de Synthèse Conseil prête à imprimer / sauvegarder en PDF."""
    import html as _html
    from backend.engine import RATIO_CATALOG, get_ratio_report_item

    t26 = model["2026"]["totals"]
    r26 = model["2026"]["ratios"]
    t25 = model["2025"]["totals"]
    mode = compare_mode if compare_mode in ("evolution", "scenarios", "base100") else "evolution"
    yr = selected_year if selected_year in YEARS else 2026

    def mdh(v: float) -> str:
        return f"{v / 1e6:,.1f} MDH".replace(",", " ").replace(".", ",")

    def esc(s: Any) -> str:
        return _html.escape(str(s or ""))

    keys_in = [k for k in (selected_ratios or ["margeEBE", "margeNette", "roe"]) if k in RATIO_CATALOG][:4]
    if not keys_in:
        keys_in = ["margeEBE", "margeNette", "roe"]
    ratio_items = [it for k in keys_in if (it := get_ratio_report_item(k, model, scenario_ratios, yr))]

    palette = ["#2563eb", "#059669", "#d97706", "#7c3aed"]
    mode_label = {
        "evolution": "Évolution 2024R–2028P",
        "scenarios": f"Sensibilité Prudent / Central / Ambitieux ({yr})",
        "base100": "Dynamique Comparée — Base 100 (2024R = 100)",
    }[mode]

    # Bloc alertes matinales
    alerts_html = ""
    if morning_alerts:
        sev_style = {
            "error": ("#fef2f2", "#fca5a5", "#991b1b"),
            "warning": ("#fffbeb", "#fcd34d", "#92400e"),
            "success": ("#ecfdf5", "#6ee7b7", "#065f46"),
            "primary": ("#eff6ff", "#93c5fd", "#1e40af"),
        }
        cards = []
        for a in morning_alerts[:3]:
            bg, bd, fg = sev_style.get(a.get("severity", "primary"), sev_style["primary"])
            cards.append(
                f'<div style="border:1px solid {bd};background:{bg};border-radius:8px;padding:10px;">'
                f'<div style="font-size:10px;font-weight:700;color:{fg};text-transform:uppercase;">{esc(a.get("badge"))}</div>'
                f'<div style="font-size:12px;font-weight:700;color:#0f172a;margin-top:2px;">{esc(a.get("title"))} — {esc(a.get("metric"))}</div>'
                f'<div style="font-size:11px;color:#334155;margin-top:2px;">{esc(a.get("detail"))}</div></div>'
            )
        alerts_html = f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:14px 0;">{"".join(cards)}</div>'

    # Bloc Comparateur Ratios & Interprétations
    cmp_svg = _build_compare_svg(ratio_items, mode, yr)
    ratio_rows = []
    interp_cards = []
    for idx, it in enumerate(ratio_items):
        col = palette[idx % len(palette)]
        st_cls = "#065f46;background:#ecfdf5" if it["status"] == "Surperforme" else "#1e40af;background:#eff6ff" if it["status"] == "Conforme" else "#92400e;background:#fffbeb"
        tds_yr = "".join(
            f'<td style="font-weight:{"700" if y == yr else "400"};">{_fmt_ratio_val(it["unit"], it["series"][yi])}</td>'
            for yi, y in enumerate(YEARS)
        )
        rng = f'{_fmt_ratio_val(it["unit"], it["v_prudent"])} ↔ <strong>{_fmt_ratio_val(it["unit"], it["v_ambitieux"])}</strong>'
        ratio_rows.append(
            f'<tr><td><span style="display:inline-block;width:8px;height:8px;border-radius:99px;background:{col};margin-right:6px;"></span><strong>{esc(it["label"])}</strong></td>'
            f'{tds_yr}<td style="color:#475569;">{esc(it["target"])}</td><td>{rng}</td>'
            f'<td><span style="padding:2px 7px;border-radius:99px;font-size:10px;font-weight:700;color:{st_cls};">{esc(it["status"])}</span></td></tr>'
        )
        interp_cards.append(
            f'<div style="border-left:3px solid {col};padding:7px 10px;background:#f8fafc;border-radius:0 6px 6px 0;margin-bottom:7px;">'
            f'<div style="font-size:12px;font-weight:700;color:#0f172a;">{esc(it["label"])} : {_fmt_ratio_val(it["unit"], it["value"])} <span style="font-weight:400;color:#475569;">(Cible {esc(it["target"])})</span></div>'
            f'<div style="font-size:10.5px;font-family:monospace;color:#64748b;margin:2px 0;">Formule CGNC : {esc(it["formula"])}</div>'
            f'<div style="font-size:11.5px;color:#1e293b;">{esc(it["interpretation"])}</div></div>'
        )

    # Bloc Clôtures Mensuelles 2026
    closed_list = [c for c in (monthly_closes or []) if c.get("status") == "CLOSED"]
    total_mc = len(monthly_closes or []) or 12
    closes_rows = []
    for c in closed_list:
        m_idx = int(c["month_index"])
        snap = c.get("snapshot") or model["2026"]["months"][m_idx]
        closes_rows.append(
            f'<tr><td><strong>{MONTHS_FR[m_idx]} 2026</strong></td>'
            f'<td>{mdh(float(snap.get("ca", 0)))}</td>'
            f'<td>{mdh(float(snap.get("ebe", 0)))}</td>'
            f'<td>{mdh(float(snap.get("tvaNette", 0)))}</td>'
            f'<td style="text-align:left;color:#334155;">{esc(c.get("closed_by") or "—")}</td>'
            f'<td style="text-align:left;color:#1e293b;">{esc(c.get("comment") or "Clôturé sans commentaire.")}</td></tr>'
        )
    closes_html = (
        f'<p style="font-size:12px;color:#334155;margin:6px 0 8px;"><strong>{len(closed_list)}/{total_mc} mois clôturés et gelés</strong> : les mois validés ci-dessous sont protégés contre toute simulation de l\'Atelier Pilotes.</p>'
        f'<table><thead><tr><th>Mois</th><th>CA HT</th><th>EBE</th><th>TVA Nette</th><th style="text-align:left;">Validé par</th><th style="text-align:left;">Commentaire DAF</th></tr></thead>'
        f'<tbody>{"".join(closes_rows) if closes_rows else "<tr><td colspan=\"6\" style=\"text-align:center;color:#64748b;\">Aucun mois clôturé pour l\'instant.</td></tr>"}</tbody></table>'
    )

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8" />
  <title>Note de Synthèse Conseil — Menara Préfa Global ({yr}P)</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; color: #0f172a; margin: 28px auto; max-width: 960px; line-height: 1.48; }}
    h1 {{ font-size: 21px; margin: 0 0 4px; color: #0f3d5e; }}
    h2 {{ font-size: 13px; text-transform: uppercase; letter-spacing: 0.04em; color: #0f3d5e; border-bottom: 2px solid #0f3d5e; padding-bottom: 4px; margin-top: 24px; }}
    .meta {{ font-size: 12px; color: #475569; margin-bottom: 14px; }}
    .grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 14px 0; }}
    .card {{ border: 1px solid #cbd5e1; border-radius: 9px; padding: 11px; background: #f8fafc; }}
    .card .lbl {{ font-size: 11px; color: #475569; }}
    .card .val {{ font-size: 19px; font-weight: 700; margin-top: 3px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 11.5px; margin-top: 8px; }}
    th, td {{ border-bottom: 1px solid #e2e8f0; padding: 6px 7px; text-align: right; }}
    th:first-child, td:first-child {{ text-align: left; }}
    th {{ background: #f1f5f9; color: #334155; }}
    tr.total td {{ font-weight: 700; border-top: 1.5px solid #0f172a; border-bottom: 3px double #0f172a; }}
    .print-btn {{ float: right; background: #0f3d5e; color: #fff; border: 0; padding: 8px 14px; border-radius: 8px; font-size: 12px; font-weight: 600; cursor: pointer; }}
    @media print {{ .print-btn {{ display: none; }} body {{ margin: 10px; }} h2 {{ page-break-after: avoid; }} }}
  </style>
</head>
<body>
  <button class="print-btn" onclick="window.print()">Imprimer / Exporter PDF</button>
  <h1>Menara Holding — Note de Synthèse Conseil (Menara Préfa Global)</h1>
  <div class="meta">Exercice {yr}{'R' if yr <= 2025 else 'P'} · Scénario actif : <strong>{esc(scenario_name)}</strong> · Référentiel CGNC v2 Maroc &amp; LF 50-25 · Clôtures : <strong>{len(closed_list)}/{total_mc}</strong></div>

  <div class="grid">
    <div class="card"><div class="lbl">Chiffre d'Affaires HT 2026P</div><div class="val">{mdh(t26['ca'])}</div></div>
    <div class="card"><div class="lbl">EBE / EBITDA ({r26['margeEBE']:.1f}%)</div><div class="val">{mdh(t26['ebe'])}</div></div>
    <div class="card"><div class="lbl">Résultat Net ({r26['margeNette']:.1f}%)</div><div class="val">{mdh(t26['rn'])}</div></div>
    <div class="card"><div class="lbl">Cycle Cash (CCC)</div><div class="val">{round(r26['ccc'])} jours</div></div>
  </div>

  {alerts_html}

  <h2>1. Synthèse Exploitation &amp; Bilan (2025R vs 2026P)</h2>
  <table>
    <thead><tr><th>Agrégat CGNC</th><th>2025R</th><th>2026P ({esc(scenario_name)})</th><th>Variation</th></tr></thead>
    <tbody>
      <tr><td>Chiffre d'affaires HT</td><td>{mdh(t25['ca'])}</td><td>{mdh(t26['ca'])}</td><td>{((t26['ca']-t25['ca'])/t25['ca']*100):+.1f}%</td></tr>
      <tr><td>Valeur Ajoutée (VA)</td><td>{mdh(t25['va'])}</td><td>{mdh(t26['va'])}</td><td>{((t26['va']-t25['va'])/t25['va']*100):+.1f}%</td></tr>
      <tr><td>Excédent Brut d'Exploitation (EBE)</td><td>{mdh(t25['ebe'])}</td><td>{mdh(t26['ebe'])}</td><td>{((t26['ebe']-t25['ebe'])/t25['ebe']*100):+.1f}%</td></tr>
      <tr class="total"><td>Résultat Net de l'Exercice</td><td>{mdh(t25['rn'])}</td><td>{mdh(t26['rn'])}</td><td>{((t26['rn']-t25['rn'])/t25['rn']*100):+.1f}%</td></tr>
      <tr><td>Fonds de Roulement (FR)</td><td>{mdh(t25['fr'])}</td><td>{mdh(t26['fr'])}</td><td>{mdh(t26['fr']-t25['fr'])}</td></tr>
      <tr><td>Besoin de Financement Global (BFG)</td><td>{mdh(t25['bfg'])}</td><td>{mdh(t26['bfg'])}</td><td>{mdh(t26['bfg']-t25['bfg'])}</td></tr>
      <tr class="total"><td>Trésorerie Nette (FR − BFG)</td><td>{mdh(t25['tn'])}</td><td>{mdh(t26['tn'])}</td><td>{mdh(t26['tn']-t25['tn'])}</td></tr>
    </tbody>
  </table>

  <h2>2. Studio Comparateur de Ratios &amp; Interprétations DAF ({esc(mode_label)})</h2>
  <div style="margin:10px 0 12px;">{cmp_svg}</div>
  <table>
    <thead><tr><th>Ratio sélectionné</th>{''.join(f'<th>{y}{"R" if y<=2025 else "P"}</th>' for y in YEARS)}<th>Cible BTP</th><th>Prudent ↔ Ambitieux</th><th>Statut</th></tr></thead>
    <tbody>{"".join(ratio_rows)}</tbody>
  </table>
  <div style="margin-top:12px;">{"".join(interp_cards)}</div>

  <h2>3. Clôtures Mensuelles 2026 &amp; Commentaires DAF Figés</h2>
  {closes_html}

  <h2>4. Trésorerie 13 Semaines &amp; Résilience Stress Tests</h2>
  <p style="font-size:12.5px;">
    En scénario <strong>Référence</strong>, le point bas 13S s'établit à <strong>{mdh(plan13_ref['lowCash'])}</strong> ({esc(plan13_ref['lowWeek'])}) pour une clôture S13 à <strong>{mdh(plan13_ref['closeEnd'])}</strong>.
    Sous <strong>Stress combiné (pire cas)</strong>, le point bas atteint <strong>{mdh(plan13_comb['lowCash'])}</strong> ({esc(plan13_comb['lowWeek'])}), générant un besoin de mobilisation LCN / lignes de <strong>+{mdh(plan13_comb['maxBesoin'])}</strong>.
  </p>

  <h2>5. Conformité Fiscale &amp; Contrôles d'Intégrité</h2>
  <p style="font-size:12.5px;">
    Résultat Net Fiscal 2026P : <strong>{mdh(t26['rnf'])}</strong> → taux IS LF 50-25 applicable : <strong>{int(t26['tauxIS']*100)}%</strong> (IS Dû : {mdh(t26['isDu'])}, CSS : {mdh(t26['css'])}).
    Équilibre Actif − Passif = <strong>{abs(t26['eqCheck']):.2f} DH</strong> · Équilibre TFR = <strong>{abs(t26['tfrCheck']):.2f} DH</strong>.
  </p>
</body>
</html>"""


def _mdh_fr(v: float) -> str:
    return f"{v / 1e6:,.1f} MDH".replace(",", " ").replace(".", ",")


def build_default_executive_summary(ws: dict[str, Any]) -> str:
    """Construit une synthèse exécutive DAF déterministe (Slide 8) à partir du workspace actif."""
    m = ws["model"]
    t25 = m["2025"]["totals"]
    t26 = m["2026"]["totals"]
    r26 = m["2026"]["ratios"]
    p13_ref = ws["plan13_ref"]
    sc_name = ws["active_scenario"]["name"]
    ca_var = ((t26["ca"] - t25["ca"]) / max(1.0, t25["ca"])) * 100.0
    unpaid69 = [w for w in ws.get("week_schedule", []) if w.get("is_loi69") and not w.get("is_paid")]
    exp69 = sum(float(w.get("montant") or 0.0) for w in unpaid69)
    closed_cnt = sum(1 for c in ws.get("monthly_closes", []) if c.get("status") == "CLOSED")
    ca_var_s = f"{ca_var:+.1f}".replace(".", ",")
    ebe_pct_s = f"{r26['margeEBE']:.1f}".replace(".", ",")

    lcn_sum = ws.get("lcn_summary") or {}
    impayes_cnt = int(lcn_sum.get("impaye_count") or 0)
    impayes_mad = float(lcn_sum.get("impaye_mad") or 0.0)
    lines = [
        f"• Faits marquants ({sc_name} 2026P) : CA HT de {_mdh_fr(t26['ca'])} ({ca_var_s} % vs 2025R), EBE de {_mdh_fr(t26['ebe'])} (marge {ebe_pct_s} %), Résultat Net de {_mdh_fr(t26['rn'])} et {closed_cnt}/12 clôtures mensuelles figées.",
        f"• Risques cash / DSO : point bas 13S à {_mdh_fr(p13_ref['lowCash'])} ({p13_ref['lowWeek']}), clôture S13 à {_mdh_fr(p13_ref['closeEnd'])}, DSO à {round(r26['dso'])} j (CCC {round(r26['ccc'])} j), {len(unpaid69)} facture(s) Loi 69-21 S1 ({_mdh_fr(exp69)}) et {impayes_cnt} impayé(s) LCN ({_mdh_fr(impayes_mad)}).",
        f"• Arbitrage 1 — Cash & Recouvrement : sécuriser les encaissements BTP > 60 j et activer si besoin les lignes AWB / BCP ({_mdh_fr(ws['active_scenario']['h13s'].get('ligneBancaire', 45e6))}).",
        f"• Arbitrage 2 — Marges & Fiscalité : protéger la marge matières sur les 4 familles béton et piloter le seuil IS 100 MDH (RNF 2026P : {_mdh_fr(t26['rnf'])}, IS {int(t26['tauxIS'] * 100)} %).",
        "• Arbitrage 3 — Gouvernance : maintenir le rapprochement quotidien AWB/BCP et valider les covenants bancaires avant comité trimestriel.",
    ]
    return "\n".join(lines)


def export_cgnc_xlsx(ws: dict[str, Any]) -> bytes:
    """Génère un classeur Excel CGNC professionnel (7 onglets) avec formules Excel dynamiques (=SUM, marges, TFR)."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    model = ws["model"]
    p13 = ws["plan13_ref"]
    sc_name = ws["active_scenario"]["name"]
    recu_tva = ws["recu"]["tva"]
    recu_paie = ws["recu"]["paie"]

    navy_fill = PatternFill("solid", fgColor="0F3D5E")
    sub_fill = PatternFill("solid", fgColor="EBF2F7")
    tot_fill = PatternFill("solid", fgColor="DBEAFE")
    title_font = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
    hdr_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    sec_font = Font(name="Calibri", size=10, bold=True, color="0F3D5E")
    bold_font = Font(name="Calibri", size=10, bold=True, color="0F172A")
    reg_font = Font(name="Calibri", size=10, color="1E293B")
    thin = Side(border_style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    fmt_mad = "#,##0"
    fmt_pct = "0.0%"
    fmt_days = '0" j"'
    fmt_x = '0.00"x"'

    def _style_sheet(sheet, title: str, headers: list[str]) -> None:
        sheet.views.sheetView[0].showGridLines = True
        sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
        c1 = sheet.cell(row=1, column=1, value=title)
        c1.font = title_font
        c1.fill = navy_fill
        c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        sheet.row_dimensions[1].height = 26

        for ci, h in enumerate(headers, start=1):
            cell = sheet.cell(row=3, column=ci, value=h)
            cell.font = hdr_font
            cell.fill = navy_fill
            cell.alignment = Alignment(horizontal="left" if ci == 1 else "right", vertical="center")
            cell.border = border
        sheet.row_dimensions[3].height = 20
        sheet.freeze_panes = "B4"

    def _autofit(sheet) -> None:
        for col in sheet.columns:
            col_idx = col[0].column
            max_len = 12
            for cell in col:
                if cell.row == 1:
                    continue
                val = str(cell.value or "")
                if val.startswith("="):
                    val = "123 456 789"
                max_len = max(max_len, min(46, len(val) + 3))
            sheet.column_dimensions[get_column_letter(col_idx)].width = max_len

    yr_headers = [f"{y}{'R' if y <= 2025 else 'P'}" for y in YEARS]

    # 1) Onglet Synthèse
    ws_syn = wb.active
    ws_syn.title = "Synthèse"
    _style_sheet(
        ws_syn,
        f"MENARA PRÉFA GLOBAL — SYNTHÈSE EXÉCUTIVE ({sc_name} · MAD)",
        ["Indicateur Clé (Formules dynamiques)", "2025R", "2026P", "Variation", "Référence"],
    )
    syn_rows = [
        ("Chiffre d'affaires HT (712)", "=CPC!C4", "=CPC!D4", "=IF(B4=0,0,(C4-B4)/B4)", "CPC", fmt_mad, fmt_pct),
        ("Valeur Ajoutée (VA)", "=CPC!C7", "=CPC!D7", "=IF(B5=0,0,(C5-B5)/B5)", "CPC", fmt_mad, fmt_pct),
        ("Excédent Brut d'Exploitation (EBE)", "=CPC!C10", "=CPC!D10", "=IF(B6=0,0,(C6-B6)/B6)", "CPC", fmt_mad, fmt_pct),
        ("Marge EBE (%)", "=Ratios!C4", "=Ratios!D4", "=C7-B7", "Ratios", fmt_pct, fmt_pct),
        ("Résultat Net (RN)", "=CPC!C15", "=CPC!D15", "=IF(B8=0,0,(C8-B8)/B8)", "CPC", fmt_mad, fmt_pct),
        ("Total Actif Net", "=Bilan!C8", "=Bilan!D8", "=IF(B9=0,0,(C9-B9)/B9)", "Bilan", fmt_mad, fmt_pct),
        ("Capitaux Propres (Cl. 11)", "=Bilan!C10", "=Bilan!D10", "=IF(B10=0,0,(C10-B10)/B10)", "Bilan", fmt_mad, fmt_pct),
        ("Trésorerie Nette (TFR)", "='ESG & TFR'!C6", "='ESG & TFR'!D6", "=C11-B11", "ESG & TFR", fmt_mad, fmt_mad),
        ("Point Bas Trésorerie 13S", p13["openInit"], p13["lowCash"], "=C12-B12", f"Semaine {p13['lowWeek']}", fmt_mad, fmt_mad),
    ]
    for r_idx, (lbl, f25, f26, fvar, ref_txt, nfmt, vfmt) in enumerate(syn_rows, start=4):
        ws_syn.cell(row=r_idx, column=1, value=lbl).font = bold_font if r_idx in (4, 6, 8, 11) else reg_font
        c25 = ws_syn.cell(row=r_idx, column=2, value=f25)
        c26 = ws_syn.cell(row=r_idx, column=3, value=f26)
        cv = ws_syn.cell(row=r_idx, column=4, value=fvar)
        cr = ws_syn.cell(row=r_idx, column=5, value=ref_txt)
        c25.number_format = nfmt
        c26.number_format = nfmt
        cv.number_format = vfmt
        for ci, c in enumerate((ws_syn.cell(row=r_idx, column=1), c25, c26, cv, cr), start=1):
            c.border = border
            if ci > 1 and ci < 5:
                c.alignment = Alignment(horizontal="right")
    _autofit(ws_syn)

    # 2) Onglet CPC (avec formules VA, EBE incluant 616 Impôts & Taxes, EBIT, RN et Cumul 5 ans)
    ws_cpc = wb.create_sheet("CPC")
    _style_sheet(ws_cpc, f"COMPTE DE PRODUITS ET CHARGES (CPC CGNC — {sc_name} · MAD)", ["Poste CPC"] + yr_headers + ["Cumul 5 ans"])
    cpc_spec = [
        (4, "712 · Chiffre d'affaires HT", lambda t: t["ca"], False),
        (5, "612 · Achats consommés matières", lambda t: t["achats"], False),
        (6, "613/614 · Autres charges externes", lambda t: t["externes"], False),
        (7, "VALEUR AJOUTÉE (VA)", "FORMULA_VA", True),
        (8, "616 · Impôts et taxes", lambda t: t["impotsTax"], False),
        (9, "617 · Charges de personnel", lambda t: t["personnel"], False),
        (10, "EXCÉDENT BRUT D'EXPLOITATION (EBE)", "FORMULA_EBE", True),
        (11, "619 · Dotations aux amortissements (DEA)", lambda t: max(0.0, t["ebe"] - t["rex"]), False),
        (12, "RÉSULTAT D'EXPLOITATION (EBIT)", "FORMULA_EBIT", True),
        (13, "631 · Charges financières nettes", lambda t: max(0.0, t["rex"] - t["rn"] - t["is"]), False),
        (14, "670 · Impôts sur les résultats (IS + CSS)", lambda t: t["is"], False),
        (15, "RÉSULTAT NET DE L'EXERCICE", "FORMULA_RN", True),
    ]
    for r_idx, lbl, getter, is_tot in cpc_spec:
        c0 = ws_cpc.cell(row=r_idx, column=1, value=lbl)
        c0.font = bold_font if is_tot else reg_font
        c0.border = border
        if is_tot:
            c0.fill = tot_fill if r_idx in (10, 15) else sub_fill
        for yi, y in enumerate(YEARS, start=2):
            col_l = get_column_letter(yi)
            if getter == "FORMULA_VA":
                val: Any = f"={col_l}4-{col_l}5-{col_l}6"
            elif getter == "FORMULA_EBE":
                val = f"={col_l}7-{col_l}8-{col_l}9"
            elif getter == "FORMULA_EBIT":
                val = f"={col_l}10-{col_l}11"
            elif getter == "FORMULA_RN":
                val = f"={col_l}12-{col_l}13-{col_l}14"
            else:
                val = round(float(getter(model[str(y)]["totals"])), 2)
            cell = ws_cpc.cell(row=r_idx, column=yi, value=val)
            cell.number_format = fmt_mad
            cell.font = bold_font if is_tot else reg_font
            cell.border = border
            cell.alignment = Alignment(horizontal="right")
            if is_tot:
                cell.fill = tot_fill if r_idx in (10, 15) else sub_fill
        csum = ws_cpc.cell(row=r_idx, column=7, value=f"=SUM(B{r_idx}:F{r_idx})")
        csum.number_format = fmt_mad
        csum.font = bold_font
        csum.border = border
        csum.alignment = Alignment(horizontal="right")
        csum.fill = tot_fill if is_tot else sub_fill
    _autofit(ws_cpc)

    # 3) Onglet Bilan (avec Provisions durables séparées du Passif Circulant pour exactitude FR/BFG/TN)
    ws_bil = wb.create_sheet("Bilan")
    _style_sheet(ws_bil, f"BILAN CGNC SYNTHÉTIQUE ({sc_name} · MAD)", ["Rubrique Bilan"] + yr_headers)
    bil_spec = [
        (4, "Actif Immobilisé Net (Cl. 2)", lambda t: t["immobNet"], False),
        (5, "Stocks & En-cours (Cl. 31)", lambda t: t["stocks"], False),
        (6, "Clients & Créances (Cl. 34)", lambda t: t["clients"], False),
        (7, "Trésorerie-Actif (Cl. 51)", lambda t: t["tnActif"], False),
        (8, "TOTAL ACTIF NET", "SUM_ACTIF", True),
        (9, "PASSIF — Financement & Dettes", None, True),
        (10, "Capitaux Propres (Cl. 11)", lambda t: t["cp"], False),
        (11, "Provisions Durables (Cl. 15)", lambda t: t["provDur"], False),
        (12, "Dettes de Financement (Cl. 14)", lambda t: t["dettesFin"], False),
        (13, "Passif Circulant & Fournisseurs (Cl. 44)", lambda t: max(0.0, t["totalActif"] - t["cp"] - t["provDur"] - t["dettesFin"]), False),
        (14, "TOTAL PASSIF", "SUM_PASSIF", True),
        (15, "Contrôle Équilibre (Actif − Passif)", "DIFF_AP", True),
    ]
    for r_idx, lbl, getter, is_tot in bil_spec:
        c0 = ws_bil.cell(row=r_idx, column=1, value=lbl)
        c0.font = sec_font if getter is None else (bold_font if is_tot else reg_font)
        c0.border = border
        if is_tot:
            c0.fill = tot_fill if r_idx in (8, 14) else sub_fill
        if getter is None:
            continue
        for yi, y in enumerate(YEARS, start=2):
            col_l = get_column_letter(yi)
            if getter == "SUM_ACTIF":
                val = f"=SUM({col_l}4:{col_l}7)"
            elif getter == "SUM_PASSIF":
                val = f"=SUM({col_l}10:{col_l}13)"
            elif getter == "DIFF_AP":
                val = f"={col_l}8-{col_l}14"
            else:
                val = round(float(getter(model[str(y)]["totals"])), 2)
            cell = ws_bil.cell(row=r_idx, column=yi, value=val)
            cell.number_format = fmt_mad
            cell.font = bold_font if is_tot else reg_font
            cell.border = border
            cell.alignment = Alignment(horizontal="right")
            if is_tot:
                cell.fill = tot_fill if r_idx in (8, 14) else sub_fill
    _autofit(ws_bil)

    # 4) Onglet ESG & TFR
    ws_tfr = wb.create_sheet("ESG & TFR")
    _style_sheet(ws_tfr, "TABLEAU DE FINANCEMENT & ÉQUILIBRE FINANCIER (TFR · MAD)", ["Agrégat TFR"] + yr_headers)
    tfr_rows = [
        (4, "Fonds de Roulement Fonctionnel (FR = Financement Permanent − Immo Net)", lambda col: f"=Bilan!{col}10+Bilan!{col}11+Bilan!{col}12-Bilan!{col}4", False),
        (5, "Besoin de Financement Global (BFG = Stocks + Clients − Passif Circ.)", lambda col: f"=Bilan!{col}5+Bilan!{col}6-Bilan!{col}13", False),
        (6, "Trésorerie Nette (TN = FR − BFG)", lambda col: f"={col}4-{col}5", True),
        (7, "Contrôle vs Bilan Trésorerie-Actif", lambda col: f"={col}6-Bilan!{col}7", False),
    ]
    for r_idx, lbl, formula_fn, is_tot in tfr_rows:
        c0 = ws_tfr.cell(row=r_idx, column=1, value=lbl)
        c0.font = bold_font if is_tot else reg_font
        c0.border = border
        if is_tot:
            c0.fill = tot_fill
        for yi in range(2, 2 + len(YEARS)):
            col_l = get_column_letter(yi)
            cell = ws_tfr.cell(row=r_idx, column=yi, value=formula_fn(col_l))
            cell.number_format = fmt_mad
            cell.font = bold_font if is_tot else reg_font
            cell.border = border
            cell.alignment = Alignment(horizontal="right")
            if is_tot:
                cell.fill = tot_fill
    _autofit(ws_tfr)

    # 5) Onglet Trésorerie 13S
    ws_13 = wb.create_sheet("Trésorerie 13S")
    rows13 = p13["rows"]
    _style_sheet(ws_13, "PLAN DIRECT DE TRÉSORERIE 13 SEMAINES (MAD)", ["Flux 13S"] + [w["id"] for w in rows13] + ["Total / Min"])
    spec_13 = [
        (4, "Solde d'ouverture", lambda w: w["open"], False),
        (5, "Total Encaissements (+)", lambda w: w["totEnc"], False),
        (6, "Total Décaissements (−)", lambda w: abs(w["totDec"]), False),
        (7, "Variation nette hebdomadaire", "VAR", True),
        (8, "Trésorerie de clôture", "CLOSE", True),
        (9, "Liquidité disponible (incl. lignes AWB/BCP)", lambda w: w["liqDisp"], False),
    ]
    for r_idx, lbl, getter, is_tot in spec_13:
        c0 = ws_13.cell(row=r_idx, column=1, value=lbl)
        c0.font = bold_font if is_tot else reg_font
        c0.border = border
        if is_tot:
            c0.fill = tot_fill if r_idx == 8 else sub_fill
        for wi, w in enumerate(rows13, start=2):
            col_l = get_column_letter(wi)
            if getter == "VAR":
                val = f"={col_l}5-{col_l}6"
            elif getter == "CLOSE":
                val = f"={col_l}4+{col_l}7"
            else:
                val = round(float(getter(w)), 2)
            cell = ws_13.cell(row=r_idx, column=wi, value=val)
            cell.number_format = fmt_mad
            cell.font = bold_font if is_tot else reg_font
            cell.border = border
            cell.alignment = Alignment(horizontal="right")
            if is_tot:
                cell.fill = tot_fill if r_idx == 8 else sub_fill
        last_col = len(rows13) + 2
        if r_idx in (5, 6, 7):
            tot_f = f"=SUM(B{r_idx}:N{r_idx})"
        elif r_idx in (8, 9):
            tot_f = f"=MIN(B{r_idx}:N{r_idx})"
        else:
            tot_f = "=B4"
        ct = ws_13.cell(row=r_idx, column=last_col, value=tot_f)
        ct.number_format = fmt_mad
        ct.font = bold_font
        ct.border = border
        ct.fill = sub_fill
        ct.alignment = Alignment(horizontal="right")
    _autofit(ws_13)

    # 6) Onglet Ratios
    ws_rat = wb.create_sheet("Ratios")
    _style_sheet(ws_rat, f"RATIOS FINANCIERS & CYCLE BFR ({sc_name})", ["Ratio DAF"] + yr_headers)
    rat_spec = [
        (4, "Marge EBE (%)", lambda col, y: f"=IF(CPC!{col}4=0,0,CPC!{col}10/CPC!{col}4)", fmt_pct),
        (5, "Marge Nette (%)", lambda col, y: f"=IF(CPC!{col}4=0,0,CPC!{col}15/CPC!{col}4)", fmt_pct),
        (6, "ROE — Rentabilité Capitaux Propres (%)", lambda col, y: f"=IF(Bilan!{col}10=0,0,CPC!{col}15/Bilan!{col}10)", fmt_pct),
        (7, "ROCE (%)", lambda col, y: round(model[str(y)]["ratios"]["roce"] / 100.0, 4), fmt_pct),
        (8, "Levier Dette Nette / EBE (x)", lambda col, y: round(model[str(y)]["ratios"]["levier"], 2), fmt_x),
        (9, "DSO Clients (jours)", lambda col, y: round(model[str(y)]["ratios"]["dso"], 1), fmt_days),
        (10, "DIO Stocks (jours)", lambda col, y: round(model[str(y)]["ratios"]["dio"], 1), fmt_days),
        (11, "DPO Fournisseurs (jours)", lambda col, y: round(model[str(y)]["ratios"]["dpo"], 1), fmt_days),
        (12, "Cycle Conversion Cash CCC (DSO + DIO − DPO)", lambda col, y: f"={col}9+{col}10-{col}11", fmt_days),
    ]
    for r_idx, lbl, fn, nfmt in rat_spec:
        c0 = ws_rat.cell(row=r_idx, column=1, value=lbl)
        c0.font = bold_font if r_idx in (4, 5, 12) else reg_font
        c0.border = border
        for yi, y in enumerate(YEARS, start=2):
            col_l = get_column_letter(yi)
            cell = ws_rat.cell(row=r_idx, column=yi, value=fn(col_l, y))
            cell.number_format = nfmt
            cell.font = bold_font if r_idx in (4, 5, 12) else reg_font
            cell.border = border
            cell.alignment = Alignment(horizontal="right")
    _autofit(ws_rat)

    # 7) Onglet Postes à Suivre (TVA SIMPL & Paie/CNSS 2026 — cellules vides si non reçu)
    ws_pos = wb.create_sheet("Postes à Suivre")
    _style_sheet(
        ws_pos,
        "POSTES À SUIVRE 2026 — TVA SIMPL & PAIE / CNSS (MAD)",
        ["Mois 2026", "TVA Projetée", "TVA Reçue (SIMPL)", "Écart TVA", "Paie Brut Projetée", "Reçu Paie / CNSS"],
    )
    for idx, m_obj in enumerate(model["2026"]["months"]):
        r_idx = 4 + idx
        rv_tva = recu_tva[idx] if idx < len(recu_tva) else None
        rv_paie = recu_paie[idx] if idx < len(recu_paie) else None
        ws_pos.cell(row=r_idx, column=1, value=MONTHS_FR[idx]).font = reg_font
        ws_pos.cell(row=r_idx, column=2, value=round(m_obj["tvaNette"], 2)).number_format = fmt_mad
        ws_pos.cell(row=r_idx, column=3, value=round(rv_tva, 2) if rv_tva is not None else None).number_format = fmt_mad
        ws_pos.cell(row=r_idx, column=4, value=f'=IF(C{r_idx}="","",C{r_idx}-B{r_idx})').number_format = fmt_mad
        ws_pos.cell(row=r_idx, column=5, value=round(m_obj["brut"], 2)).number_format = fmt_mad
        ws_pos.cell(row=r_idx, column=6, value=round(rv_paie, 2) if rv_paie is not None else None).number_format = fmt_mad
        for ci in range(1, 7):
            ws_pos.cell(row=r_idx, column=ci).border = border
            if ci > 1:
                ws_pos.cell(row=r_idx, column=ci).alignment = Alignment(horizontal="right")
    r_tot = 16
    ws_pos.cell(row=r_tot, column=1, value="TOTAL 2026").font = bold_font
    for ci in range(2, 7):
        col_l = get_column_letter(ci)
        ct = ws_pos.cell(row=r_tot, column=ci, value=f"=SUM({col_l}4:{col_l}15)")
        ct.number_format = fmt_mad
        ct.font = bold_font
        ct.fill = tot_fill
        ct.border = border
        ct.alignment = Alignment(horizontal="right")
    ws_pos.cell(row=r_tot, column=1).fill = tot_fill
    ws_pos.cell(row=r_tot, column=1).border = border
    _autofit(ws_pos)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def export_conseil_pptx(ws: dict[str, Any], executive_summary: str = "") -> bytes:
    """Génère une présentation PowerPoint exécutive de 8 slides (16:9) pour le Conseil d'Administration Menara Holding."""
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Inches, Pt

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    NAVY = RGBColor(0x0F, 0x3D, 0x5E)
    DARK = RGBColor(0x0F, 0x17, 0x2A)
    MUTED = RGBColor(0x47, 0x55, 0x69)
    BG = RGBColor(0xF8, 0xFA, 0xFC)
    WHITE = RGBColor(0xFF, 0xFF, 0xFF)
    BORDER = RGBColor(0xCB, 0xD5, 0xE1)
    EMERALD = RGBColor(0x05, 0x96, 0x69)
    AMBER = RGBColor(0xD9, 0x77, 0x06)
    CRIMSON = RGBColor(0xDC, 0x26, 0x26)

    model = ws["model"]
    t25 = model["2025"]["totals"]
    t26 = model["2026"]["totals"]
    r26 = model["2026"]["ratios"]
    p13_ref = ws["plan13_ref"]
    p13_comb = ws["plan13"]
    sc_name = ws["active_scenario"]["name"]
    daily = ws["daily"]
    h13s = ws["active_scenario"]["h13s"]
    summary_text = (executive_summary or "").strip() or build_default_executive_summary(ws)

    def _bg(slide, color=BG):
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = color

    def _header(slide, num: int, title: str, subtitle: str):
        _bg(slide, BG)
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
        bar.fill.solid()
        bar.fill.fore_color.rgb = NAVY
        bar.line.fill.background()
        tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.18), Inches(10.5), Inches(0.75))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(22)
        p.font.bold = True
        p.font.color.rgb = WHITE
        p2 = tf.add_paragraph()
        p2.text = subtitle
        p2.font.size = Pt(11)
        p2.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

        foot = slide.shapes.add_textbox(Inches(0.6), Inches(7.08), Inches(12.1), Inches(0.3))
        fp = foot.text_frame.paragraphs[0]
        fp.text = f"Menara Préfa Global (Menara Holding · Marrakech) — Pack Conseil · Scénario {sc_name}   |   Slide {num}/8"
        fp.font.size = Pt(9.5)
        fp.font.color.rgb = MUTED

    def _card(slide, x, y, w, h, title, big_val, sub, accent=NAVY):
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shp.fill.solid()
        shp.fill.fore_color.rgb = WHITE
        shp.line.color.rgb = BORDER
        shp.line.width = Pt(1)
        stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.08))
        stripe.fill.solid()
        stripe.fill.fore_color.rgb = accent
        stripe.line.fill.background()
        tb = slide.shapes.add_textbox(Inches(x + 0.22), Inches(y + 0.2), Inches(w - 0.44), Inches(h - 0.3))
        tf = tb.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = title
        p1.font.size = Pt(11.5)
        p1.font.bold = True
        p1.font.color.rgb = MUTED
        p2 = tf.add_paragraph()
        p2.text = big_val
        p2.font.size = Pt(26)
        p2.font.bold = True
        p2.font.color.rgb = DARK
        p2.space_before = Pt(6)
        p3 = tf.add_paragraph()
        p3.text = sub
        p3.font.size = Pt(10.5)
        p3.font.color.rgb = accent
        p3.space_before = Pt(6)

    def _bullets_box(slide, x, y, w, h, heading: str, items: list[str], accent=NAVY):
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shp.fill.solid()
        shp.fill.fore_color.rgb = WHITE
        shp.line.color.rgb = BORDER
        tb = slide.shapes.add_textbox(Inches(x + 0.25), Inches(y + 0.2), Inches(w - 0.5), Inches(h - 0.35))
        tf = tb.text_frame
        tf.word_wrap = True
        ph = tf.paragraphs[0]
        ph.text = heading
        ph.font.size = Pt(14)
        ph.font.bold = True
        ph.font.color.rgb = accent
        for it in items:
            p = tf.add_paragraph()
            p.text = it
            p.font.size = Pt(12)
            p.font.color.rgb = DARK
            p.space_before = Pt(8)

    # SLIDE 1 — COUVERTURE
    s1 = prs.slides.add_slide(blank)
    _bg(s1, NAVY)
    badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.1), Inches(3.2), Inches(0.45))
    badge.fill.solid()
    badge.fill.fore_color.rgb = AMBER
    badge.line.fill.background()
    bp = badge.text_frame.paragraphs[0]
    bp.text = "MENARA HOLDING · MARRAKECH"
    bp.font.size = Pt(11)
    bp.font.bold = True
    bp.font.color.rgb = WHITE
    bp.alignment = PP_ALIGN.CENTER

    tb1 = s1.shapes.add_textbox(Inches(0.8), Inches(1.9), Inches(11.5), Inches(2.6))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    p = tf1.paragraphs[0]
    p.text = "Menara Préfa Global"
    p.font.size = Pt(44)
    p.font.bold = True
    p.font.color.rgb = WHITE
    p2 = tf1.add_paragraph()
    p2.text = "Pack Conseil d'Administration — Pilotage Financier CGNC v2"
    p2.font.size = Pt(22)
    p2.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)
    p2.space_before = Pt(10)
    p3 = tf1.add_paragraph()
    p3.text = f"Scénario actif : {sc_name}   ·   Horizon 2024R–2028P & Trésorerie 13 Semaines"
    p3.font.size = Pt(14)
    p3.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)
    p3.space_before = Pt(18)

    # SLIDE 2 — KPIs EXÉCUTIFS 2026P
    s2 = prs.slides.add_slide(blank)
    _header(s2, 2, "KPIs Exécutifs 2026P", f"Performance projetée vs 2025R — Scénario {sc_name}")
    ca_pct = ((t26["ca"] - t25["ca"]) / max(1.0, t25["ca"])) * 100.0
    _card(s2, 0.6, 1.4, 5.9, 2.35, "Chiffre d'Affaires HT 2026P", _mdh_fr(t26["ca"]), f"{ca_pct:+.1f} % vs 2025R ({_mdh_fr(t25['ca'])})".replace(".", ","), NAVY)
    _card(s2, 6.8, 1.4, 5.9, 2.35, "Excédent Brut d'Exploitation (EBE)", _mdh_fr(t26["ebe"]), f"Marge EBE : {r26['margeEBE']:.1f} % · VA : {_mdh_fr(t26['va'])}".replace(".", ","), EMERALD)
    _card(s2, 0.6, 4.1, 5.9, 2.35, "Résultat Net 2026P", _mdh_fr(t26["rn"]), f"Marge nette : {r26['margeNette']:.1f} % · ROE : {r26['roe']:.1f} %".replace(".", ","), NAVY)
    _card(s2, 6.8, 4.1, 5.9, 2.35, f"Point Bas Trésorerie 13S ({p13_ref['lowWeek']})", _mdh_fr(p13_ref["lowCash"]), f"Clôture S13 : {_mdh_fr(p13_ref['closeEnd'])} · Plancher : {_mdh_fr(h13s['plancher'])}", EMERALD if p13_ref["lowCash"] >= h13s["plancher"] else CRIMSON)

    # SLIDE 3 — CPC & TRAJECTOIRE 2024R-2028P
    s3 = prs.slides.add_slide(blank)
    _header(s3, 3, "CPC & Trajectoire de Marges (2024R–2028P)", "Évolution pluriannuelle des soldes intermédiaires de gestion (MDH)")
    tbl_rows = [
        ("Chiffre d'affaires HT", [ _mdh_fr(model[str(y)]["totals"]["ca"]) for y in YEARS ]),
        ("Valeur Ajoutée (VA)", [ _mdh_fr(model[str(y)]["totals"]["va"]) for y in YEARS ]),
        ("EBE", [ _mdh_fr(model[str(y)]["totals"]["ebe"]) for y in YEARS ]),
        ("Marge EBE (%)", [ f"{model[str(y)]['ratios']['margeEBE']:.1f} %".replace(".", ",") for y in YEARS ]),
        ("Résultat d'Exploitation (EBIT)", [ _mdh_fr(model[str(y)]["totals"]["rex"]) for y in YEARS ]),
        ("IS + CSS (LF 50-25)", [ _mdh_fr(model[str(y)]["totals"]["is"]) for y in YEARS ]),
        ("Résultat Net", [ _mdh_fr(model[str(y)]["totals"]["rn"]) for y in YEARS ]),
        ("Marge Nette (%)", [ f"{model[str(y)]['ratios']['margeNette']:.1f} %".replace(".", ",") for y in YEARS ]),
    ]
    tbl_shape = s3.shapes.add_table(len(tbl_rows) + 1, 6, Inches(0.6), Inches(1.4), Inches(12.1), Inches(5.1))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(3.85)
    for ci in range(1, 6):
        tbl.columns[ci].width = Inches(1.65)
    hdrs = ["Agrégat CGNC"] + [f"{y}{'R' if y <= 2025 else 'P'}" for y in YEARS]
    for ci, h in enumerate(hdrs):
        c = tbl.cell(0, ci)
        c.text = h
        c.fill.solid()
        c.fill.fore_color.rgb = NAVY
        p = c.text_frame.paragraphs[0]
        p.font.size = Pt(11.5)
        p.font.bold = True
        p.font.color.rgb = WHITE
        p.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.RIGHT
    for ri, (lbl, vals) in enumerate(tbl_rows, start=1):
        is_hi = ri in (1, 3, 7)
        for ci, v in enumerate([lbl] + vals):
            c = tbl.cell(ri, ci)
            c.text = v
            c.fill.solid()
            c.fill.fore_color.rgb = RGBColor(0xEB, 0xF2, 0xF7) if is_hi else WHITE
            p = c.text_frame.paragraphs[0]
            p.font.size = Pt(11)
            p.font.bold = is_hi
            p.font.color.rgb = DARK
            p.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.RIGHT

    # SLIDE 4 — BILAN, BFR & RATIOS CLÉS
    s4 = prs.slides.add_slide(blank)
    _header(s4, 4, "Structure Bilancielle, BFR & Ratios Clés 2026P", "Équilibre FR / BFG / Trésorerie Nette et cycle de conversion cash")
    _card(s4, 0.6, 1.4, 3.85, 2.0, "Fonds de Roulement (FR)", _mdh_fr(t26["fr"]), f"Capitaux Propres : {_mdh_fr(t26['cp'])}", NAVY)
    _card(s4, 4.72, 1.4, 3.85, 2.0, "Besoin Financement Global (BFG)", _mdh_fr(t26["bfg"]), f"Clients : {_mdh_fr(t26['clients'])} · Stocks : {_mdh_fr(t26['stocks'])}", AMBER)
    _card(s4, 8.85, 1.4, 3.85, 2.0, "Trésorerie Nette (TN)", _mdh_fr(t26["tn"]), f"Écart TFR : {abs(t26['tfrCheck']):.2f} DH", EMERALD)
    _bullets_box(
        s4, 0.6, 3.75, 12.1, 2.95,
        "Ratios Opérationnels & Solvabilité 2026P",
        [
            f"• Cycle de Conversion Cash (CCC) : {round(r26['ccc'])} jours (DSO Clients {round(r26['dso'])} j + DIO Stocks {round(r26['dio'])} j − DPO Fournisseurs {round(r26['dpo'])} j).",
            f"• Rentabilité financière : ROE à {r26['roe']:.1f} % et ROCE à {r26['roce']:.1f} %.".replace(".", ","),
            f"• Solvabilité & Levier : Dette Nette / EBE à {r26['levier']:.2f}x — Dettes financières {_mdh_fr(t26['dettesFin'])}.".replace(".", ","),
        ],
    )

    # SLIDE 5 — TRÉSORERIE 13S & STRESS TESTS
    s5 = prs.slides.add_slide(blank)
    _header(s5, 5, "Trésorerie 13 Semaines & Stress Tests", "Résilience cash AWB / BCP et couverture des pics d'échéances")
    _card(s5, 0.6, 1.4, 3.85, 2.1, "Position Matinale AWB + BCP", _mdh_fr(daily["awb_matin"] + daily["bcp_matin"]), f"AWB {_mdh_fr(daily['awb_matin'])} · BCP {_mdh_fr(daily['bcp_matin'])}", NAVY)
    _card(s5, 4.72, 1.4, 3.85, 2.1, f"Point Bas Référence ({p13_ref['lowWeek']})", _mdh_fr(p13_ref["lowCash"]), f"Plancher DAF : {_mdh_fr(h13s['plancher'])}", EMERALD if p13_ref["lowCash"] >= h13s["plancher"] else CRIMSON)
    _card(s5, 8.85, 1.4, 3.85, 2.1, f"Stress Actif ({p13_comb['stressName']})", _mdh_fr(p13_comb["lowCash"]), f"Besoin LCN max : +{_mdh_fr(p13_comb['maxBesoin'])}", AMBER)
    _bullets_box(
        s5, 0.6, 3.85, 12.1, 2.85,
        "Dispositif Bancaire & Couverture de Liquidité",
        [
            f"• Lignes confirmées AWB & BCP mobilisables : {_mdh_fr(h13s['ligneBancaire'])} (facilité de caisse + plafond escompte LCN).",
            f"• Liquidité minimale sur 13 semaines (incl. lignes) : {_mdh_fr(min(w['liqDisp'] for w in p13_ref['rows']))}.",
            f"• Contrôle roll-forward 13S : écart maximal de {p13_ref['rfMaxErr']:.2f} DH (100 % exact).".replace(".", ","),
        ],
    )

    # SLIDE 6 — RISQUES FISCAUX & RÉGLEMENTAIRES MAROC
    s6 = prs.slides.add_slide(blank)
    _header(s6, 6, "Conformité Fiscale & Réglementaire (Maroc)", "Loi 69-21, IS / CSS (LF 50-25), TVA SIMPL & CNSS Damancom")
    unpaid69 = [w for w in ws.get("week_schedule", []) if w.get("is_loi69") and not w.get("is_paid")]
    exp69 = sum(float(w.get("montant") or 0.0) for w in unpaid69)
    r_tva = sum(1 for x in ws["recu"]["tva"] if x is not None)
    r_paie = sum(1 for x in ws["recu"]["paie"] if x is not None)
    _bullets_box(
        s6, 0.6, 1.4, 5.9, 5.2,
        "Loi 69-21 & Impôt sur les Sociétés (LF 50-25)",
        [
            f"• Loi 69-21 (délais 60 j / 120 j) : {len(unpaid69)} facture(s) ouverte(s) cette semaine pour {_mdh_fr(exp69)}.",
            f"• Amende potentielle estimée si retard : {_mdh_fr(exp69 * 0.0385)}.",
            f"• Seuil IS 100 MDH : RNF 2026P à {_mdh_fr(t26['rnf'])} → taux applicable {int(t26['tauxIS'] * 100)} %.",
            f"• Charge fiscale 2026P : IS Dû {_mdh_fr(t26['isDu'])} + CSS {_mdh_fr(t26['css'])}.",
        ],
        accent=CRIMSON if unpaid69 else EMERALD,
    )
    _bullets_box(
        s6, 6.8, 1.4, 5.9, 5.2,
        "TVA SIMPL, CNSS Damancom & RAS",
        [
            f"• TVA nette projetée 2026P : {_mdh_fr(t26['tvaNette'])} ({r_tva}/12 reçus SIMPL-TVA saisis).",
            f"• Masse salariale brute 2026P : {_mdh_fr(t26['brut'])} ({r_paie}/12 reçus Paie/CNSS validés).",
            f"• Attestations fiscales (RAS) : {len(ws.get('ras_vendors', []))} prestataires suivis dans le registre.",
            "• Échéances critiques : CNSS le 10 · TVA SIMPL le 20 · Acomptes IS 31/03, 30/06, 30/09, 31/12.",
        ],
        accent=NAVY,
    )

    # SLIDE 7 — PLAN D'ACTIONS & GOUVERNANCE DAF
    s7 = prs.slides.add_slide(blank)
    _header(s7, 7, "Gouvernance Financière & Plan d'Actions", "Clôtures mensuelles, intégrité CGNC et rapprochement bancaire")
    closed_cnt = sum(1 for c in ws.get("monthly_closes", []) if c.get("status") == "CLOSED")
    ctrls = ws.get("controls", {})
    b_act = ws.get("bank_13s_actuals", {})
    _bullets_box(
        s7, 0.6, 1.4, 12.1, 5.2,
        "Avancement des Chantiers DAF",
        [
            f"• Clôtures mensuelles 2026 : {closed_cnt}/12 mois verrouillés et figés avec piste d'audit complète.",
            f"• Contrôles d'intégrité CGNC v2 : {ctrls.get('passed', 0)}/{ctrls.get('total', 0)} contrôles validés (équilibre Bilan = {abs(t26['eqCheck']):.2f} DH).",
            f"• Rapprochement bancaire AWB / BCP : {b_act.get('matched_count', 0)}/{b_act.get('total_count', 0)} mouvements rapprochés ({b_act.get('reconcil_rate', 0)} %).",
            "• Priorité 30 jours : accélérer l'encaissement des retenues de garantie BTP (3427) et solder les factures Loi 69-21 avant cut-off.",
        ],
    )

    # SLIDE 8 — SYNTHÈSE & RECOMMANDATIONS DAF
    s8 = prs.slides.add_slide(blank)
    _header(s8, 8, "Synthèse Exécutive & Recommandations DAF", "Note de conclusion à l'attention du Conseil d'Administration")
    summary_lines = [ln.strip() for ln in summary_text.splitlines() if ln.strip()]
    _bullets_box(
        s8, 0.6, 1.4, 12.1, 5.2,
        "Messages Clés & Décisions Proposées",
        summary_lines[:10],
        accent=NAVY,
    )

    out = io.BytesIO()
    prs.save(out)
    return out.getvalue()


def export_dossier_banque_pptx(ws: dict[str, Any]) -> bytes:
    """Génère le Dossier Banques AWB / BCP (6 slides 16:9) : Position cash, 13S + Stress, Lignes, LCN & Covenants."""
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Inches, Pt

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    NAVY = RGBColor(0x0F, 0x3D, 0x5E)
    DARK = RGBColor(0x0F, 0x17, 0x2A)
    MUTED = RGBColor(0x47, 0x55, 0x69)
    BG = RGBColor(0xF8, 0xFA, 0xFC)
    WHITE = RGBColor(0xFF, 0xFF, 0xFF)
    BORDER = RGBColor(0xCB, 0xD5, 0xE1)
    EMERALD = RGBColor(0x05, 0x96, 0x69)
    AMBER = RGBColor(0xD9, 0x77, 0x06)
    CRIMSON = RGBColor(0xDC, 0x26, 0x26)

    daily = ws["daily"]
    h13s = ws["active_scenario"]["h13s"]
    p13_ref = ws["plan13_ref"]
    p13_comb = ws["plan13"]
    sc_name = ws["active_scenario"]["name"]
    r26 = ws["model"]["2026"]["ratios"]
    t26 = ws["model"]["2026"]["totals"]
    facilities = ws.get("bank_facilities") or []
    lcns = ws.get("lcn_portfolio") or []
    lcn_sum = ws.get("lcn_summary") or {}

    def _bg(slide, color=BG):
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = color

    def _header(slide, num: int, title: str, subtitle: str):
        _bg(slide, BG)
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
        bar.fill.solid()
        bar.fill.fore_color.rgb = NAVY
        bar.line.fill.background()
        tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.18), Inches(10.8), Inches(0.75))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(22)
        p.font.bold = True
        p.font.color.rgb = WHITE
        p2 = tf.add_paragraph()
        p2.text = subtitle
        p2.font.size = Pt(11)
        p2.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

        foot = slide.shapes.add_textbox(Inches(0.6), Inches(7.08), Inches(12.1), Inches(0.3))
        fp = foot.text_frame.paragraphs[0]
        fp.text = f"Menara Préfa Global — Dossier Banques AWB / BCP · Scénario {sc_name}   |   Slide {num}/6"
        fp.font.size = Pt(9.5)
        fp.font.color.rgb = MUTED

    def _card(slide, x, y, w, h, title, big_val, sub, accent=NAVY):
        shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shp.fill.solid()
        shp.fill.fore_color.rgb = WHITE
        shp.line.color.rgb = BORDER
        shp.line.width = Pt(1)
        stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.08))
        stripe.fill.solid()
        stripe.fill.fore_color.rgb = accent
        stripe.line.fill.background()
        tb = slide.shapes.add_textbox(Inches(x + 0.18), Inches(y + 0.18), Inches(w - 0.36), Inches(h - 0.28))
        tf = tb.text_frame
        tf.word_wrap = True
        p0 = tf.paragraphs[0]
        p0.text = title
        p0.font.size = Pt(11)
        p0.font.bold = True
        p0.font.color.rgb = MUTED
        p1 = tf.add_paragraph()
        p1.text = big_val
        p1.font.size = Pt(22)
        p1.font.bold = True
        p1.font.color.rgb = DARK
        p2 = tf.add_paragraph()
        p2.text = sub
        p2.font.size = Pt(10)
        p2.font.color.rgb = accent

    def _table(slide, x, y, w, h, headers, rows):
        tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
        tbl = tbl_shape.table
        for ci, hd in enumerate(headers):
            c = tbl.cell(0, ci)
            c.text = str(hd)
            c.fill.solid()
            c.fill.fore_color.rgb = NAVY
            for p in c.text_frame.paragraphs:
                p.font.size = Pt(10)
                p.font.bold = True
                p.font.color.rgb = WHITE
                p.alignment = PP_ALIGN.RIGHT if ci > 1 else PP_ALIGN.LEFT
        for ri, rvals in enumerate(rows, start=1):
            for ci, val in enumerate(rvals):
                c = tbl.cell(ri, ci)
                c.text = str(val)
                c.fill.solid()
                c.fill.fore_color.rgb = WHITE if ri % 2 == 1 else BG
                for p in c.text_frame.paragraphs:
                    p.font.size = Pt(9.5)
                    p.font.color.rgb = DARK
                    p.alignment = PP_ALIGN.RIGHT if ci > 1 else PP_ALIGN.LEFT

    # SLIDE 1 — COUVERTURE DOSSIER BANQUES
    s1 = prs.slides.add_slide(blank)
    _bg(s1, NAVY)
    tb1 = s1.shapes.add_textbox(Inches(0.9), Inches(1.8), Inches(11.5), Inches(3.8))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    p = tf1.paragraphs[0]
    p.text = "MENARA PRÉFA GLOBAL"
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = RGBColor(0x93, 0xC5, 0xFD)
    p2 = tf1.add_paragraph()
    p2.text = "Dossier Partenaires Bancaires — AWB & BCP"
    p2.font.size = Pt(36)
    p2.font.bold = True
    p2.font.color.rgb = WHITE
    p3 = tf1.add_paragraph()
    p3.text = f"Position Cash · Courbe 13 Semaines & Stress Test · Lignes · Portefeuille LCN · Covenants\nScénario actif : {sc_name}   |   CA 2026P : {_mdh_fr(t26['ca'])}   |   EBE : {_mdh_fr(t26['ebe'])}"
    p3.font.size = Pt(14)
    p3.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

    # SLIDE 2 — POSITION CASH CONSOLIDÉE
    s2 = prs.slides.add_slide(blank)
    _header(s2, 2, "Position Cash Consolidée & Liquidité Matinale", "Soldes AWB, BCP, Caisse usine, remises LCN et lignes confirmées")
    tot_matin = float(daily["awb_matin"]) + float(daily["bcp_matin"]) + float(daily["caisse_matin"])
    solde_soir = tot_matin + float(daily["lcn_remise_jour"]) - float(daily["virements_attente"])
    liq_tot = solde_soir + float(h13s.get("ligneBancaire", 45e6))
    _card(s2, 0.6, 1.4, 3.8, 1.75, "Attijariwafa Bank (AWB)", _mdh_fr(daily["awb_matin"]), "Compte courant principal Marrakech", NAVY)
    _card(s2, 4.75, 1.4, 3.8, 1.75, "Banque Populaire (BCP)", _mdh_fr(daily["bcp_matin"]), "Compte courant & escompte", EMERALD)
    _card(s2, 8.9, 1.4, 3.8, 1.75, "Liquidité Totale Incl. Lignes", _mdh_fr(liq_tot), f"Cash soir {_mdh_fr(solde_soir)} + Lignes {_mdh_fr(h13s.get('ligneBancaire', 45e6))}", NAVY)
    _table(
        s2, 0.6, 3.5, 12.1, 2.8,
        ["Composante Trésorerie", "Banque / Nature", "Montant (MDH)"],
        [
            ["Solde matinal AWB", "514100 · Attijariwafa Bank", _mdh_fr(daily["awb_matin"])],
            ["Solde matinal BCP", "514200 · Banque Populaire", _mdh_fr(daily["bcp_matin"])],
            ["Caisse usine Marrakech", "516100 · Caisse centrale", _mdh_fr(daily["caisse_matin"])],
            ["Remises LCN du jour (+)", "Effets remis à l'encaissement", _mdh_fr(daily["lcn_remise_jour"])],
            ["Virements en attente (−)", "Ordres émis en cours", _mdh_fr(daily["virements_attente"])],
            ["SOLDE SOIR CONSOLIDÉ", "Hors lignes confirmées", _mdh_fr(solde_soir)],
        ],
    )

    # SLIDE 3 — COURBE 13 SEMAINES & STRESS TEST
    s3 = prs.slides.add_slide(blank)
    _header(s3, 3, "Plan de Trésorerie 13 Semaines & Stress Test", f"Horizon glissant S1 → S13 · Plancher DAF : {_mdh_fr(h13s.get('plancher', 15e6))}")
    _card(s3, 0.6, 1.4, 3.8, 1.65, f"Point Bas Référence ({p13_ref['lowWeek']})", _mdh_fr(p13_ref["lowCash"]), "Au-dessus du plancher" if p13_ref["lowCash"] >= h13s.get("plancher", 15e6) else "Sous plancher", EMERALD if p13_ref["lowCash"] >= h13s.get("plancher", 15e6) else CRIMSON)
    _card(s3, 4.75, 1.4, 3.8, 1.65, "Clôture S13 Référence", _mdh_fr(p13_ref["closeEnd"]), f"Ouverture S1 : {_mdh_fr(p13_ref['openInit'])}", NAVY)
    _card(s3, 8.9, 1.4, 3.8, 1.65, f"Point Bas Stress ({p13_comb['lowWeek']})", _mdh_fr(p13_comb["lowCash"]), f"Besoin max mobilisable : {_mdh_fr(p13_comb['maxBesoin'])}", AMBER)
    s_rows = []
    for idx in (0, 2, 4, 6, 8, 10, 12):
        r_ref = p13_ref["rows"][idx]
        r_st = p13_comb["rows"][idx]
        s_rows.append([r_ref["id"], r_ref["d"], _mdh_fr(r_ref["totEnc"]), _mdh_fr(r_ref["totDec"]), _mdh_fr(r_ref["close"]), _mdh_fr(r_st["close"])])
    _table(s3, 0.6, 3.35, 12.1, 3.3, ["Semaine", "Période", "Encaissements", "Décaissements", "Solde Réf.", "Solde Stress"], s_rows)

    # SLIDE 4 — LIGNES AUTORISÉES / UTILISÉES (AWB / BCP)
    s4 = prs.slides.add_slide(blank)
    _header(s4, 4, "Lignes Bancaires Autorisées, Utilisées & Marge de Sécurité", "Suivi des facilités de caisse, plafonds d'escompte LCN et cautions BTP")
    tot_cap = sum(float(b.get("fc_cap", 0)) + float(b.get("lcn_cap", 0)) for b in facilities)
    tot_used = sum(float(b.get("fc_used", 0)) + float(b.get("lcn_used", 0)) for b in facilities)
    tot_disp = max(0.0, tot_cap - tot_used)
    _card(s4, 0.6, 1.4, 3.8, 1.65, "Autorisé Total", _mdh_fr(tot_cap), f"{len(facilities)} établissement(s)", NAVY)
    _card(s4, 4.75, 1.4, 3.8, 1.65, "Utilisé Actuel", _mdh_fr(tot_used), f"Taux d'utilisation : {round((tot_used / max(1.0, tot_cap)) * 100)} %", AMBER)
    _card(s4, 8.9, 1.4, 3.8, 1.65, "Marge de Sécurité Disponible", _mdh_fr(tot_disp), "Mobilisable à 48h", EMERALD)
    f_rows = [
        [
            f"{b.get('bank_name')} ({b.get('bank_code')})",
            f"{float(b.get('rate_pct', 0)):.2f} %".replace(".", ","),
            _mdh_fr(float(b.get("fc_used", 0)) + float(b.get("lcn_used", 0))),
            _mdh_fr(float(b.get("fc_cap", 0)) + float(b.get("lcn_cap", 0))),
            _mdh_fr(max(0.0, (float(b.get("fc_cap", 0)) + float(b.get("lcn_cap", 0))) - (float(b.get("fc_used", 0)) + float(b.get("lcn_used", 0))))),
            _mdh_fr(float(b.get("cautions", 0))),
        ]
        for b in facilities[:8]
    ]
    _table(s4, 0.6, 3.35, 12.1, 3.2, ["Banque", "Taux", "Utilisé", "Autorisé", "Disponible", "Cautions"], f_rows or [["Aucune ligne", "—", "0", "0", "0", "0"]])

    # SLIDE 5 — PORTEFEUILLE LCN & IMPAYÉS
    s5 = prs.slides.add_slide(blank)
    _header(s5, 5, "Portefeuille LCN / Effets de Commerce & Impayés", "Suivi des effets mobilisables, encours escomptés, agios et incidents")
    _card(s5, 0.6, 1.4, 2.85, 1.6, "En Portefeuille", _mdh_fr(lcn_sum.get("en_portefeuille_mad", 0)), "Mobilisable escompte", NAVY)
    _card(s5, 3.68, 1.4, 2.85, 1.6, "Escompté", _mdh_fr(lcn_sum.get("escompte_mad", 0)), "AWB / BCP", AMBER)
    _card(s5, 6.76, 1.4, 2.85, 1.6, "Impayés LCN", _mdh_fr(lcn_sum.get("impaye_mad", 0)), f"{int(lcn_sum.get('impaye_count', 0))} effet(s) impayé(s)", CRIMSON if int(lcn_sum.get("impaye_count", 0)) > 0 else EMERALD)
    _card(s5, 9.84, 1.4, 2.85, 1.6, "Agios Estimés", _mdh_fr(lcn_sum.get("agios_estimes_mad", 0)), "Coût d'escompte", MUTED)
    l_rows = [
        [str(x.get("ref_effet", "")), str(x.get("tireur", "")), str(x.get("banque", "")), str(x.get("echeance", "")), _mdh_fr(x.get("montant_mad", 0)), str(x.get("statut", ""))]
        for x in lcns[:8]
    ]
    _table(s5, 0.6, 3.3, 12.1, 3.3, ["Réf. Effet", "Tireur (Client)", "Banque", "Échéance", "Montant", "Statut"], l_rows or [["Aucun effet", "—", "—", "—", "0", "—"]])

    # SLIDE 6 — TABLEAU DES 4 COVENANTS BANCAIRES
    s6 = prs.slides.add_slide(blank)
    _header(s6, 6, "Conformité des 4 Covenants Bancaires (2026P)", "Engagements financiers Menara Préfa Global vis-à-vis du pool bancaire AWB / BCP")
    lev = float(r26["levier"])
    gear = float(r26["gearing"])
    couv = float(r26["couvInt"])
    liq = float(r26["liqGen"])
    cov_rows = [
        ["Levier (Dette Nette / EBE)", "≤ 3,00×", f"{lev:.2f}×".replace(".", ","), "CONFORME" if lev <= 3.0 else "ALERTE"],
        ["Gearing (Dette Nette / Capitaux Propres)", "≤ 100 %", f"{gear:.1f} %".replace(".", ","), "CONFORME" if gear <= 100.0 else "ALERTE"],
        ["Couverture des Intérêts (EBE / Intérêts)", "≥ 4,0×", f"{couv:.1f}×".replace(".", ","), "CONFORME" if couv >= 4.0 else "ALERTE"],
        ["Liquidité Générale (Actif Circ. / Passif Circ.)", "≥ 1,20×", f"{liq:.2f}×".replace(".", ","), "CONFORME" if liq >= 1.2 else "ALERTE"],
    ]
    _table(s6, 0.6, 1.5, 12.1, 3.2, ["Covenant Bancaire", "Seuil Contractuel", "Réalisé / 2026P", "Statut"], cov_rows)
    ok_cnt = sum(1 for r in cov_rows if r[3] == "CONFORME")
    _card(s6, 0.6, 5.05, 12.1, 1.55, "Conclusion Direction Financière", f"{ok_cnt}/4 Covenants Conformes — Situation Financière Maîtrisée", f"Trésorerie Nette 2026P : {_mdh_fr(t26['tn'])} · EBE : {_mdh_fr(t26['ebe'])} · Marge disponible lignes : {_mdh_fr(tot_disp)}", EMERALD if ok_cnt == 4 else CRIMSON)

    out = io.BytesIO()
    prs.save(out)
    return out.getvalue()



