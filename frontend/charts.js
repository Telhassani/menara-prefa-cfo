// Graphiques SVG haute précision (Sparklines, Combo CA/EBE/Marges, 13S anti-collision, TVA mensuelle)
const MONTHS_FR = ['Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Juin', 'Juil', 'Août', 'Sep', 'Oct', 'Nov', 'Déc'];

export function sparkSVG(vals, color = 'var(--primary)') {
  const min = Math.min(...vals), max = Math.max(...vals), span = max - min || 1;
  const W = 88, H = 26, p = 3;
  const pts = vals.map((v, i) => `${p + (i / Math.max(1, vals.length - 1)) * (W - p * 2)},${p + (1 - (v - min) / span) * (H - p * 2)}`).join(' ');
  const lastX = W - p, lastY = p + (1 - (vals[vals.length - 1] - min) / span) * (H - p * 2);
  return `<svg viewBox="0 0 ${W} ${H}" class="w-14 h-5 shrink-0"><polyline points="${pts}" fill="none" stroke="${color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/><circle cx="${lastX}" cy="${lastY}" r="3" fill="${color}"/></svg>`;
}

export function renderComboChartSVG(cols, fmtMoney) {
  const data = cols.filter(c => !c.isTotal).map(c => {
    const ca = c.get('ca'), ebe = c.get('ebe'), rn = c.get('rn');
    return { label: c.label.replace(' 20', ' '), ca, ebe, mEbe: ca ? (ebe / ca) * 100 : 0, mRN: ca ? (rn / ca) * 100 : 0 };
  });
  const W = 680, H = 250, pL = 54, pR = 46, pT = 26, pB = 34;
  const plotW = W - pL - pR, plotH = H - pT - pB;
  const maxBar = Math.max(...data.map(d => d.ca)) * 1.15 || 1;
  const maxPct = Math.max(40, ...data.map(d => d.mEbe)) * 1.15;
  const n = data.length, step = plotW / n;
  const barW = Math.max(8, Math.min(28, step * 0.34));
  const yBar = v => pT + (1 - v / maxBar) * plotH;
  const yPct = v => pT + (1 - Math.max(0, v) / maxPct) * plotH;
  const skipLbl = n > 8 ? 2 : 1;

  return `
    <svg viewBox="0 0 ${W} ${H}" class="w-full min-w-[460px] h-auto" role="img" aria-label="Graphique combiné CA, EBE et marges">
      ${[0, 0.25, 0.5, 0.75, 1].map(f => {
        const y = pT + (1 - f) * plotH;
        return `<line x1="${pL}" y1="${y}" x2="${W-pR}" y2="${y}" stroke="var(--card-border)" stroke-dasharray="${f===0?'':'3,3'}"/>
                <text x="${pL-6}" y="${y+4}" text-anchor="end" font-size="12" fill="var(--muted-foreground)">${fmtMoney(maxBar*f)}</text>
                <text x="${W-pR+6}" y="${y+4}" text-anchor="start" font-size="12" fill="var(--muted-foreground)">${Math.round(maxPct*f)}%</text>`;
      }).join('')}
      ${data.map((d, i) => {
        const cx = pL + i * step + step / 2;
        const hCA = Math.max(0, pT + plotH - yBar(d.ca));
        const hEBE = Math.max(0, pT + plotH - yBar(Math.max(0, d.ebe)));
        return `<rect x="${cx - barW - 1}" y="${yBar(d.ca)}" width="${barW}" height="${hCA}" rx="3" fill="color-mix(in srgb, var(--chart-1) 82%, transparent)"/>
                <rect x="${cx + 1}" y="${yBar(Math.max(0,d.ebe))}" width="${barW}" height="${hEBE}" rx="3" fill="color-mix(in srgb, var(--chart-2) 85%, transparent)"/>
                ${i % skipLbl === 0 ? `<text x="${cx}" y="${H-10}" text-anchor="middle" font-size="12" fill="var(--muted-foreground)">${d.label}</text>` : ''}`;
      }).join('')}
      <polyline points="${data.map((d,i)=>`${pL+i*step+step/2},${yPct(d.mEbe)}`).join(' ')}" fill="none" stroke="var(--chart-3)" stroke-width="2.5" stroke-linejoin="round"/>
      <polyline points="${data.map((d,i)=>`${pL+i*step+step/2},${yPct(d.mRN)}`).join(' ')}" fill="none" stroke="var(--chart-4)" stroke-width="2.2" stroke-dasharray="5,3"/>
      ${data.map((d,i)=>`<circle cx="${pL+i*step+step/2}" cy="${yPct(d.mEbe)}" r="3.2" fill="var(--card)" stroke="var(--chart-3)" stroke-width="2"/><circle cx="${pL+i*step+step/2}" cy="${yPct(d.mRN)}" r="2.8" fill="var(--card)" stroke="var(--chart-4)" stroke-width="2"/>`).join('')}
      <g transform="translate(${pL}, 12)">
        <rect x="0" y="-9" width="10" height="10" rx="2" fill="var(--chart-1)"/><text x="14" y="0" font-size="12" fill="var(--foreground)">CA HT</text>
        <rect x="64" y="-9" width="10" height="10" rx="2" fill="var(--chart-2)"/><text x="78" y="0" font-size="12" fill="var(--foreground)">EBE</text>
        <line x1="120" y1="-4" x2="136" y2="-4" stroke="var(--chart-3)" stroke-width="2.5"/><text x="140" y="0" font-size="12" fill="var(--foreground)">Marge EBE %</text>
        <line x1="234" y1="-4" x2="250" y2="-4" stroke="var(--chart-4)" stroke-width="2.2" stroke-dasharray="4,2"/><text x="254" y="0" font-size="12" fill="var(--foreground)">Marge Nette %</text>
      </g>
    </svg>`;
}

