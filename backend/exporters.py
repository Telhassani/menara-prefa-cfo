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

