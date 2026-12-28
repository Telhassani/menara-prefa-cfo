// Graphiques SVG UI v2 : niceTicks, Tooltips interactifs, 13S à 2 bandes synchronisées, TVA mensuelle
const MONTHS_FR = ['Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Juin', 'Juil', 'Août', 'Sep', 'Oct', 'Nov', 'Déc'];
const MINUS = '−';

export function niceTicks(minVal, maxVal, count = 4) {
  const span = Math.max(1e-6, maxVal - minVal);
  const rawStep = span / count;
  const mag = Math.pow(10, Math.floor(Math.log10(rawStep)));
  const norm = rawStep / mag;
  let niceNorm = 1;
  if (norm > 1 && norm <= 2) niceNorm = 2;
  else if (norm > 2 && norm <= 2.5) niceNorm = 2.5;
  else if (norm > 2.5 && norm <= 5) niceNorm = 5;
  else if (norm > 5) niceNorm = 10;
  const step = niceNorm * mag;
  const start = Math.floor(minVal / step) * step;
  const end = Math.ceil(maxVal / step) * step;
  const ticks = [];
  for (let v = start; v <= end + step * 0.001; v += step) {
    ticks.push(Math.abs(v) < 1e-9 ? 0 : Number(v.toFixed(6)));
  }
  return ticks;
}

// Registre global des tooltips SVG (réinitialisé à chaque renderMain)
if (!window.chartTip) {
  const store = {};
  let seq = 0;
  window.chartTip = {
    reset() {
      for (const k of Object.keys(store)) delete store[k];
      seq = 0;
      const el = document.getElementById('chartTooltip');
      if (el) { el.style.opacity = '0'; el.style.display = 'none'; }
    },
    reg(payload) {
      const id = 'ct' + (++seq);
      store[id] = payload;
      return id;
    },
    show(ev, id) {
      const d = store[id];
      const el = document.getElementById('chartTooltip');
      if (!d || !el) return;
      const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
      el.innerHTML =
        `<div class="font-bold mb-1.5" style="color:var(--foreground);">${esc(d.title)}</div>` +
        d.rows.map(r =>
          `<div class="flex items-center justify-between gap-4 py-0.5">` +
          `<span class="inline-flex items-center gap-1.5" style="color:var(--muted-foreground);">` +
          `${r.color ? `<span class="w-2 h-2 rounded-full shrink-0" style="background:${esc(r.color)};"></span>` : ''}${esc(r.lbl)}</span>` +
          `<span class="font-mono font-semibold" style="color:var(--foreground);">${esc(r.val)}</span></div>`
        ).join('');
      el.style.display = 'block';
      el.style.opacity = '1';
      this.move(ev);
      if (d.crossId) {
        const c = document.getElementById(d.crossId);
        if (c) c.style.opacity = '1';
      }
    },
    move(ev) {
      const el = document.getElementById('chartTooltip');
      if (!el || el.style.display !== 'block') return;
      const w = el.offsetWidth || 180;
      const h = el.offsetHeight || 90;
      let x = ev.clientX + 14;
      let y = ev.clientY - h / 2;
      if (x + w > window.innerWidth - 12) x = ev.clientX - w - 14;
      if (y < 12) y = 12;
      if (y + h > window.innerHeight - 12) y = window.innerHeight - h - 12;
      el.style.left = `${x}px`;
      el.style.top = `${y}px`;
    },
    hide(crossId) {
      const el = document.getElementById('chartTooltip');
      if (el) { el.style.opacity = '0'; el.style.display = 'none'; }
      if (crossId) {
        const c = document.getElementById(crossId);
        if (c) c.style.opacity = '0';
      }
    },
  };
}

export function sparkSVG(vals, color = 'var(--primary)') {
  const safe = vals && vals.length ? vals : [0, 0];
  const min = Math.min(...safe), max = Math.max(...safe), span = max - min || 1;
  const W = 76, H = 26, p = 3;
  const pts = safe.map((v, i) => `${(p + (i / Math.max(1, safe.length - 1)) * (W - p * 2)).toFixed(1)},${(p + (1 - (v - min) / span) * (H - p * 2)).toFixed(1)}`).join(' ');
  const lastX = W - p;
  const lastY = p + (1 - (safe[safe.length - 1] - min) / span) * (H - p * 2);
  return `<svg viewBox="0 0 ${W} ${H}" class="w-16 h-6 shrink-0" aria-hidden="true"><polyline points="${pts}" fill="none" stroke="${color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><circle cx="${lastX}" cy="${lastY.toFixed(1)}" r="2.6" fill="${color}"/></svg>`;
}