export function render13SChartSVG(rs, plancher, fmtMoney, refRows = null) {
  const W = 900, H = 280, pL = 66, pR = 24, pT = 36, pB = 46;
  const plotBottom = H - pB;
  const allVals = [0, plancher, ...rs.map(r => r.close), ...(refRows ? refRows.map(r => r.close) : [])];
  const yMin = Math.min(...allVals) - 8e6, yMax = Math.max(...allVals) + 10e6;
  const mx = i => pL + (i / 12) * (W - pL - pR);
  const my = v => pT + (1 - (v - yMin) / (yMax - yMin || 1)) * (plotBottom - pT);
  const maxAbsFlux = Math.max(1, ...rs.map(r => Math.abs(r.varNet)));
  const lowIdx = rs.reduce((bi, r, i, a) => r.close < a[bi].close ? i : bi, 0);
  const lowR = rs[lowIdx];
  const baseZeroY = Math.min(plotBottom - 4, Math.max(pT + 4, my(0)));
  const polyPts = rs.map((r, i) => `${mx(i)},${my(r.close)}`).join(' ');
  const areaPts = `${mx(0)},${baseZeroY} ${polyPts} ${mx(12)},${baseZeroY}`;
  const yTopLbl = yMax - 4e6, yBotLbl = yMin + 4e6;
  const showTop = Math.abs(my(yTopLbl) - my(0)) > 24;
  const showBot = Math.abs(my(yBotLbl) - my(0)) > 24;
  const calloutText = `Point bas ${lowR.id} : ${fmtMoney(lowR.close, true)}`;
  const pillW = Math.max(146, calloutText.length * 7.2 + 18);
  const pillH = 22;
  const pillX = Math.max(pL + 4, Math.min(W - pR - pillW, mx(lowIdx) - pillW / 2));
  const desiredY = my(lowR.close) - 34;
  const pillY = desiredY < 6 ? my(lowR.close) + 14 : Math.min(plotBottom - pillH - 6, desiredY);
  const lowCol = lowR.close < plancher ? 'var(--error)' : 'var(--success)';

  return `
    <svg viewBox="0 0 ${W} ${H}" class="w-full min-w-[540px] h-auto" role="img" aria-label="Courbe trésorerie 13 semaines">
      <line x1="${pL}" y1="${my(0)}" x2="${W-pR}" y2="${my(0)}" stroke="var(--border)" stroke-width="1"/>
      <line x1="${pL}" y1="${my(plancher)}" x2="${W-pR}" y2="${my(plancher)}" stroke="var(--error)" stroke-width="1.5" stroke-dasharray="5,4"/>
      <text x="${W-pR}" y="${my(plancher)-6}" text-anchor="end" font-size="12" fill="var(--error)">Plancher ${fmtMoney(plancher,true)}</text>
      <text x="${pL-8}" y="${my(0)+4}" text-anchor="end" font-size="12" fill="var(--muted-foreground)">0</text>
      ${showTop ? `<text x="${pL-8}" y="${my(yTopLbl)+4}" text-anchor="end" font-size="12" fill="var(--muted-foreground)">${fmtMoney(yTopLbl)}</text>` : ''}
      ${showBot ? `<text x="${pL-8}" y="${my(yBotLbl)+4}" text-anchor="end" font-size="12" fill="var(--muted-foreground)">${fmtMoney(yBotLbl)}</text>` : ''}
      <polygon points="${areaPts}" fill="color-mix(in srgb, var(--primary) 11%, transparent)"/>
      ${rs.map((r,i)=>{
        const y0 = my(0);
        const maxPos = Math.max(4, y0 - pT - 6);
        const maxNeg = Math.max(4, plotBottom - y0 - 8);
        const bh = r.varNet >= 0
          ? Math.min(maxPos, (Math.abs(r.varNet)/maxAbsFlux) * 32)
          : Math.min(maxNeg, (Math.abs(r.varNet)/maxAbsFlux) * 32);
        return `<rect x="${mx(i)-8}" y="${r.varNet>=0?y0-bh:y0}" width="16" height="${Math.max(2,bh)}" rx="3" fill="${r.varNet>=0?'color-mix(in srgb, var(--success) 42%, transparent)':'color-mix(in srgb, var(--error) 38%, transparent)'}"/>`;
      }).join('')}
      ${refRows ? `<polyline points="${refRows.map((r,i)=>`${mx(i)},${my(r.close)}`).join(' ')}" fill="none" stroke="var(--muted-foreground)" stroke-width="1.8" stroke-dasharray="5,4"/>` : ''}
      <polyline points="${polyPts}" fill="none" stroke="var(--primary)" stroke-width="2.8" stroke-linejoin="round"/>
      ${rs.map((r,i)=>{
        const isLow = i === lowIdx;
        return `<circle cx="${mx(i)}" cy="${my(r.close)}" r="${isLow?5.5:3.2}" fill="${isLow?lowCol:'var(--card)'}" stroke="${isLow?'var(--card)':'var(--primary)'}" stroke-width="2"/>
                <text x="${mx(i)}" y="${H-14}" text-anchor="middle" font-size="12" fill="${isLow?lowCol:'var(--muted-foreground)'}" font-weight="${isLow?'700':'400'}">${r.id}</text>`;
      }).join('')}
      <g>
        <rect x="${pillX}" y="${pillY}" width="${pillW}" height="${pillH}" rx="11" fill="var(--card)" stroke="${lowCol}" stroke-width="1.2"/>
        <text x="${pillX + pillW / 2}" y="${pillY + 15}" text-anchor="middle" font-size="12" font-weight="700" fill="${lowCol}">${calloutText}</text>
      </g>
    </svg>
    <div class="flex flex-wrap items-center justify-center gap-x-5 gap-y-1.5 pt-2 text-xs text-[var(--muted-foreground)]">
      <span class="inline-flex items-center gap-1.5"><span class="w-3 h-2.5 rounded-sm inline-block" style="background:color-mix(in srgb, var(--success) 55%, transparent);"></span>Flux nets (barres)</span>
      <span class="inline-flex items-center gap-1.5"><span class="w-4 h-0.5 inline-block" style="background:var(--primary);"></span>Trésorerie de clôture</span>
      <span class="inline-flex items-center gap-1.5"><span class="w-4 border-t-2 border-dashed inline-block" style="border-color:var(--error);"></span>Plancher</span>
      ${refRows ? `<span class="inline-flex items-center gap-1.5"><span class="w-4 border-t-2 border-dashed inline-block" style="border-color:var(--muted-foreground);"></span>Référence</span>` : ''}
    </div>`;
}

export function renderTVAChartSVG(m26, fmtMoney) {
  const W = 820, H = 190, pL = 52, pR = 16, pT = 24, pB = 28;
  const maxV = Math.max(1, ...m26.map(x => Math.max(x.tvaColl, x.tvaDedCh + x.tvaDedIm))) * 1.15;
  const step = (W - pL - pR) / 12;
  const my = v => pT + (1 - v / maxV) * (H - pT - pB);
  return `
    <svg viewBox="0 0 ${W} ${H}" class="w-full min-w-[500px] h-auto" role="img" aria-label="TVA mensuelle">
      ${[0, 0.5, 1].map(f => `<line x1="${pL}" y1="${my(maxV*f)}" x2="${W-pR}" y2="${my(maxV*f)}" stroke="var(--card-border)" stroke-dasharray="${f===0?'':'3,3'}"/><text x="${pL-6}" y="${my(maxV*f)+4}" text-anchor="end" font-size="12" fill="var(--muted-foreground)">${fmtMoney(maxV*f)}</text>`).join('')}
      ${m26.map((x,i)=>{
        const cx = pL + i*step + step/2;
        const ded = x.tvaDedCh + x.tvaDedIm;
        return `<rect x="${cx-11}" y="${my(x.tvaColl)}" width="10" height="${Math.max(2,my(0)-my(x.tvaColl))}" rx="2" fill="var(--chart-1)"/>
                <rect x="${cx+1}" y="${my(ded)}" width="10" height="${Math.max(2,my(0)-my(ded))}" rx="2" fill="var(--chart-2)"/>
                <text x="${cx}" y="${H-8}" text-anchor="middle" font-size="12" fill="var(--muted-foreground)">${MONTHS_FR[i]}</text>`;
      }).join('')}
      <polyline points="${m26.map((x,i)=>`${pL+i*step+step/2},${my(x.tvaNette)}`).join(' ')}" fill="none" stroke="var(--chart-3)" stroke-width="2.5"/>
      <g transform="translate(${pL}, 12)">
        <rect x="0" y="-9" width="10" height="10" rx="2" fill="var(--chart-1)"/><text x="14" y="0" font-size="12" fill="var(--foreground)">Collectée</text>
        <rect x="86" y="-9" width="10" height="10" rx="2" fill="var(--chart-2)"/><text x="100" y="0" font-size="12" fill="var(--foreground)">Déductible</text>
        <line x1="184" y1="-4" x2="200" y2="-4" stroke="var(--chart-3)" stroke-width="2.5"/><text x="204" y="0" font-size="12" fill="var(--foreground)">TVA Nette</text>
      </g>
    </svg>`;
}