export function renderComboChartSVG(cols, fmtMoney, unit = 'MDH') {
  const data = cols.filter(c => !c.isTotal).map(c => {
    const ca = c.get('ca'), ebe = c.get('ebe'), rn = c.get('rn');
    return {
      label: c.label.replace(' 20', ' '),
      fullLabel: `${c.label}${c.tag ? ' · ' + c.tag : ''}`,
      isFocus: !!c.isFocus,
      ca, ebe,
      mEbe: ca ? (ebe / ca) * 100 : 0,
      mRN: ca ? (rn / ca) * 100 : 0,
    };
  });
  const W = 660, H = 246, pL = 56, pR = 46, pT = 18, pB = 34;
  const plotW = W - pL - pR, plotH = H - pT - pB;
  const scale = unit === 'MAD' ? 1 : unit === 'kMAD' ? 1e3 : 1e6;
  const maxBarScaled = Math.max(1, ...data.map(d => d.ca / scale));
  const yBarTicks = niceTicks(0, maxBarScaled * 1.08, 4);
  const barTop = yBarTicks[yBarTicks.length - 1];
  const yPctTicks = niceTicks(0, Math.max(40, ...data.map(d => d.mEbe)) * 1.08, 3);
  const pctTop = yPctTicks[yPctTicks.length - 1];

  const n = data.length, step = plotW / Math.max(1, n);
  const barW = Math.max(8, Math.min(28, step * 0.28));
  const yBar = v => pT + (1 - Math.max(0, v / scale) / barTop) * plotH;
  const yPct = v => pT + (1 - Math.max(0, v) / pctTop) * plotH;
  const skipLbl = n > 8 ? 2 : 1;

  const hits = data.map((d, i) => {
    const cx = pL + i * step + step / 2;
    const cId = `cxCombo_${i}`;
    const tId = window.chartTip.reg({
      title: d.fullLabel,
      crossId: cId,
      rows: [
        { color: 'var(--chart-1)', lbl: 'CA HT', val: fmtMoney(d.ca, true) },
        { color: 'var(--chart-2)', lbl: 'EBE (EBITDA)', val: fmtMoney(d.ebe, true) },
        { color: 'var(--chart-3)', lbl: 'Marge EBE', val: `${d.mEbe.toFixed(1).replace('.', ',')} %` },
        { color: 'var(--chart-4)', lbl: 'Marge Nette', val: `${d.mRN.toFixed(1).replace('.', ',')} %` },
      ],
    });
    return `<line id="${cId}" class="svg-crosshair" x1="${cx.toFixed(1)}" y1="${pT}" x2="${cx.toFixed(1)}" y2="${pT + plotH}" stroke="var(--primary)" stroke-dasharray="3 3" stroke-width="1.2"/>
            <rect class="svg-hit" x="${(pL + i * step).toFixed(1)}" y="${pT}" width="${step.toFixed(1)}" height="${plotH}" fill="transparent"
              onmouseenter="window.chartTip.show(event,'${tId}')" onclick="window.chartTip.show(event,'${tId}')" onmousemove="window.chartTip.move(event)" onmouseleave="window.chartTip.hide('${cId}')"/>`;
  }).join('');

  return `
    <div class="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs mb-2" style="color:var(--muted-foreground);">
      <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm" style="background:var(--chart-1);"></span>CA HT</span>
      <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm" style="background:var(--chart-2);"></span>EBE</span>
      <span class="inline-flex items-center gap-1.5"><span class="w-3.5 h-0.5 rounded" style="background:var(--chart-3);"></span>Marge EBE %</span>
      <span class="inline-flex items-center gap-1.5"><span class="w-3.5 border-t-2 border-dashed" style="border-color:var(--chart-4);"></span>Marge Nette %</span>
    </div>
    <svg viewBox="0 0 ${W} ${H}" class="w-full min-w-[540px] h-auto block" role="img" aria-label="Graphique combiné CA, EBE et marges">
      ${yBarTicks.map(t => {
        const y = pT + (1 - t / barTop) * plotH;
        const lbl = Math.round(t).toLocaleString('fr-FR');
        return `<line x1="${pL}" y1="${y.toFixed(1)}" x2="${W - pR}" y2="${y.toFixed(1)}" stroke="var(--grid-line)" ${t === 0 ? '' : 'stroke-dasharray="3,3"'}/>
                <text x="${pL - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="12" fill="var(--subtle-foreground)">${lbl}</text>`;
      }).join('')}
      ${yPctTicks.map(t => {
        const y = yPct(t);
        return `<text x="${W - pR + 8}" y="${(y + 4).toFixed(1)}" text-anchor="start" font-size="12" fill="var(--subtle-foreground)">${Math.round(t)}%</text>`;
      }).join('')}
      ${data.map((d, i) => {
        const cx = pL + i * step + step / 2;
        const hCA = Math.max(0, pT + plotH - yBar(d.ca));
        const hEBE = Math.max(0, pT + plotH - yBar(Math.max(0, d.ebe)));
        return `<rect x="${(cx - barW - 1.5).toFixed(1)}" y="${yBar(d.ca).toFixed(1)}" width="${barW.toFixed(1)}" height="${hCA.toFixed(1)}" rx="3.5" fill="var(--chart-1)" opacity="${d.isFocus ? '0.96' : '0.78'}"/>
                <rect x="${(cx + 1.5).toFixed(1)}" y="${yBar(Math.max(0, d.ebe)).toFixed(1)}" width="${barW.toFixed(1)}" height="${hEBE.toFixed(1)}" rx="3.5" fill="var(--chart-2)" opacity="${d.isFocus ? '0.96' : '0.82'}"/>
                ${i % skipLbl === 0 ? `<text x="${cx.toFixed(1)}" y="${H - 10}" text-anchor="middle" font-size="12" font-weight="${d.isFocus ? '700' : '500'}" fill="${d.isFocus ? 'var(--primary)' : 'var(--subtle-foreground)'}">${d.label}</text>` : ''}`;
      }).join('')}
      <polyline points="${data.map((d, i) => `${(pL + i * step + step / 2).toFixed(1)},${yPct(d.mEbe).toFixed(1)}`).join(' ')}" fill="none" stroke="var(--chart-3)" stroke-width="2.5" stroke-linejoin="round"/>
      <polyline points="${data.map((d, i) => `${(pL + i * step + step / 2).toFixed(1)},${yPct(d.mRN).toFixed(1)}`).join(' ')}" fill="none" stroke="var(--chart-4)" stroke-width="2.4" stroke-dasharray="6,4" stroke-linejoin="round"/>
      ${data.map((d, i) => {
        const cx = pL + i * step + step / 2;
        return `<circle cx="${cx.toFixed(1)}" cy="${yPct(d.mEbe).toFixed(1)}" r="3.4" fill="var(--card)" stroke="var(--chart-3)" stroke-width="2.1"/>
                <circle cx="${cx.toFixed(1)}" cy="${yPct(d.mRN).toFixed(1)}" r="3.4" fill="var(--card)" stroke="var(--chart-4)" stroke-width="2.1"/>`;
      }).join('')}
      ${hits}
    </svg>`;
}

export function render13SChartSVG(rs, plancher, fmtMoney, refRows = null, stressName = 'Référence') {
  // Graphique à 2 bandes synchronisées (Bande haute : Solde clôture / Bande basse : Flux nets)
  const W = 920, H = 316, pL = 62, pR = 24;
  const topT = 22, topH = 152, topB = topT + topH;
  const botT = 206, botH = 74, botB = botT + botH;

  const allCloseM = [0, plancher / 1e6, ...rs.map(r => r.close / 1e6), ...(refRows ? refRows.map(r => r.close / 1e6) : [])];
  const tTicks = niceTicks(Math.min(...allCloseM) - 4, Math.max(...allCloseM) + 6, 4);
  const tMin = tTicks[0], tMax = tTicks[tTicks.length - 1];
  const mx = i => pL + (i / 12) * (W - pL - pR);
  const myT = vMad => topT + topH - (((vMad / 1e6) - tMin) / Math.max(1, tMax - tMin)) * topH;

  const maxAbsNet = Math.max(1e6, ...rs.map(r => Math.abs(r.varNet))) * 1.15;
  const myZeroB = botT + botH / 2;
  const barScale = (botH / 2 - 4) / maxAbsNet;

  const lowIdx = rs.reduce((bi, r, i, a) => r.close < a[bi].close ? i : bi, 0);
  const lowR = rs[lowIdx];
  const lowCol = lowR.close < plancher ? 'var(--error)' : 'var(--success)';
  const polyPts = rs.map((r, i) => `${mx(i).toFixed(1)},${myT(r.close).toFixed(1)}`).join(' ');
  const yPl = myT(plancher);

  const calloutText = `Point bas ${lowR.id} : ${fmtMoney(lowR.close, true)}`;
  const pillW = Math.max(154, calloutText.length * 7.1 + 18);
  const pillH = 22;
  const pillX = Math.max(pL + 4, Math.min(W - pR - pillW, mx(lowIdx) - pillW / 2));
  const pillY = myT(lowR.close) - 32 < topT ? Math.min(topB - pillH - 4, myT(lowR.close) + 12) : myT(lowR.close) - 32;

  const step = (W - pL - pR) / 12;
  const hits = rs.map((r, i) => {
    const cx = mx(i);
    const cId = `cx13_${i}`;
    const tId = window.chartTip.reg({
      title: `Semaine ${r.id} (${r.d}) · ${stressName}`,
      crossId: cId,
      rows: [
        { color: 'var(--chart-1)', lbl: 'Clôture', val: fmtMoney(r.close, true) },
        { color: r.varNet >= 0 ? 'var(--success)' : 'var(--error)', lbl: 'Flux net', val: `${r.varNet >= 0 ? '+' : ''}${fmtMoney(r.varNet, true)}` },
        { lbl: 'Encaissements', val: fmtMoney(r.totEnc, true) },
        { lbl: 'Décaissements', val: `${MINUS}${fmtMoney(r.totDec, true)}` },
      ],
    });
    return `<line id="${cId}" class="svg-crosshair" x1="${cx.toFixed(1)}" y1="${topT}" x2="${cx.toFixed(1)}" y2="${botB}" stroke="var(--primary)" stroke-dasharray="3 3" stroke-width="1.2"/>
            <rect class="svg-hit" x="${Math.max(pL, cx - step / 2).toFixed(1)}" y="${topT}" width="${step.toFixed(1)}" height="${(botB - topT).toFixed(1)}" fill="transparent"
              onmouseenter="window.chartTip.show(event,'${tId}')" onmousemove="window.chartTip.move(event)" onmouseleave="window.chartTip.hide('${cId}')"/>`;
  }).join('');

  return `
    <div class="flex flex-wrap items-center justify-between gap-2 text-xs mb-2" style="color:var(--muted-foreground);">
      <div class="flex flex-wrap items-center gap-x-4 gap-y-1">
        <span class="inline-flex items-center gap-1.5"><span class="w-4 h-0.5 rounded" style="background:var(--chart-1);"></span>Solde clôture</span>
        <span class="inline-flex items-center gap-1.5"><span class="w-4 border-t-2 border-dashed" style="border-color:var(--error);"></span>Plancher (${fmtMoney(plancher, true)})</span>
        ${refRows ? `<span class="inline-flex items-center gap-1.5"><span class="w-4 border-t-2 border-dashed" style="border-color:var(--subtle-foreground);"></span>Référence</span>` : ''}
        <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm" style="background:var(--success);"></span>Flux +</span>
        <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm" style="background:var(--error);"></span>Flux −</span>
      </div>
      <span class="font-mono" style="color:var(--subtle-foreground);">Axe haut : MDH · Survoler</span>
    </div>
    <svg viewBox="0 0 ${W} ${H}" class="w-full min-w-[560px] h-auto block" role="img" aria-label="Courbe trésorerie 13 semaines à 2 bandes">
      <text x="${pL}" y="14" font-size="12" font-weight="600" fill="var(--subtle-foreground)">Solde de clôture (MDH)</text>
      ${tTicks.map(t => {
        const y = myT(t * 1e6);
        return `<line x1="${pL}" y1="${y.toFixed(1)}" x2="${W - pR}" y2="${y.toFixed(1)}" stroke="var(--grid-line)" ${t === 0 ? 'stroke-width="1.3"' : 'stroke-dasharray="3,3"'}/>
                <text x="${pL - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="12" fill="var(--subtle-foreground)">${t < 0 ? MINUS : ''}${Math.abs(t)}</text>`;
      }).join('')}
      <line x1="${pL}" y1="${yPl.toFixed(1)}" x2="${W - pR}" y2="${yPl.toFixed(1)}" stroke="var(--error)" stroke-width="1.5" stroke-dasharray="5,4"/>
      ${refRows ? `<polyline points="${refRows.map((r, i) => `${mx(i).toFixed(1)},${myT(r.close).toFixed(1)}`).join(' ')}" fill="none" stroke="var(--subtle-foreground)" stroke-width="1.8" stroke-dasharray="5,4"/>` : ''}
      <polyline points="${polyPts}" fill="none" stroke="var(--chart-1)" stroke-width="2.6" stroke-linejoin="round"/>
      ${rs.map((r, i) => {
        const isLow = i === lowIdx;
        return `<circle cx="${mx(i).toFixed(1)}" cy="${myT(r.close).toFixed(1)}" r="${isLow ? 5.5 : 3.2}" fill="${isLow ? lowCol : 'var(--card)'}" stroke="${isLow ? 'var(--card)' : 'var(--chart-1)'}" stroke-width="2"/>`;
      }).join('')}
      <g pointer-events="none">
        <rect x="${pillX.toFixed(1)}" y="${pillY.toFixed(1)}" width="${pillW.toFixed(1)}" height="${pillH}" rx="11" fill="var(--card)" stroke="${lowCol}" stroke-width="1.2"/>
        <text x="${(pillX + pillW / 2).toFixed(1)}" y="${(pillY + 15).toFixed(1)}" text-anchor="middle" font-size="12" font-weight="700" fill="${lowCol}">${calloutText}</text>
      </g>

      <text x="${pL}" y="${botT - 8}" font-size="12" font-weight="600" fill="var(--subtle-foreground)">Flux nets hebdomadaires</text>
      <line x1="${pL}" y1="${myZeroB.toFixed(1)}" x2="${W - pR}" y2="${myZeroB.toFixed(1)}" stroke="var(--border)" stroke-width="1.2"/>
      ${rs.map((r, i) => {
        const bh = Math.max(3, Math.abs(r.varNet) * barScale);
        const y = r.varNet >= 0 ? myZeroB - bh : myZeroB;
        const col = r.varNet >= 0 ? 'var(--success)' : 'var(--error)';
        return `<rect x="${(mx(i) - 11).toFixed(1)}" y="${y.toFixed(1)}" width="22" height="${bh.toFixed(1)}" rx="3" fill="${col}" opacity="0.86"/>
                <text x="${mx(i).toFixed(1)}" y="${H - 12}" text-anchor="middle" font-size="12" font-weight="${i === lowIdx ? '700' : '500'}" fill="${i === lowIdx ? lowCol : 'var(--subtle-foreground)'}">${r.id}</text>`;
      }).join('')}
      ${hits}
    </svg>`;
}

export function renderTVAChartSVG(m26, fmtMoney) {
  const W = 900, H = 200, pL = 52, pR = 16, pT = 16, pB = 30;
  const cW = W - pL - pR, cH = H - pT - pB;
  const maxM = Math.max(1, ...m26.map(x => Math.max(x.tvaColl, x.tvaDedCh + x.tvaDedIm) / 1e6));
  const ticks = niceTicks(0, maxM * 1.12, 3);
  const top = ticks[ticks.length - 1];
  const step = cW / 12;
  const my = v => pT + cH - ((v / 1e6) / top) * cH;

  const hits = m26.map((x, i) => {
    const cx = pL + i * step + step / 2;
    const cId = `cxTva_${i}`;
    const tId = window.chartTip.reg({
      title: `${MONTHS_FR[i]} 2026P — TVA SIMPL`,
      crossId: cId,
      rows: [
        { color: 'var(--chart-1)', lbl: 'Collectée', val: fmtMoney(x.tvaColl, true) },
        { color: 'var(--chart-2)', lbl: 'Déductible', val: fmtMoney(x.tvaDedCh + x.tvaDedIm, true) },
        { color: 'var(--chart-3)', lbl: 'TVA Nette', val: fmtMoney(x.tvaNette, true) },
      ],
    });
    return `<line id="${cId}" class="svg-crosshair" x1="${cx.toFixed(1)}" y1="${pT}" x2="${cx.toFixed(1)}" y2="${pT + cH}" stroke="var(--primary)" stroke-dasharray="3 3" stroke-width="1.2"/>
            <rect class="svg-hit" x="${(pL + i * step).toFixed(1)}" y="${pT}" width="${step.toFixed(1)}" height="${cH}" fill="transparent"
              onmouseenter="window.chartTip.show(event,'${tId}')" onmousemove="window.chartTip.move(event)" onmouseleave="window.chartTip.hide('${cId}')"/>`;
  }).join('');

  return `
    <div class="flex flex-wrap items-center justify-between gap-2 mb-2 text-xs" style="color:var(--muted-foreground);">
      <div class="flex flex-wrap items-center gap-4">
        <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm" style="background:var(--chart-1);"></span>Collectée</span>
        <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm" style="background:var(--chart-2);"></span>Déductible (ch. + immo)</span>
        <span class="inline-flex items-center gap-1.5"><span class="w-3.5 h-0.5 rounded" style="background:var(--chart-3);"></span>TVA nette à décaisser</span>
      </div>
      <span class="font-mono" style="color:var(--subtle-foreground);">Axe : MDH · Survoler</span>
    </div>
    <svg viewBox="0 0 ${W} ${H}" class="w-full min-w-[540px] h-auto block" role="img" aria-label="TVA mensuelle 2026">
      ${ticks.map(t => {
        const y = pT + cH - (t / top) * cH;
        return `<line x1="${pL}" y1="${y.toFixed(1)}" x2="${W - pR}" y2="${y.toFixed(1)}" stroke="var(--grid-line)" ${t === 0 ? '' : 'stroke-dasharray="3,3"'}/>
                <text x="${pL - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="12" fill="var(--subtle-foreground)">${t}</text>`;
      }).join('')}
      ${m26.map((x, i) => {
        const cx = pL + i * step + step / 2;
        const ded = x.tvaDedCh + x.tvaDedIm;
        return `<rect x="${(cx - 12).toFixed(1)}" y="${my(x.tvaColl).toFixed(1)}" width="11" height="${Math.max(2, pT + cH - my(x.tvaColl)).toFixed(1)}" rx="2.5" fill="var(--chart-1)" opacity="0.88"/>
                <rect x="${(cx + 1).toFixed(1)}" y="${my(ded).toFixed(1)}" width="11" height="${Math.max(2, pT + cH - my(ded)).toFixed(1)}" rx="2.5" fill="var(--chart-2)" opacity="0.88"/>
                <text x="${cx.toFixed(1)}" y="${H - 8}" text-anchor="middle" font-size="12" fill="var(--subtle-foreground)">${MONTHS_FR[i]}</text>`;
      }).join('')}
      <polyline points="${m26.map((x, i) => `${(pL + i * step + step / 2).toFixed(1)},${my(x.tvaNette).toFixed(1)}`).join(' ')}" fill="none" stroke="var(--chart-3)" stroke-width="2.5"/>
      ${m26.map((x, i) => `<circle cx="${(pL + i * step + step / 2).toFixed(1)}" cy="${my(x.tvaNette).toFixed(1)}" r="3.2" fill="var(--card)" stroke="var(--chart-3)" stroke-width="2"/>`).join('')}
      ${hits}
    </svg>`;
}
