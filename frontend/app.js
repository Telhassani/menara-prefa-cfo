import { api } from './api.js';
import { sparkSVG, renderComboChartSVG, render13SChartSVG, renderTVAChartSVG } from './charts.js';
import { RATIO_PACKS, renderRatiosModule, renderRatioDetailDrawerContent } from './ratios.js';

const YEARS = [2024, 2025, 2026, 2027, 2028];
const MONTHS_FR = ['Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Juin', 'Juil', 'Août', 'Sep', 'Oct', 'Nov', 'Déc'];
const WEEKS_13 = [
  { id: 'S1', d: '05/01–11/01' }, { id: 'S2', d: '12/01–18/01' }, { id: 'S3', d: '19/01–25/01' },
  { id: 'S4', d: '26/01–01/02' }, { id: 'S5', d: '02/02–08/02' }, { id: 'S6', d: '09/02–15/02' },
  { id: 'S7', d: '16/02–22/02' }, { id: 'S8', d: '23/02–01/03' }, { id: 'S9', d: '02/03–08/03' },
  { id: 'S10', d: '09/03–15/03' }, { id: 'S11', d: '16/03–22/03' }, { id: 'S12', d: '23/03–29/03' },
  { id: 'S13', d: '30/03–05/04' },
];
const STRESS_LIST = [
  { id: 'ref', nom: 'Référence' },
  { id: 'delay4', nom: 'Retard clients +4S' },
  { id: 'cadrop', nom: 'Chute CA −15%' },
  { id: 'default', nom: 'Perte AR 8% + Avance AP' },
  { id: 'comb', nom: 'Stress combiné' },
];
const PILLARS = [
  { id: 'jour', lbl: 'Vue Jour', icon: '<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 15"/></svg>' },
  { id: 'etats', lbl: 'États & Ratios', icon: '<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 3v18h18"/><path d="M7 14l4-4 3 3 5-6"/></svg>' },
  { id: 'treso', lbl: 'Trésorerie 13S', icon: '<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2"/></svg>' },
  { id: 'postes', lbl: 'Postes à Suivre', icon: '<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>' },
  { id: 'audit', lbl: 'Données & Audit', icon: '<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>' },
];

const ui = {
  ws: null,
  activePillar: 'etats',
  prevPillar: 'etats',
  fullPilotes: false,
  pilotesOpen: false,
  pilotesPaneTab: 'scenarios',
  mobileRibbonOpen: false,
  granularity: 'annuel',
  selectedYear: 2026,
  unit: 'MDH',
  jourFilter: 'tous',
  orgCadence: 'journalier',
  etatsTab: 'ratios',
  ratioCatFilter: 'all',
  ratioViewMode: 'categories',
  ratioSelected: ['margeEBE', 'margeNette', 'roe'],
  ratioCompareMode: 'evolution',
  ratioAddMenuOpen: false,
  ratioDetailKey: null,
  selectedCloseMonth: 4,
  eticCode: 'B9',
  expanded: { ventes: true, achats: true, externes: false, personnel: false },
  tresoTab: 'plan13s',
  stressId: 'ref',
  posteActive: 'tva',
  auditTab: 'import',
  ctrlFilter: 'Tous',
  lastImportReport: null,
  copilotMsgs: [{ role: 'ai', txt: 'Copilot Menara Préfa Global connecté à SQLite. Interrogez-moi sur les ratios, le DSO, le stress 13S, le seuil IS 100 MDH, la Loi 69-21 ou le journal d\'audit.' }],
};

// -------------------- FORMATAGE & HELPERS --------------------
function fmtMoney(mad, showUnit = false) {
  if (mad === null || mad === undefined || isNaN(mad)) return '—';
  let n = mad, dec = 0;
  if (ui.unit === 'kMAD') { n = mad / 1000; dec = 0; }
  else if (ui.unit === 'MDH') { n = mad / 1e6; dec = 1; }
  const neg = n < -0.0001;
  const absStr = Math.abs(n).toLocaleString('fr-FR', { minimumFractionDigits: dec, maximumFractionDigits: dec });
  return `${neg ? '(' : ''}${absStr}${neg ? ')' : ''}${showUnit ? ' ' + ui.unit : ''}`;
}
function fmtPct(v, dec = 1) { return `${Number(v).toFixed(dec).replace('.', ',')} %`; }
function fmtSignedPct(v, dec = 1) { return `${v >= 0 ? '+' : ''}${Number(v).toFixed(dec).replace('.', ',')} %`; }
function escAttr(s) { return String(s || '').replace(/'/g, "\\'").replace(/"/g, '&quot;'); }
function openLoi69Count() { return (ui.ws?.week_schedule || []).filter(w => w.is_loi69 && !w.is_paid).length; }
function isReadOnly() { return ui.ws?.user?.role === 'LECTURE'; }
function getMonthClose(idx) { return (ui.ws?.monthly_closes || []).find(c => c.month_index === idx) || null; }
function isMonthClosed(idx) { return getMonthClose(idx)?.status === 'CLOSED'; }

function showToast(msg, isErr = false) {
  const el = document.createElement('div');
  el.className = `toast-enter pointer-events-auto px-3.5 py-2 rounded-lg border bg-[var(--card)] text-xs font-medium shadow-sm ${isErr ? 'border-[var(--error)] text-[var(--error)]' : 'border-[var(--primary)] text-[var(--foreground)]'}`;
  el.textContent = msg;
  document.getElementById('toastArea').appendChild(el);
  setTimeout(() => el.remove(), 2800);
}

function getCols() {
  const model = ui.ws.model;
  if (ui.granularity === 'annuel') {
    return YEARS.map(y => ({
      label: `${y}`, tag: y <= 2025 ? 'RÉEL' : 'PROJ.', isReal: y <= 2025, isFocus: y === ui.selectedYear,
      get: k => model[String(y)].totals[k],
    }));
  }
  const yObj = model[String(ui.selectedYear)];
  if (ui.granularity === 'trimestriel') {
    const cols = [0, 1, 2, 3].map(q => ({
      label: `T${q + 1} ${String(ui.selectedYear).slice(2)}`, tag: yObj.isReal ? 'RÉEL' : 'PROJ.', isReal: yObj.isReal,
      get: k => yObj.months.slice(q * 3, q * 3 + 3).reduce((a, x) => a + (x[k] || 0), 0),
    }));
    cols.push({ label: `Total ${ui.selectedYear}`, tag: 'AN', isTotal: true, isReal: yObj.isReal, get: k => yObj.totals[k] });
    return cols;
  }
  const cols = MONTHS_FR.map((mn, i) => ({
    label: mn, tag: yObj.isReal ? 'RÉEL' : (ui.selectedYear === 2026 && i < 5 ? 'REÇU' : 'PROJ.'),
    isReal: yObj.isReal || (ui.selectedYear === 2026 && i < 5),
    get: k => yObj.months[i][k] || 0,
  }));
  cols.push({ label: 'Total', tag: `${ui.selectedYear}`, isTotal: true, isReal: yObj.isReal, get: k => yObj.totals[k] });
  return cols;
}

function subPillBar(groups, activeKey, stateKey) {
  return `<div class="flex flex-wrap items-center gap-2 border-b border-[var(--card-border)] pb-3">${groups.map((grp, gi) => `
    ${gi > 0 ? '<span class="hidden sm:inline-block h-5 w-px bg-[var(--border)] mx-1"></span>' : ''}
    <div class="flex flex-wrap items-center gap-1.5">
      ${grp.label ? `<span class="text-xs font-semibold uppercase tracking-wide text-[var(--muted-foreground)] mr-0.5">${grp.label}</span>` : ''}
      ${grp.items.map(([k, l]) => `<button onclick="appActions.setSubTab('${stateKey}','${k}')" class="px-3 py-1.5 rounded-lg text-xs font-semibold border whitespace-nowrap transition-colors ${
        activeKey === k ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'bg-[var(--card)] border-[var(--card-border)] text-[var(--muted-foreground)] hover:text-[var(--foreground)] hover:border-[var(--border)]'
      }">${l}</button>`).join('')}
    </div>`).join('')}</div>`;
}

// -------------------- HEADER, THEME & SPLIT-PANE --------------------
function initTheme() {
  const saved = localStorage.getItem('menara_theme') || 'light';
  document.documentElement.setAttribute('data-theme', saved);
  document.getElementById('btnTheme').textContent = saved === 'dark' ? '☀' : '☾';
}

function renderNav() {
  const n69 = openLoi69Count();
  const btnHtml = p => {
    const act = !ui.fullPilotes && ui.activePillar === p.id;
    const badge = p.id === 'postes'
      ? `<span class="px-1.5 py-0 rounded-full text-xs font-mono font-bold ${n69 > 0 ? (act ? 'bg-[var(--card)] text-[var(--error)]' : 'tint-error border') : (act ? 'bg-[var(--card)] text-[var(--success)]' : 'tint-success border')}">${n69}</span>`
      : '';
    return `<button onclick="appActions.navigate('${p.id}')" class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all whitespace-nowrap border ${
      act ? 'bg-[var(--card)] text-[var(--primary)] border-[var(--border)] shadow-sm' : 'border-transparent text-[var(--muted-foreground)] hover:text-[var(--foreground)]'
    }">${p.icon}<span>${p.lbl}</span>${badge}</button>`;
  };
  document.getElementById('desktopNav').innerHTML = PILLARS.map(btnHtml).join('');
  document.getElementById('mobileNav').innerHTML = PILLARS.map(btnHtml).join('');

  const u = ui.ws.user;
  document.getElementById('roleUserName').textContent = u.full_name;
  document.getElementById('roleUserBadge').textContent = u.role;
  document.getElementById('roleUserBadgeMob').textContent = u.role;
  const ctrl = ui.ws.controls;
  document.getElementById('healthCount').textContent = `${ctrl.passed}/${ctrl.total}`;
  document.getElementById('healthDot').style.background = ctrl.critical_failures === 0 ? 'var(--success)' : 'var(--error)';
}

function updateControlsUI() {
  [['A', 'annuel'], ['T', 'trimestriel'], ['M', 'mensuel']].forEach(([s, val]) => {
    document.getElementById('btnGran' + s).className = `px-2.5 py-1 rounded-md text-xs font-semibold whitespace-nowrap ${
      ui.granularity === val ? 'bg-[var(--primary)] text-[var(--primary-foreground)]' : 'text-[var(--muted-foreground)] hover:text-[var(--foreground)]'
    }`;
  });
  ['MAD', 'kMAD', 'MDH'].forEach(u => {
    document.getElementById('btnUnit' + u.toUpperCase()).className = `px-2 py-1 rounded-md text-xs font-mono font-semibold ${
      ui.unit === u ? 'bg-[var(--primary)] text-[var(--primary-foreground)]' : 'text-[var(--muted-foreground)] hover:text-[var(--foreground)]'
    }`;
  });
  document.getElementById('yearPills').innerHTML = YEARS.map(y => `
    <button onclick="appActions.setYear(${y})" class="px-2 py-1 rounded-md border text-xs font-mono font-semibold whitespace-nowrap transition-colors ${
      ui.selectedYear === y ? 'year-pill-focus' : 'bg-[var(--card)] border-[var(--card-border)] text-[var(--muted-foreground)] hover:text-[var(--foreground)]'
    }">${y}${y <= 2025 ? 'R' : 'P'}</button>`).join('');

  const scList = ui.ws.scenarios || [];
  const activeSlug = ui.ws.active_scenario.slug;
  document.getElementById('scenarioBar').innerHTML = scList.map(s => `
    <button onclick="appActions.activateScenario('${s.slug}')" class="px-2 py-1 rounded-md text-xs font-semibold whitespace-nowrap ${
      s.slug === activeSlug ? 'bg-[var(--primary)] text-[var(--primary-foreground)]' : 'text-[var(--muted-foreground)] hover:text-[var(--foreground)]'
    }">${s.name}</button>`).join('');

  const gLbl = ui.granularity === 'annuel' ? 'Annuel' : ui.granularity === 'trimestriel' ? 'Trim.' : 'Mensuel';
  document.getElementById('mobileRibbonSummary').textContent = `${ui.selectedYear}${ui.selectedYear <= 2025 ? 'R' : 'P'} · ${gLbl} · ${ui.unit} · ${ui.ws.active_scenario.name}`;
  const ps = document.getElementById('paneScenLbl');
  if (ps) ps.textContent = ui.ws.active_scenario.name;
}

function updatePilotesPaneUI() {
  const pane = document.getElementById('pilotesPane');
  const bd = document.getElementById('pilotesBackdrop');
  const btn = document.getElementById('btnPilotesToggle');
  const track = document.getElementById('pilotesSwitchTrack');
  const thumb = document.getElementById('pilotesSwitchThumb');
  pane.classList.toggle('hidden', !ui.pilotesOpen);
  bd.classList.toggle('hidden', !ui.pilotesOpen);
  btn.setAttribute('aria-checked', String(ui.pilotesOpen));
  btn.className = `inline-flex items-center gap-2 px-2.5 sm:px-3 py-1.5 rounded-full border text-xs font-semibold transition-all whitespace-nowrap ${
    ui.pilotesOpen ? 'tint-primary' : 'bg-[var(--card)] border-[var(--border)] text-[var(--foreground)] hover:border-[var(--primary)]'
  }`;
  if (track && thumb) {
    track.className = `w-7 h-4 rounded-full p-0.5 flex items-center transition-colors border shrink-0 ${
      ui.pilotesOpen ? 'bg-[var(--primary)] border-transparent justify-end' : 'bg-[var(--background)] border-[var(--border)] justify-start'
    }`;
    thumb.className = `w-3 h-3 rounded-full transition-transform duration-150 ${
      ui.pilotesOpen ? 'bg-[var(--primary-foreground)]' : 'bg-[var(--muted-foreground)]'
    }`;
  }
}

function renderPilotesImpact() {
  const slot = document.getElementById('pilotesImpactSlot');
  if (!slot || !ui.ws) return;
  const imp = ui.ws.impact;
  const show13 = Math.abs(imp.deltaCash13S) > 1000 && Math.abs(imp.deltaTN2026) < 1000;
  const mainVal = show13 ? imp.deltaCash13S : imp.deltaTN2026;
  const mainLbl = show13 ? 'Impact Clôture 13S (vs Central)' : 'Impact estimé Trésorerie 2026';
  const mainCls = mainVal >= -1 ? 'text-[var(--success)]' : 'text-[var(--error)]';
  const ebeCls = imp.deltaEBE2026 >= -1 ? 'text-[var(--success)]' : 'text-[var(--error)]';
  const sv = imp.sparkTN && imp.sparkTN.some(v => Math.abs(v) > 1) ? imp.sparkTN : [1, 1.1, 1.05, 1.2, 1.3, 1.35];
  slot.innerHTML = `
    <div class="rounded-xl border border-[var(--card-border)] bg-[var(--background)] p-2.5 flex items-center justify-between gap-2">
      <div class="min-w-0 space-y-0.5">
        <div class="text-xs text-[var(--muted-foreground)] truncate">${mainLbl}</div>
        <div class="text-sm font-mono font-bold tabular ${mainCls}">${mainVal >= 0 ? '+' : ''}${fmtMoney(mainVal, true)}</div>
        <div class="text-xs text-[var(--muted-foreground)]">EBE 2026 : <strong class="font-mono ${ebeCls}">${imp.deltaEBE2026 >= 0 ? '+' : ''}${fmtMoney(imp.deltaEBE2026, true)}</strong></div>
      </div>
      ${sparkSVG(sv, mainVal >= -1 ? 'var(--success)' : 'var(--error)')}
    </div>`;
}

function renderPilotesPane() {
  const tabs = [['scenarios', 'Scénarios (5)'], ['cgnc', 'Pilotes CGNC'], ['h13s', 'Hypothèses 13S']];
  document.getElementById('pilotesPaneTabs').innerHTML = tabs.map(([k, l]) =>
    `<button onclick="appActions.setPilotesTab('${k}')" class="flex-1 py-1.5 px-2 rounded-md text-xs font-semibold border whitespace-nowrap ${
      ui.pilotesPaneTab === k ? 'tint-primary' : 'bg-[var(--background)] border-[var(--card-border)] text-[var(--muted-foreground)] hover:text-[var(--foreground)]'
    }">${l}</button>`
  ).join('');

  const p = ui.ws.active_scenario.pilotes;
  const h = ui.ws.active_scenario.h13s;
  const ro = isReadOnly() ? 'disabled' : '';
  const body = document.getElementById('pilotesPaneBody');

  if (ui.pilotesPaneTab === 'scenarios') {
    const levers = [
      { k: 'growth', lbl: 'Croissance annuelle CA', unit: '%', min: -10, max: 20, step: 0.5 },
      { k: 'coefMat', lbl: 'Coef. achats matières', unit: '×', min: 0.8, max: 1.25, step: 0.01 },
      { k: 'coefExt', lbl: 'Coef. charges externes', unit: '×', min: 0.8, max: 1.25, step: 0.01 },
      { k: 'salaryGrowth', lbl: 'Hausse annuelle salaires', unit: '%', min: 0, max: 10, step: 0.5 },
      { k: 'debtRate', lbl: 'Taux intérêt dette fin.', unit: '%', min: 3, max: 10, step: 0.25 },
    ];
    body.innerHTML = `
      <div class="grid grid-cols-3 gap-1.5">
        ${['prudent', 'central', 'ambitieux'].map(k => `<button onclick="appActions.activateScenario('${k}')" class="py-2 rounded-lg border text-xs font-semibold ${ui.ws.active_scenario.slug === k ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'bg-[var(--background)] border-[var(--border)] hover:border-[var(--primary)]'}">${k[0].toUpperCase() + k.slice(1)}</button>`).join('')}
      </div>
      <div class="space-y-3 pt-1">
        ${levers.map(l => `
          <div class="p-3 rounded-lg border border-[var(--card-border)] bg-[var(--background)] space-y-1.5">
            <div class="flex items-center justify-between gap-2">
              <label class="font-medium">${l.lbl}</label>
              <div class="flex items-center gap-1">
                <input ${ro} type="number" step="${l.step}" value="${p[l.k]}" onchange="appActions.updatePilot('${l.k}',this.value)" class="fin-num-input cell-input-bg" style="width:74px;min-width:68px;" />
                <span class="font-mono text-[var(--muted-foreground)]">${l.unit}</span>
              </div>
            </div>
            <input ${ro} type="range" class="w-full studio-range" min="${l.min}" max="${l.max}" step="${l.step}" value="${p[l.k]}" onchange="appActions.updatePilot('${l.k}',this.value)" />
            <div class="flex justify-between font-mono text-xs text-[var(--muted-foreground)]"><span>${l.min}${l.unit}</span><span class="font-bold text-[var(--primary)]">${p[l.k]}</span><span>${l.max}${l.unit}</span></div>
          </div>`).join('')}
      </div>`;
  } else if (ui.pilotesPaneTab === 'cgnc') {
    const grp = (title, items) => `
      <div class="space-y-1.5">
        <div class="text-xs font-bold uppercase tracking-wide text-[var(--muted-foreground)] pt-1">${title}</div>
        <div class="rounded-lg border border-[var(--card-border)] divide-y divide-[var(--card-border)] overflow-hidden">
          ${items.map(([code, lbl, k, step, unit]) => `
            <div class="flex items-center justify-between gap-2 px-2.5 py-2 bg-[var(--background)]">
              <div class="min-w-0"><span class="font-mono text-[var(--muted-foreground)] mr-1">${code}</span><span class="font-medium">${lbl}</span></div>
              <div class="flex items-center gap-1 shrink-0 cell-input-bg rounded px-1">
                <input ${ro} type="number" step="${step}" value="${p[k]}" onchange="appActions.updatePilot('${k}',this.value)" class="fin-num-input" style="width:82px;min-width:70px;" />
                <span class="font-mono text-[var(--muted-foreground)] pr-0.5">${unit}</span>
              </div>
            </div>`).join('')}
        </div>
      </div>`;
    body.innerHTML = [
      grp('Achats Matières (% CA)', [['61211', 'Ciment & granulats', 'a61211', 0.1, '%'], ['61212', 'Acier (armatures)', 'a61212', 0.1, '%'], ['61213', 'Adjuvants & coffr.', 'a61213', 0.1, '%'], ['61219', 'Achats divers', 'a61219', 0.1, '%']]),
      grp('Charges Externes (% CA)', [['6134', 'Sous-traitance', 'e6134', 0.1, '%'], ['6132', 'Location engins', 'e6132', 0.1, '%'], ['6241', 'Transport achats', 'e6241', 0.1, '%']]),
      grp('BFR Dynamique (Jours)', [['3421', 'DSO Clients', 'dso', 1, 'j'], ['31xx', 'DIO Stocks', 'dio', 1, 'j'], ['4411', 'DPO Fournisseurs', 'dpo', 1, 'j']]),
      grp('Effectif, CapEx & Fiscalité', [['6171', 'Effectif Prod.', 'fteProd', 5, 'FTE'], ['6172', 'Effectif Admin.', 'fteAdmin', 2, 'FTE'], ['6191', 'Dotations / mois', 'dotMensuel', 100000, 'DH'], ['2332', 'CapEx / mois', 'capexMensuel', 100000, 'DH'], ['IS+', 'Réintégrations/an', 'reintAnnuel', 200000, 'DH'], ['IS−', 'Déductions/an', 'deducAnnuel', 200000, 'DH']]),
    ].join('');
  } else {
    body.innerHTML = `
      <div class="rounded-lg border border-[var(--card-border)] divide-y divide-[var(--card-border)] overflow-hidden">
        <div class="flex items-center justify-between gap-2 px-2.5 py-2 bg-[var(--background)]"><span>Plancher sécurité (MAD)</span><input ${ro} type="number" step="500000" value="${h.plancher}" onchange="appActions.updateH13('plancher',null,this.value)" class="fin-num-input cell-input-bg" style="width:116px;" /></div>
        <div class="flex items-center justify-between gap-2 px-2.5 py-2 bg-[var(--background)]"><span>Lignes AWB+BCP (MAD)</span><input ${ro} type="number" step="1000000" value="${h.ligneBancaire}" onchange="appActions.updateH13('ligneBancaire',null,this.value)" class="fin-num-input cell-input-bg" style="width:116px;" /></div>
        <div class="flex items-center justify-between gap-2 px-2.5 py-2 bg-[var(--background)]"><span>Perte encours AR (%)</span><input ${ro} type="number" step="0.5" value="${h.perteAR}" onchange="appActions.updateH13('perteAR',null,this.value)" class="fin-num-input cell-input-bg" style="width:82px;" /></div>
      </div>
      <div class="space-y-1.5">
        <div class="text-xs font-bold uppercase tracking-wide text-[var(--muted-foreground)]">Ajustements Manuels S1–S13 (MAD)</div>
        <div class="rounded-lg border border-[var(--card-border)] overflow-hidden">
          <table class="w-full text-xs">
            <thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="py-1.5 px-2 text-left">Sem.</th><th class="py-1.5 px-2 text-right">(+) Enc.</th><th class="py-1.5 px-2 text-right">(−) Déc.</th></tr></thead>
            <tbody class="divide-y divide-[var(--card-border)]">
              ${WEEKS_13.map((w, i) => `<tr><td class="py-1 px-2 font-mono font-semibold">${w.id}</td><td class="py-0.5 px-1 cell-input-bg"><input ${ro} type="number" step="100000" value="${h.adjEnc[i]}" onchange="appActions.updateH13('adjEnc',${i},this.value)" class="fin-num-input" style="min-width:92px;" /></td><td class="py-0.5 px-1 cell-input-bg"><input ${ro} type="number" step="100000" value="${h.adjDec[i]}" onchange="appActions.updateH13('adjDec',${i},this.value)" class="fin-num-input" style="min-width:92px;" /></td></tr>`).join('')}
            </tbody>
          </table>
        </div>
      </div>`;
  }
  renderPilotesImpact();
}

function renderFullPilotes() {
  const p = ui.ws.active_scenario.pilotes, h = ui.ws.active_scenario.h13s;
  const ro = isReadOnly() ? 'disabled' : '';
  const sumMat = (p.a61211 + p.a61212 + p.a61213 + p.a61219).toFixed(1);
  const sumExt = (p.e6132 + p.e6134 + p.e6141 + p.e6154 + p.e6161 + p.e6226 + p.e6241 + p.e6189).toFixed(2);
  const cards = [
    ['Produits (% CA)', [['712100', 'Produits finis', 'p7121', '%'], ['712200', 'Chutes & rebuts', 'p7122', '%'], ['7124', 'Pose & montage', 'p7124', '%']]],
    [`Achats Matières (${sumMat}% CA)`, [['61211', 'Ciment & granulats', 'a61211', '%'], ['61212', 'Acier armatures', 'a61212', '%'], ['61213', 'Adjuvants & coffr.', 'a61213', '%'], ['61219', 'Achats divers', 'a61219', '%']]],
    [`Charges Externes (${sumExt}% CA)`, [['6134', 'Sous-traitance', 'e6134', '%'], ['6132', 'Location engins', 'e6132', '%'], ['6241', 'Transport achats', 'e6241', '%'], ['6141', 'Entretien', 'e6141', '%'], ['6154', 'Assurances', 'e6154', '%'], ['6226', 'Honoraires CAC', 'e6226', '%']]],
    ['BFR, Dette & Fiscalité', [['3421', 'DSO Clients', 'dso', 'j'], ['31xx', 'DIO Stocks', 'dio', 'j'], ['4411', 'DPO Fournisseurs', 'dpo', 'j'], ['6191', 'Dotations / mois', 'dotMensuel', 'DH'], ['2332', 'CapEx / mois', 'capexMensuel', 'DH'], ['IS+', 'Réintégrations/an', 'reintAnnuel', 'DH'], ['IS−', 'Déductions/an', 'deducAnnuel', 'DH']]],
  ];
  return `
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-xl font-bold tracking-tight">Atelier Pilotes &amp; Hypothèses (Pleine page)</h1>
        <p class="text-xs text-[var(--muted-foreground)] mt-0.5">Persisté en base SQLite · Scénario : <strong>${ui.ws.active_scenario.name}</strong> · CA 2026P : ${fmtMoney(ui.ws.model['2026'].totals.ca, true)}</p>
      </div>
      <div class="flex gap-2">
        <button onclick="appActions.resetScenario()" class="px-3 py-1.5 rounded-lg border border-[var(--border)] bg-[var(--card)] text-xs font-semibold">↺ Reset Central</button>
        <button onclick="appActions.closeFullPilotes()" class="px-3 py-1.5 rounded-lg bg-[var(--primary)] text-[var(--primary-foreground)] text-xs font-semibold">← Retour au cockpit</button>
      </div>
    </div>
    <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
      ${cards.map(([t, rows]) => `
        <div class="surface-elevated rounded-xl overflow-hidden">
          <div class="px-3.5 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] text-xs font-bold uppercase tracking-wide">${t}</div>
          <div class="divide-y divide-[var(--card-border)]">
            ${rows.map(([c, l, k, u]) => `<div class="px-3 py-2 flex items-center justify-between gap-2 text-xs"><div class="min-w-0"><span class="font-mono text-[var(--muted-foreground)] mr-1">${c}</span><span>${l}</span></div><div class="flex items-center gap-1 cell-input-bg rounded px-1 shrink-0"><input ${ro} class="fin-num-input" style="width:94px;" type="number" step="${u === '%' ? '0.1' : '1'}" value="${p[k]}" onchange="appActions.updatePilot('${k}',this.value)" /><span class="font-mono opacity-75 pr-0.5">${u}</span></div></div>`).join('')}
          </div>
        </div>`).join('')}
    </div>
    <div class="surface-elevated rounded-xl overflow-hidden">
      <div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] flex flex-wrap justify-between items-center gap-2 text-xs">
        <span class="font-bold uppercase tracking-wide">Calendrier S1–S13 &amp; Ajustements Manuels (MAD)</span>
        <span class="font-mono text-[var(--muted-foreground)]">Plancher : ${fmtMoney(h.plancher, true)} · Lignes : ${fmtMoney(h.ligneBancaire, true)}</span>
      </div>
      <div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse">
        <thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="sticky-col bg-[var(--background)] py-2 px-3 text-left min-w-[190px]">Paramètre Hebdo</th>${WEEKS_13.map(w => `<th class="py-1.5 px-1.5 text-center font-mono whitespace-nowrap">${w.id}<div class="font-normal opacity-75">${w.d.slice(0, 5)}</div></th>`).join('')}</tr></thead>
        <tbody>
          <tr class="border-b border-[var(--card-border)]"><td class="sticky-col bg-[var(--card)] py-2 px-3 font-medium">(+) Ajust. encais. (MAD)</td>${h.adjEnc.map((v, i) => `<td class="cell-input-bg p-1"><input ${ro} class="fin-num-input" style="min-width:86px;" type="number" step="100000" value="${v}" onchange="appActions.updateH13('adjEnc',${i},this.value)" /></td>`).join('')}</tr>
          <tr class="border-b border-[var(--card-border)]"><td class="sticky-col bg-[var(--card)] py-2 px-3 font-medium">(−) Ajust. décais. (MAD)</td>${h.adjDec.map((v, i) => `<td class="cell-input-bg p-1"><input ${ro} class="fin-num-input" style="min-width:86px;" type="number" step="100000" value="${v}" onchange="appActions.updateH13('adjDec',${i},this.value)" /></td>`).join('')}</tr>
        </tbody>
      </table></div>
    </div>`;
}

// -------------------- PILIER 1 : VUE JOUR --------------------
function renderJour() {
  const d = ui.ws.daily, h = ui.ws.active_scenario.h13s, p13 = ui.ws.plan13_ref;
  const ro = isReadOnly() ? 'disabled' : '';
  const totMatin = d.awb_matin + d.bcp_matin + d.caisse_matin;
  const soldeSoir = totMatin + d.lcn_remise_jour - d.virements_attente;
  const liqTot = soldeSoir + h.ligneBancaire;
  const varS1 = ui.ws.week_schedule.filter(w => !w.is_paid).reduce((a, w) => a + (w.is_in ? w.montant : -w.montant), 0);
  const n69 = openLoi69Count();
  const exp69 = ui.ws.week_schedule.filter(w => w.is_loi69 && !w.is_paid).reduce((a, w) => a + w.montant, 0);
  const rTvaCount = ui.ws.recu.tva.filter(x => x !== null).length;
  const rPaieCount = ui.ws.recu.paie.filter(x => x !== null).length;
  const t26 = ui.ws.model['2026'].totals;
  const mJun = ui.ws.model['2026'].months[5];

  const barTot = Math.max(1, d.awb_matin + d.bcp_matin + h.ligneBancaire);
  const wAWB = (d.awb_matin / barTot) * 100, wBCP = (d.bcp_matin / barTot) * 100, wLig = (h.ligneBancaire / barTot) * 100;
  const filteredSched = ui.ws.week_schedule.filter(w => {
    if (ui.jourFilter === 'out') return !w.is_in;
    if (ui.jourFilter === 'in') return w.is_in;
    if (ui.jourFilter === 'loi69') return w.is_loi69;
    return true;
  });

  const alerts = ui.ws.morning_alerts || [];
  const sevTint = { error: 'tint-error', warning: 'tint-warning', success: 'tint-success', primary: 'tint-primary' };
  const alertsHtml = alerts.length ? `
    <div class="space-y-2">
      <div class="flex items-center justify-between gap-2">
        <h2 class="text-xs font-bold uppercase tracking-wide text-[var(--muted-foreground)]">Briefing Matinal 08h30 — 3 Points d'Attention DAF</h2>
        <span class="text-xs font-mono text-[var(--muted-foreground)]">${(ui.ws.monthly_closes || []).filter(c => c.status === 'CLOSED').length}/12 mois 2026 clôturés</span>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
        ${alerts.map(a => {
          const tcls = sevTint[a.severity] || 'tint-primary';
          return `
            <button onclick="appActions.handleAlertAction('${escAttr(a.action_type)}','${escAttr(a.action_target)}')" class="text-left surface-elevated rounded-2xl p-3.5 hover:border-[var(--primary)] transition-colors flex flex-col justify-between gap-2 min-w-0">
              <div class="flex items-center justify-between gap-2">
                <span class="px-2 py-0.5 rounded-full border text-xs font-mono font-semibold whitespace-nowrap ${tcls}">${a.badge}</span>
                <span class="text-sm font-mono font-bold tabular whitespace-nowrap">${a.metric}</span>
              </div>
              <div>
                <div class="text-xs font-bold leading-snug">${a.title}</div>
                <div class="text-xs text-[var(--muted-foreground)] mt-0.5 leading-snug">${a.detail}</div>
              </div>
              <div class="text-xs font-semibold text-[var(--primary)]">${a.action_label}</div>
            </button>`;
        }).join('')}
      </div>
    </div>` : '';

  return `
    <div class="flex flex-wrap items-end justify-between gap-2">
      <div>
        <h1 class="text-xl sm:text-2xl font-bold tracking-tight">Vue Jour — Poste Quotidien DAF</h1>
        <p class="text-xs text-[var(--muted-foreground)] mt-0.5">Menara Préfa Global · Pilotage cash AWB / BCP, échéances S1 et alertes réglementaires</p>
      </div>
      <div class="flex gap-2">
        <button onclick="appActions.openAddFlowModal()" class="px-3 py-1.5 rounded-lg bg-[var(--primary)] text-[var(--primary-foreground)] text-xs font-semibold">+ Ajouter un flux</button>
        <button onclick="appActions.navigate('treso')" class="px-3 py-1.5 rounded-lg border border-[var(--border)] bg-[var(--card)] hover:border-[var(--primary)] text-xs font-semibold">Plan 13S →</button>
      </div>
    </div>

    ${alertsHtml}

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-4">
      <div class="lg:col-span-7 surface-elevated rounded-2xl p-4 sm:p-5 space-y-4">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div class="text-xs font-semibold uppercase tracking-wide text-[var(--muted-foreground)]">Position Cash Consolidée (AWB + BCP + Caisse)</div>
            <div class="text-2xl sm:text-3xl font-bold tabular tracking-tight mt-1">${fmtMoney(soldeSoir, true)}</div>
            <div class="text-xs text-[var(--muted-foreground)] mt-1">Liquidité incl. lignes : <strong class="font-mono text-[var(--foreground)]">${fmtMoney(liqTot, true)}</strong> · Reste S1 : <strong class="font-mono ${varS1 >= 0 ? 'text-[var(--success)]' : 'text-[var(--error)]'}">${varS1 >= 0 ? '+' : ''}${fmtMoney(varS1, true)}</strong></div>
          </div>
          <button onclick="appActions.navigate('treso')" class="text-left p-2.5 rounded-xl border ${p13.lowCash < h.plancher ? 'tint-error' : 'tint-success'} min-w-[148px]">
            <div class="text-xs opacity-85">Point Bas 13S (${p13.lowWeek})</div>
            <div class="text-sm font-mono font-bold tabular mt-0.5">${fmtMoney(p13.lowCash, true)}</div>
          </button>
        </div>
        <div class="space-y-1.5">
          <div class="h-3 rounded-full overflow-hidden flex bg-[var(--background)] border border-[var(--card-border)]">
            <div style="width:${wAWB}%;background:var(--chart-1);"></div>
            <div style="width:${wBCP}%;background:var(--chart-2);"></div>
            <div style="width:${wLig}%;background:color-mix(in srgb, var(--chart-3) 65%, transparent);"></div>
          </div>
          <div class="flex flex-wrap gap-x-4 gap-y-1 text-xs text-[var(--muted-foreground)]">
            <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm" style="background:var(--chart-1);"></span>AWB ${fmtMoney(d.awb_matin, true)}</span>
            <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm" style="background:var(--chart-2);"></span>BCP ${fmtMoney(d.bcp_matin, true)}</span>
            <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm" style="background:var(--chart-3);"></span>Lignes ${fmtMoney(h.ligneBancaire, true)}</span>
          </div>
        </div>
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 pt-1">
          ${[['AWB Matin (MAD)', 'awb_matin', 100000], ['BCP Matin (MAD)', 'bcp_matin', 100000], ['Caisse Usine', 'caisse_matin', 10000], ['LCN du Jour (+)', 'lcn_remise_jour', 100000]].map(([lbl, k, st]) => `
            <label class="p-2 rounded-lg border border-[var(--card-border)] cell-input-bg block">
              <span class="block text-xs text-[var(--muted-foreground)] truncate">${lbl}</span>
              <input ${ro} type="number" step="${st}" value="${d[k]}" onchange="appActions.updateDaily('${k}',this.value)" class="fin-num-input mt-0.5 pl-0" style="text-align:left;min-width:0;" />
            </label>`).join('')}
        </div>
      </div>

      <div class="lg:col-span-5 surface-elevated rounded-2xl p-4 sm:p-5 flex flex-col justify-between gap-2">
        <div class="flex items-center justify-between"><h2 class="text-xs font-bold uppercase tracking-wide text-[var(--muted-foreground)]">Radar Postes à Suivre</h2><button onclick="appActions.navigate('postes')" class="text-xs font-semibold text-[var(--primary)] hover:underline">Tout voir →</button></div>
        <div class="divide-y divide-[var(--card-border)] flex-1">
          ${[
            ['cnss', 'CNSS Damancom', `Échéance le 10 · ${rPaieCount}/12 reçus`, fmtMoney(mJun.s6174 + mJun.tfp + mJun.cotSal, true), 'tint-success', 'OK'],
            ['tva', 'TVA (SIMPL)', `Échéance le 20 · ${rTvaCount}/12 reçus`, fmtMoney(mJun.tvaNette, true), 'tint-primary', ui.ws.active_scenario.pilotes.tvaRegime.slice(0, 4)],
            ['loi69', 'Loi 69-21 (Délais)', n69 > 0 ? `${n69} facture${n69 > 1 ? 's' : ''} à risque · ${fmtMoney(exp69, true)}` : 'Toutes les factures S1 réglées', n69 > 0 ? `Amende ~${fmtMoney(exp69 * 0.0385, true)}` : '0 DH', n69 > 0 ? 'tint-error' : 'tint-success', `${n69} alerte${n69 > 1 ? 's' : ''}`],
            ['is', 'IS & CSS (LF 50-25)', `RNF 2026P : ${fmtMoney(t26.rnf, true)} (${Math.round(t26.tauxIS * 100)}%)`, `Acompte ${fmtMoney(ui.ws.model['2025'].totals.isDu * 0.25, true)}`, t26.rnf >= 100e6 ? 'tint-warning' : 'tint-primary', t26.rnf >= 100e6 ? '≥100M' : '<100M'],
          ].map(([tab, title, sub, val, bcls, blbl]) => `
            <button onclick="appActions.jumpPoste('${tab}')" class="w-full py-2.5 flex items-center justify-between gap-3 text-left hover:bg-[var(--background)] px-2 -mx-2 rounded-lg transition-colors">
              <div class="min-w-0">
                <div class="text-xs font-bold flex items-center gap-2"><span>${title}</span><span class="px-1.5 py-0 rounded text-xs font-mono border ${bcls}">${blbl}</span></div>
                <div class="text-xs text-[var(--muted-foreground)] truncate mt-0.5">${sub}</div>
              </div>
              <div class="text-xs font-mono font-bold tabular whitespace-nowrap shrink-0">${val}</div>
            </button>`).join('')}
        </div>
      </div>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-4">
      <div class="lg:col-span-8 surface-elevated rounded-2xl overflow-hidden min-w-0">
        <div class="px-4 py-3 border-b border-[var(--card-border)] flex flex-wrap items-center justify-between gap-2 bg-[var(--background)]">
          <h2 class="text-xs font-bold uppercase tracking-wide">Échéancier Opérationnel S1 (Pointage Persisté)</h2>
          <div class="flex flex-wrap gap-1">
            ${[['tous', 'Tous'], ['out', 'Décaissements'], ['in', 'Encaissements'], ['loi69', 'Loi 69-21']].map(([k, l]) => `<button onclick="appActions.setSubTab('jourFilter','${k}')" class="px-2.5 py-1 rounded-md border text-xs font-semibold ${ui.jourFilter === k ? 'tint-primary' : 'bg-[var(--card)] border-[var(--card-border)] text-[var(--muted-foreground)]'}">${l}</button>`).join('')}
          </div>
        </div>
        <div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse min-w-[600px]">
          <thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="py-2 px-3 text-left">Date</th><th class="py-2 px-3 text-left">Tiers / Organisme</th><th class="py-2 px-3 text-left">Nature</th><th class="py-2 px-2 text-center">Banque</th><th class="py-2 px-3 text-right">Montant (${ui.unit})</th><th class="py-2 px-3 text-center">Action</th></tr></thead>
          <tbody>
            ${filteredSched.map(w => `
              <tr class="border-b border-[var(--card-border)] last:border-0 ${w.is_paid ? 'opacity-60' : ''} hover:bg-[var(--background)]">
                <td class="py-2 px-3 font-mono whitespace-nowrap">${w.due_date}</td>
                <td class="py-2 px-3 font-semibold">${w.tiers} ${w.is_loi69 && !w.is_paid ? `<span class="ml-1 px-1.5 py-0 rounded border tint-error font-mono text-xs">${w.anciennete}</span>` : ''}</td>
                <td class="py-2 px-3 text-[var(--muted-foreground)]">${w.nature}</td>
                <td class="py-2 px-2 text-center font-mono font-semibold">${w.banque}</td>
                <td class="py-2 px-3 text-right font-mono tabular font-bold ${w.is_in ? 'text-[var(--success)]' : ''}">${w.is_in ? '+' : '−'}${fmtMoney(w.montant)}</td>
                <td class="py-1.5 px-3 text-center"><button onclick="appActions.toggleSchedule(${w.id})" class="px-2.5 py-1 rounded-md border text-xs font-semibold whitespace-nowrap ${w.is_paid ? 'tint-success' : 'border-[var(--primary)] text-[var(--primary)] hover:bg-[var(--background)]'}">${w.is_paid ? '✓ Pointé' : 'Pointer'}</button></td>
              </tr>`).join('')}
          </tbody>
        </table></div>
      </div>

      <div class="lg:col-span-4 surface-elevated rounded-2xl overflow-hidden flex flex-col">
        <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--background)] space-y-2">
          <div class="flex items-center justify-between"><h2 class="text-xs font-bold uppercase tracking-wide">Cadence DAF</h2><button onclick="appActions.openAddTaskModal()" class="text-xs font-semibold text-[var(--primary)] hover:underline">+ Tâche</button></div>
          <div class="flex gap-1">
            ${[['journalier', 'Jour'], ['mensuel', 'Mois'], ['trimestriel', 'Trim.'], ['annuel', 'An']].map(([k, l]) => `<button onclick="appActions.setSubTab('orgCadence','${k}')" class="flex-1 py-1 rounded-md border text-xs font-semibold ${ui.orgCadence === k ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'bg-[var(--card)] border-[var(--card-border)] text-[var(--muted-foreground)]'}">${l}</button>`).join('')}
          </div>
        </div>
        <div class="divide-y divide-[var(--card-border)] flex-1">
          ${(ui.ws.org_tasks[ui.orgCadence] || []).map(t => `
            <div class="p-3 flex items-start justify-between gap-2 text-xs hover:bg-[var(--background)]">
              <div class="min-w-0">
                <div class="flex items-center gap-1.5"><span class="font-mono font-bold text-[var(--primary)]">${t.echeance}</span><span class="text-[var(--muted-foreground)]">· ${t.pole}</span></div>
                <div class="font-medium mt-0.5 leading-snug">${t.tache}</div>
                <div class="text-[var(--muted-foreground)] mt-0.5">${t.responsable}</div>
              </div>
              <button onclick="appActions.cycleTask(${t.id})" class="px-2 py-0.5 rounded-md border text-xs font-semibold shrink-0 whitespace-nowrap ${t.statut === 'Validé' ? 'tint-success' : t.statut === 'En cours' ? 'tint-warning' : 'border-[var(--border)] text-[var(--muted-foreground)]'}">${t.statut}</button>
            </div>`).join('')}
        </div>
      </div>
    </div>`;
}

// -------------------- PILIER 2 : ÉTATS & RATIOS --------------------
function renderEtats() {
  const model = ui.ws.model, y = ui.selectedYear, ro = isReadOnly() ? 'disabled' : '';
  const tY = model[String(y)].totals, rY = model[String(y)].ratios;
  const prevY = model[String(YEARS[Math.max(0, YEARS.indexOf(y) - 1)])];
  const dCA = y === 2024 ? rY.growthCA : ((tY.ca - prevY.totals.ca) / prevY.totals.ca) * 100;
  const dEBE = y === 2024 ? 0.6 : rY.margeEBE - prevY.ratios.margeEBE;

  const kpiStrip = `
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
      ${[
        ['Chiffre d\'Affaires HT', fmtMoney(tY.ca, true), `${fmtSignedPct(dCA)} vs N-1`, dCA >= 0 ? 'tint-success' : 'tint-error', YEARS.map(x => model[String(x)].totals.ca), 'var(--chart-1)', 'CPC!712', 'CA HT = 712100 + 712200 + 7124', 'scenarios'],
        ['Marge EBE (EBITDA)', fmtPct(rY.margeEBE), `${dEBE >= 0 ? '+' : ''}${dEBE.toFixed(1)} pt · ${fmtMoney(tY.ebe)}`, dEBE >= 0 ? 'tint-success' : 'tint-warning', YEARS.map(x => model[String(x)].ratios.margeEBE), 'var(--chart-2)', 'ESG!EBE', 'Marge EBE = EBE / CA HT', 'cgnc'],
        ['Rentabilité (ROE)', fmtPct(rY.roe), `ROCE ${fmtPct(rY.roce)}`, rY.roe >= 15 ? 'tint-success' : 'tint-warning', YEARS.map(x => model[String(x)].ratios.roe), 'var(--chart-1)', 'RATIO!ROE', 'ROE = RN / Capitaux Propres · ROCE = EBIT(1−IS)/Cap. Employés', 'cgnc'],
        ['Cycle Cash (BFR)', `${Math.round(rY.ccc)} j`, `RN ${fmtMoney(tY.rn, true)}`, rY.ccc <= 65 ? 'tint-success' : 'tint-warning', YEARS.map(x => model[String(x)].ratios.ccc), rY.ccc <= 65 ? 'var(--chart-2)' : 'var(--chart-3)', 'RATIO!CCC', 'CCC = DSO Clients + DIO Stocks − DPO Fournisseurs', 'cgnc'],
      ].map(([lbl, val, sub, bcls, series, color, ref, fx, ptab]) => `
        <button onclick="appActions.inspectCell('${ref}','${escAttr(lbl)} (${y})','${escAttr(val)}','${escAttr(fx)}','${ptab}')" class="text-left surface-elevated rounded-2xl p-3.5 hover:border-[var(--primary)] transition-colors flex flex-col justify-between gap-2 min-w-0">
          <div class="text-xs font-semibold text-[var(--muted-foreground)] truncate">${lbl} <span class="font-mono">${y}${y <= 2025 ? 'R' : 'P'}</span></div>
          <div class="text-xl xl:text-2xl font-bold font-mono tabular tracking-tight whitespace-nowrap">${val}</div>
          <div class="flex items-center justify-between gap-2 min-w-0">
            <span class="inline-block px-2 py-0.5 rounded-full border text-xs font-mono font-semibold whitespace-nowrap ${bcls}">${sub}</span>
            <div class="shrink-0 w-14 overflow-hidden">${sparkSVG(series, color)}</div>
          </div>
        </button>`).join('')}
    </div>`;

  const tabs = subPillBar([
    { label: 'Analyse', items: [['ratios', 'Ratios & Comparateur'], ['budget', 'Budget vs Réel'], ['reconcil', 'Réconciliation'], ['cloture', 'Clôture Mensuelle']] },
    { label: 'États CGNC', items: [['cpc', 'CPC (Dépliable)'], ['bilan', 'Bilan CGNC'], ['esg', 'ESG'], ['tfr', 'TFR'], ['etic', 'ETIC (16 tab.)']] },
  ], ui.etatsTab, 'etatsTab');

  let content = '';
  if (ui.etatsTab === 'ratios') {
    const structMax = Math.max(1, Math.abs(tY.fr), Math.abs(tY.bfg), Math.abs(tY.tn)) * 1.15;
    const levClamped = Math.min(1, Math.max(0.03, Math.max(0, rY.levier) / 3.0));
    const arcLen = 175.93, dashLen = (levClamped * arcLen).toFixed(1);
    const levColor = rY.levier < 2.5 ? 'var(--chart-2)' : 'var(--error)';
    const eqBox = (lbl, val, tok, plain = false) => `
      <div class="rounded-xl px-1.5 py-2 text-center border flex-1 min-w-0" style="${plain ? 'background:var(--background);border-color:var(--border);' : `background:color-mix(in srgb, ${tok} 14%, var(--card));border-color:color-mix(in srgb, ${tok} 45%, transparent);`}">
        <div class="text-xs text-[var(--muted-foreground)] whitespace-nowrap truncate">${lbl}</div>
        <div class="text-sm font-mono font-bold tabular mt-0.5 whitespace-nowrap" style="color:${plain ? 'var(--foreground)' : tok};">${val}</div>
      </div>`;
    const topCharts = ui.ratioViewMode === 'compare' ? '' : `
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div class="lg:col-span-6 xl:col-span-7 surface-elevated rounded-2xl p-4 overflow-hidden min-w-0">
          <div class="flex flex-wrap justify-between items-center gap-2 mb-2">
            <h2 class="text-xs font-bold uppercase tracking-wide">Trajectoire CA, EBE &amp; Marges (${ui.granularity === 'annuel' ? '2024–2028' : ui.selectedYear})</h2>
            <span class="text-xs font-mono text-[var(--muted-foreground)]">Unité : ${ui.unit}</span>
          </div>
          <div class="overflow-x-auto">${renderComboChartSVG(getCols(), fmtMoney)}</div>
        </div>
        <div class="lg:col-span-6 xl:col-span-5 surface-elevated rounded-2xl p-4 space-y-4 min-w-0">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <h2 class="text-xs font-bold uppercase tracking-wide">Diagnostic BFR &amp; Covenants (${y})</h2>
            <button onclick="appActions.openPilotesTab('cgnc')" class="text-xs font-semibold text-[var(--primary)] hover:underline whitespace-nowrap">Ajuster →</button>
          </div>
          <div class="flex items-center gap-1 text-xs">
            ${eqBox('DSO', `${Math.round(rY.dso)} j`, 'var(--chart-2)')}
            <span class="font-mono font-bold text-[var(--muted-foreground)] shrink-0">+</span>
            ${eqBox('DIO', `${Math.round(rY.dio)} j`, 'var(--chart-1)')}
            <span class="font-mono font-bold text-[var(--muted-foreground)] shrink-0">−</span>
            ${eqBox('DPO', `${Math.round(rY.dpo)} j`, 'var(--chart-3)')}
            <span class="font-mono font-bold text-[var(--muted-foreground)] shrink-0">=</span>
            ${eqBox('BFR', `${Math.round(rY.ccc)} j`, 'var(--foreground)', true)}
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-12 gap-3 pt-2 border-t border-[var(--card-border)] items-center">
            <div class="sm:col-span-7 space-y-2 text-xs min-w-0">
              ${[['FR (Fonds roul.)', tY.fr, 'var(--chart-1)'], ['BFG', tY.bfg, 'var(--chart-3)'], ['Tréso. Nette', tY.tn, tY.tn >= 0 ? 'var(--chart-2)' : 'var(--error)']].map(([l, v, c]) => `
                <div class="space-y-0.5">
                  <div class="flex justify-between gap-2"><span class="whitespace-nowrap">${l}</span><span class="font-mono font-bold tabular whitespace-nowrap">${fmtMoney(v, true)}</span></div>
                  <div class="h-2.5 rounded-full bg-[var(--background)] overflow-hidden"><div class="h-full rounded-full" style="width:${Math.min(100, Math.max(4, (Math.abs(v) / structMax) * 100))}%;background:${c};"></div></div>
                </div>`).join('')}
            </div>
            <div class="sm:col-span-5 flex flex-col items-center justify-center text-center">
              <div class="text-xs font-semibold text-[var(--muted-foreground)] mb-1">Levier DN / EBE</div>
              <svg viewBox="0 0 160 98" class="w-36 h-auto" role="img" aria-label="Jauge levier DN sur EBE">
                <path d="M 24 78 A 56 56 0 0 1 136 78" fill="none" stroke="var(--card-border)" stroke-width="11" stroke-linecap="round"/>
                <path d="M 24 78 A 56 56 0 0 1 136 78" fill="none" stroke="${levColor}" stroke-width="11" stroke-linecap="round" stroke-dasharray="${dashLen} ${arcLen}"/>
                <line x1="121" y1="54" x2="135" y2="46" stroke="var(--foreground)" stroke-width="2"/>
                <text x="80" y="72" text-anchor="middle" font-size="18" font-weight="700" fill="var(--foreground)">${rY.levier.toFixed(2).replace('.', ',')}×</text>
                <text x="80" y="92" text-anchor="middle" font-size="12" fill="${rY.levier < 2.5 ? 'var(--success)' : 'var(--error)'}">max 2,5× · ${rY.levier < 2.5 ? 'OK' : 'Alerte'}</text>
              </svg>
            </div>
          </div>
        </div>
      </div>`;
    content = `${topCharts}${renderRatiosModule(ui, fmtPct, escAttr)}`;
  } else if (ui.etatsTab === 'cpc') {
    const cols = getCols();
    const row = (lbl, key, opts = {}) => {
      const cls = opts.total ? 'row-total' : opts.sub ? 'row-subtotal' : 'border-b border-[var(--card-border)] hover:bg-[var(--background)]';
      const indent = opts.child ? 'pl-8 text-[var(--muted-foreground)]' : 'px-3';
      const sign = opts.neg ? -1 : 1;
      const chev = opts.group ? `<button onclick="appActions.toggleExp('${opts.group}')" class="font-mono text-[var(--primary)] mr-1.5 w-3 inline-block">${ui.expanded[opts.group] ? '▾' : '▸'}</button>` : '';
      return `<tr class="${cls}"><td class="sticky-col ${opts.total ? 'row-total' : opts.sub ? 'row-subtotal' : 'bg-[var(--card)]'} py-1.5 ${indent} whitespace-nowrap">${chev}${opts.code ? `<span class="font-mono opacity-65 mr-1.5">${opts.code}</span>` : ''}${lbl}</td>${cols.map(c => { const v = sign * c.get(key); return `<td onclick="appActions.inspectCell('CPC!${opts.code || key}','${escAttr(lbl)} (${c.label})','${escAttr(fmtMoney(v, true))}','${escAttr(opts.fx || 'Agrégat CGNC v2 calculé côté serveur')}','cgnc')" class="fin-cell-btn py-1.5 px-2.5 text-right font-mono tabular whitespace-nowrap ${v < 0 ? 'text-[var(--error)]' : ''} ${c.isTotal && !opts.total ? 'bg-[var(--background)] font-semibold' : ''}">${fmtMoney(v)}</td>`; }).join('')}</tr>`;
    };
    content = `<div class="surface-elevated rounded-2xl overflow-hidden"><div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] flex flex-wrap justify-between gap-2 text-xs"><span class="font-bold uppercase">Compte de Produits et Charges (CGNC) — ${ui.unit}</span><span class="font-mono text-[var(--success)]">Contrôle CPC ↔ Comptes C2 : 0.00 DH</span></div><div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse"><thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="sticky-col bg-[var(--background)] py-2 px-3 text-left min-w-[200px] sm:min-w-[270px]">Poste / Compte CGNC</th>${cols.map(c => `<th class="py-2 px-2.5 text-right whitespace-nowrap ${c.isFocus ? 'year-pill-focus' : c.isTotal ? 'bg-[var(--card)]' : ''}">${c.label}<div class="font-mono font-normal opacity-75">${c.tag}</div></th>`).join('')}</tr></thead><tbody>
      ${row('Ventes biens & services', 'ca', { sub: true, group: 'ventes', code: '712', fx: '712100 + 712200 + 7124' })}
      ${ui.expanded.ventes ? row('Produits finis préfabriqués', 'v7121', { child: true, code: '712100' }) + row('Chutes et rebuts', 'v7122', { child: true, code: '712200' }) + row('Pose et montage chantier', 'v7124', { child: true, code: '7124' }) : ''}
      ${row('Achats consommés matières', 'achats', { neg: true, sub: true, group: 'achats', code: '612', fx: '61211+61212+61213+61219' })}
      ${ui.expanded.achats ? row('Ciment et granulats', 'a61211', { neg: true, child: true, code: '61211' }) + row('Acier (armatures)', 'a61212', { neg: true, child: true, code: '61212' }) + row('Adjuvants et coffrages', 'a61213', { neg: true, child: true, code: '61213' }) + row('Achats divers', 'a61219', { neg: true, child: true, code: '61219' }) : ''}
      ${row('Autres charges externes', 'externes', { neg: true, sub: true, group: 'externes', code: '613/614' })}
      ${ui.expanded.externes ? row('Location engins chantier', 'e6132', { neg: true, child: true, code: '613200' }) + row('Sous-traitance chantier', 'e6134', { neg: true, child: true, code: '613400' }) + row('Entretien & réparations', 'e6141', { neg: true, child: true, code: '614100' }) + row('Assurances', 'e6154', { neg: true, child: true, code: '615400' }) + row('Honoraires (CAC/jur.)', 'e6226', { neg: true, child: true, code: '622600' }) + row('Transport sur achats', 'e6241', { neg: true, child: true, code: '624100' }) + row('Divers externes', 'e6189', { neg: true, child: true, code: '618900' }) : ''}
      ${row('VALEUR AJOUTÉE (VA)', 'va', { sub: true, fx: 'CA − Achats 612 − Charges externes' })}
      ${row('Impôts et taxes', 'impotsTax', { neg: true, code: '616' })}
      ${row('Charges de personnel', 'personnel', { neg: true, sub: true, group: 'personnel', code: '617' })}
      ${ui.expanded.personnel ? row('Salaires Production', 's6171', { neg: true, child: true, code: '617100' }) + row('Salaires Administration', 's6172', { neg: true, child: true, code: '617200' }) + row('CNSS/AMO/AF patronales', 's6174', { neg: true, child: true, code: '617400' }) : ''}
      ${row('EXCÉDENT BRUT D\'EXPLOITATION (EBE)', 'ebe', { sub: true, fx: 'VA − Impôts & taxes − Personnel' })}
      ${row('Dotations d\'exploitation', 'dot', { neg: true, code: '619100' })}
      ${row('RÉSULTAT D\'EXPLOITATION', 'rex', { sub: true, fx: 'EBE − Dotations' })}
      ${row('Charges financières (intérêts)', 'interets', { neg: true, code: '631300' })}
      ${row('RÉSULTAT COURANT AVANT IMPÔTS', 'rcai', { sub: true, fx: 'REX − Charges financières' })}
      ${row('Impôts sur résultats (IS + CSS)', 'is', { neg: true, code: '670000', fx: 'Module IS LF 50-25 (20%/35% + CM + CSS)' })}
      ${row('RÉSULTAT NET DE L\'EXERCICE', 'rn', { total: true, fx: 'RCAI − IS − CSS' })}
    </tbody></table></div></div>`;
  } else if (ui.etatsTab === 'bilan') {
    const yCols = YEARS.map(yr => ({ yr, label: `${yr}`, tag: yr <= 2025 ? 'RÉEL' : 'PROJ.', get: k => model[String(yr)].totals[k] }));
    const eqMax = Math.max(0, ...YEARS.map(yr => Math.abs(model[String(yr)].totals.eqCheck)));
    const bRow = (lbl, k, cls = '') => `<tr class="${cls || 'border-b border-[var(--card-border)] hover:bg-[var(--background)]'}"><td class="sticky-col ${cls || 'bg-[var(--card)]'} py-1.5 px-3 whitespace-nowrap">${lbl}</td>${yCols.map(c => `<td class="py-1.5 px-3 text-right font-mono tabular whitespace-nowrap ${c.yr === y ? 'font-semibold' : ''}">${fmtMoney(c.get(k))}</td>`).join('')}</tr>`;
    content = `<div class="surface-elevated rounded-2xl overflow-hidden"><div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] flex flex-wrap justify-between gap-2 text-xs"><span class="font-bold uppercase">Bilan CGNC Synthétique (2024–2028 · ${ui.unit})</span><span class="font-mono font-bold text-[var(--success)]">Contrôle Actif − Passif = ${eqMax < 0.01 ? '0.00' : eqMax.toFixed(2)} DH</span></div><div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse min-w-[680px]"><thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="sticky-col bg-[var(--background)] py-2 px-3 text-left min-w-[235px]">Masse Bilan</th>${yCols.map(c => `<th class="py-2 px-3 text-right ${c.yr === y ? 'year-pill-focus' : ''}">${c.label} <span class="font-normal opacity-75">${c.tag}</span></th>`).join('')}</tr></thead><tbody>
      <tr class="row-section"><td colspan="6" class="py-1 px-3">ACTIF</td></tr>
      ${bRow('Actif immobilisé net (Cl. 2)', 'immobNet')}${bRow('Stocks (Cl. 31)', 'stocks')}${bRow('Clients & créances (Cl. 34)', 'clients')}${bRow('Trésorerie-Actif (Cl. 51)', 'tnActif')}${bRow('TOTAL ACTIF NET', 'totalActif', 'row-total')}
      <tr class="row-section"><td colspan="6" class="py-1 px-3">PASSIF</td></tr>
      ${bRow('Capitaux propres (Cl. 11)', 'cp')}${bRow('Provisions durables (Cl. 15)', 'provDur')}${bRow('Dettes de financement (Cl. 14)', 'dettesFin')}${bRow('FINANCEMENT PERMANENT', 'finPerm', 'row-subtotal')}${bRow('Fournisseurs (4411/4413)', 'fourn')}${bRow('Dettes fiscales & sociales (444/445)', 'dettesFisc')}${bRow('Trésorerie-Passif (Cl. 55)', 'tresPassif')}${bRow('TOTAL PASSIF NET', 'totalActif', 'row-total')}
    </tbody></table></div></div>`;
  } else if (ui.etatsTab === 'esg') {
    const cols = getCols();
    const eRow = (lbl, k, opts = {}) => `<tr class="${opts.total ? 'row-total' : opts.sub ? 'row-subtotal' : 'border-b border-[var(--card-border)]'}"><td class="sticky-col ${opts.total ? 'row-total' : opts.sub ? 'row-subtotal' : 'bg-[var(--card)]'} py-1.5 px-3 whitespace-nowrap">${lbl}</td>${cols.map(c => `<td class="py-1.5 px-2.5 text-right font-mono tabular whitespace-nowrap">${fmtMoney((opts.neg ? -1 : 1) * c.get(k))}</td>`).join('')}</tr>`;
    content = `<div class="surface-elevated rounded-2xl overflow-hidden"><div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] text-xs font-bold uppercase">État des Soldes de Gestion (ESG — ${ui.unit})</div><div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse"><thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="sticky-col bg-[var(--background)] py-2 px-3 text-left min-w-[235px]">Solde Intermédiaire</th>${cols.map(c => `<th class="py-2 px-2.5 text-right whitespace-nowrap">${c.label}</th>`).join('')}</tr></thead><tbody>${eRow('Production de l\'exercice', 'ca', { sub: true })}${eRow('Consommation achats', 'achats', { neg: true })}${eRow('Services externes', 'externes', { neg: true })}${eRow('VALEUR AJOUTÉE (VA)', 'va', { sub: true })}${eRow('Impôts et taxes', 'impotsTax', { neg: true })}${eRow('Charges de personnel', 'personnel', { neg: true })}${eRow('EXCÉDENT BRUT D\'EXPLOITATION (EBE)', 'ebe', { total: true })}${eRow('CAPACITÉ D\'AUTOFINANCEMENT (CAF)', 'caf', { sub: true })}</tbody></table></div></div>`;
  } else if (ui.etatsTab === 'tfr') {
    const yCols = YEARS.map(yr => ({ yr, label: `${yr}`, get: k => model[String(yr)].totals[k] }));
    const r = (l, k, c = '') => `<tr class="${c || 'border-b border-[var(--card-border)]'}"><td class="py-2 px-3 whitespace-nowrap">${l}</td>${yCols.map(x => `<td class="py-2 px-3 text-right font-mono tabular ${x.yr === y ? 'font-semibold' : ''}">${fmtMoney(x.get(k))}</td>`).join('')}</tr>`;
    content = `<div class="surface-elevated rounded-2xl overflow-hidden"><div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] flex flex-wrap justify-between gap-2 text-xs"><span class="font-bold uppercase">TFR — Synthèse des Masses (${ui.unit})</span><span class="font-mono font-bold text-[var(--success)]">FR − BFG − TN = ${Math.abs(tY.tfrCheck) < 0.01 ? '0.00' : tY.tfrCheck.toFixed(2)} DH</span></div><div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse min-w-[600px]"><thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="py-2 px-3 text-left">Agrégat</th>${yCols.map(x => `<th class="py-2 px-3 text-right ${x.yr === y ? 'year-pill-focus' : ''}">${x.label}</th>`).join('')}</tr></thead><tbody>${r('Financement Permanent', 'finPerm')}${r('Actif Immobilisé Net', 'immobNet')}${r('FONDS DE ROULEMENT (FR)', 'fr', 'row-subtotal')}${r('Actif Circulant HT', 'acHT')}${r('Passif Circulant HT', 'passifCirc')}${r('BESOIN DE FINANCEMENT GLOBAL (BFG)', 'bfg', 'row-subtotal')}${r('TRÉSORERIE NETTE (FR − BFG)', 'tn', 'row-total')}</tbody></table></div></div>`;
  } else if (ui.etatsTab === 'etic') {
    const list = [['A1', 'Méthodes d\'évaluation', 'Saisie'], ['A2', 'Dérogations', 'Saisie'], ['A3', 'Changements méthodes', 'Saisie'], ['B2', 'Immobilisations', 'Auto'], ['B2 bis', 'Amortissements', 'Auto'], ['B4', 'Provisions', 'Auto'], ['B5', 'Créances & B5 bis', 'Auto'], ['B6', 'Dettes & B6 bis', 'Auto'], ['B9', 'Sûretés & Cautions BTP', 'Saisie+Auto'], ['B11', 'Charges à répartir', 'Saisie'], ['B12', 'Détail CPC', 'Auto'], ['B14', 'Passage fiscal (IS)', 'Auto'], ['C1', 'Capital social', 'Saisie'], ['C2', 'Affectation résultats', 'Auto'], ['C3', 'Résultats 3 ans', 'Auto'], ['C5', 'Effectifs (Paie)', 'Auto']];
    content = `<div class="grid grid-cols-1 lg:grid-cols-12 gap-4"><div class="lg:col-span-7 grid grid-cols-2 sm:grid-cols-4 gap-2">${list.map(([c, t, ty]) => `<button onclick="appActions.setSubTab('eticCode','${c}')" class="text-left p-2.5 rounded-xl border text-xs transition-colors ${ui.eticCode === c ? 'tint-primary font-semibold' : 'bg-[var(--card)] border-[var(--card-border)] hover:border-[var(--border)]'}"><div class="flex justify-between font-mono"><span>${c}</span><span class="opacity-70">${ty}</span></div><div class="mt-0.5 truncate">${t}</div></button>`).join('')}</div><div class="lg:col-span-5 surface-elevated rounded-2xl p-5 text-xs space-y-3"><div class="font-mono font-bold text-sm text-[var(--primary)]">Tableau ETIC ${ui.eticCode}</div><p class="text-[var(--muted-foreground)] leading-relaxed">Alimenté par le moteur serveur CGNC v2 (Bilan, CPC, IS B14, Paie C5). Contrôles d'intégrité à <strong>0.00 DH</strong>.</p><a href="/api/export/pack-conseil.html" target="_blank" class="inline-block px-3.5 py-2 rounded-lg border border-[var(--border)] bg-[var(--background)] font-semibold hover:border-[var(--primary)]">↗ Ouvrir Pack Conseil Imprimable</a></div></div>`;
  } else if (ui.etatsTab === 'budget') {
    const b = ui.ws.active_scenario.budget_2026, t26 = model['2026'].totals;
    const rows = [['Chiffre d\'affaires HT', 'ca', t26.ca], ['Achats consommés (612)', 'mat', t26.achats], ['Charges externes (613/614)', 'ext', t26.externes], ['Charges personnel (617)', 'pers', t26.personnel], ['EBE / EBITDA', 'ebe', t26.ebe], ['Résultat net', 'rn', t26.rn], ['Trésorerie nette', 'tn', t26.tn]];
    content = `<div class="surface-elevated rounded-2xl overflow-hidden"><div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] text-xs font-bold uppercase">Budget 2026 vs Modèle Actif (Persisté SQLite · MAD)</div><div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse min-w-[600px]"><thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="py-2 px-3 text-left">Rubrique</th><th class="py-2 px-3 text-right">Modèle 2026P</th><th class="py-2 px-3 text-right cell-input-bg">Budget Validé (MAD)</th><th class="py-2 px-3 text-right">Écart (${ui.unit})</th><th class="py-2 px-3 text-right">Écart %</th></tr></thead><tbody>${rows.map(([l, k, mod]) => { const bv = Number(b[k] || 0); const d = mod - bv; const pct = bv ? (d / bv) * 100 : 0; return `<tr class="border-b border-[var(--card-border)]"><td class="py-2 px-3 font-medium">${l}</td><td class="py-2 px-3 text-right font-mono tabular">${fmtMoney(mod)}</td><td class="py-1 px-2 cell-input-bg text-right"><input ${ro} class="fin-num-input" style="max-width:130px;" type="number" step="500000" value="${bv}" onchange="appActions.updateBudget('${k}',this.value)" /></td><td class="py-2 px-3 text-right font-mono tabular font-semibold">${fmtMoney(d)}</td><td class="py-2 px-3 text-right font-mono tabular ${Math.abs(pct) > 10 ? 'text-[var(--warning)]' : ''}">${pct >= 0 ? '+' : ''}${pct.toFixed(1)}%</td></tr>`; }).join('')}</tbody></table></div></div>`;
  } else if (ui.etatsTab === 'cloture') {
    content = renderClotureMensuelle();
  } else {
    const rec = ui.ws.active_scenario.reconcil;
    const rows = [['CA HT 2025', 'ca25', model['2025'].totals.ca], ['Résultat Net 2025', 'rn25', model['2025'].totals.rn], ['Trésorerie Nette 31/12/2025', 'tn25', model['2025'].totals.tn], ['CA HT 2024', 'ca24', model['2024'].totals.ca]];
    content = `<div class="surface-elevated rounded-2xl overflow-hidden"><div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] text-xs font-bold uppercase">Réconciliation Modèle vs États Officiels Déposés (MAD)</div><div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse min-w-[540px]"><thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="py-2 px-3 text-left">Rubrique</th><th class="py-2 px-3 text-right">Modèle (MAD)</th><th class="py-2 px-3 text-right cell-input-bg">Officiel Déposé</th><th class="py-2 px-3 text-right">Écart</th></tr></thead><tbody>${rows.map(([l, k, mod]) => { const raw = rec[k] || ''; const num = parseFloat(raw); const has = !isNaN(num); const diff = has ? mod - num : null; return `<tr class="border-b border-[var(--card-border)]"><td class="py-2 px-3 font-medium">${l}</td><td class="py-2 px-3 text-right font-mono tabular">${Math.round(mod).toLocaleString('fr-FR')}</td><td class="py-1 px-2 cell-input-bg text-right"><input ${ro} class="fin-num-input" style="max-width:140px;" type="number" step="1000" value="${raw}" placeholder="À saisir" onchange="appActions.updateReconcil('${k}',this.value)" /></td><td class="py-2 px-3 text-right font-mono tabular ${has && Math.abs(diff) > 1000 ? 'text-[var(--error)] font-bold' : 'text-[var(--success)]'}">${has ? Math.round(diff).toLocaleString('fr-FR') : '—'}</td></tr>`; }).join('')}</tbody></table></div></div>`;
  }

  const packHref = `/api/export/pack-conseil.html?ratios=${encodeURIComponent(ui.ratioSelected.join(','))}&mode=${encodeURIComponent(ui.ratioCompareMode)}&year=${ui.selectedYear}`;
  return `
    <div class="flex flex-wrap items-end justify-between gap-2">
      <div>
        <h1 class="text-xl sm:text-2xl font-bold tracking-tight">États de Synthèse &amp; Ratios</h1>
        <p class="text-xs text-[var(--muted-foreground)] mt-0.5">Menara Préfa Global · Scénario <strong>${ui.ws.active_scenario.name}</strong> · Cliquez une cellule pour audit CGNC</p>
      </div>
      <div class="flex gap-2">
        <a href="${packHref}" target="_blank" class="px-3 py-1.5 rounded-lg border border-[var(--border)] bg-[var(--card)] hover:border-[var(--primary)] text-xs font-semibold">↗ Pack Conseil</a>
        <button onclick="appActions.openPilotesTab('cgnc')" class="px-3 py-1.5 rounded-lg border border-[var(--border)] bg-[var(--card)] hover:border-[var(--primary)] text-xs font-semibold">⚙ Simuler un pilote</button>
      </div>
    </div>
    ${kpiStrip}${tabs}${content}`;
}

function renderClotureMensuelle() {
  const closes = ui.ws.monthly_closes || [];
  const m26 = ui.ws.model['2026'].months;
  const closedCnt = closes.filter(c => c.status === 'CLOSED').length;
  const selIdx = Math.max(0, Math.min(11, ui.selectedCloseMonth));
  const selClose = closes.find(c => c.month_index === selIdx) || { month_index: selIdx, status: 'OPEN', comment: '', closed_by: null, closed_at: null, snapshot: {} };
  const isClosed = selClose.status === 'CLOSED';
  const mData = (isClosed && selClose.snapshot && selClose.snapshot.ca) ? selClose.snapshot : m26[selIdx];
  const ro = isReadOnly();
  const isDaf = ui.ws.user?.role === 'DAF';

  return `
    <div class="space-y-4">
      <div class="surface-elevated rounded-2xl p-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div class="text-xs font-bold uppercase tracking-wide flex items-center gap-2">
            <span>Clôture &amp; Gel Mensuel 2026</span>
            <span class="px-2 py-0.5 rounded-full border tint-primary font-mono">${closedCnt}/12 mois clôturés</span>
          </div>
          <p class="text-xs text-[var(--muted-foreground)] mt-0.5">Les mois clôturés sont figés dans SQLite : les simulations de l'Atelier Pilotes n'impactent que les mois ouverts, et les Reçus TVA/Paie sont verrouillés (HTTP 409).</p>
        </div>
        <a href="/api/export/pack-conseil.html?ratios=${encodeURIComponent(ui.ratioSelected.join(','))}&mode=${encodeURIComponent(ui.ratioCompareMode)}&year=${ui.selectedYear}" target="_blank" class="px-3 py-1.5 rounded-lg border border-[var(--primary)] text-[var(--primary)] bg-[var(--card)] hover:bg-[var(--background)] text-xs font-semibold">↗ Voir dans Pack Conseil</a>
      </div>

      <div class="grid grid-cols-1 xl:grid-cols-12 gap-4 items-start">
        <div class="xl:col-span-7 grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-2.5">
          ${MONTHS_FR.map((mName, idx) => {
            const c = closes.find(x => x.month_index === idx) || { status: 'OPEN', comment: '' };
            const closed = c.status === 'CLOSED';
            const active = idx === selIdx;
            const mm = (closed && c.snapshot && c.snapshot.ca) ? c.snapshot : m26[idx];
            return `
              <button onclick="appActions.selectCloseMonth(${idx})" class="text-left surface-elevated rounded-xl p-3 transition-all ${active ? 'surface-active-ring' : 'hover:border-[var(--primary)]'}">
                <div class="flex items-center justify-between gap-1 text-xs">
                  <span class="font-bold">${mName} 26</span>
                  <span class="px-1.5 py-0 rounded-full border font-mono text-xs ${closed ? 'tint-success' : 'border-[var(--border)] text-[var(--muted-foreground)]'}">${closed ? '🔒' : '○'}</span>
                </div>
                <div class="text-sm font-mono font-bold tabular mt-2">${fmtMoney(mm.ca, true)}</div>
                <div class="text-xs mt-1 truncate ${closed ? 'text-[var(--success)]' : 'text-[var(--muted-foreground)]'}">${closed ? 'Clôturé · figé' : 'Ouvert · forecast'}</div>
              </button>`;
          }).join('')}
        </div>

        <div class="xl:col-span-5 surface-elevated rounded-2xl p-4 space-y-3.5 text-xs">
          <div class="flex items-start justify-between gap-2 pb-2.5 border-b border-[var(--card-border)]">
            <div>
              <h2 class="text-sm font-bold">${MONTHS_FR[selIdx]} 2026</h2>
              <div class="text-xs text-[var(--muted-foreground)] mt-0.5">${isClosed ? `Clôturé par ${selClose.closed_by || 'DAF'} · ${(selClose.closed_at || '').replace('T', ' ').replace('Z', '')}` : 'Période ouverte (recalculée en direct par les Pilotes)'}</div>
            </div>
            <span class="px-2.5 py-1 rounded-full border font-semibold whitespace-nowrap ${isClosed ? 'tint-success' : 'tint-warning'}">${isClosed ? '🔒 Clôturé & Gelé' : '○ Ouvert'}</span>
          </div>

          <div class="grid grid-cols-2 gap-2.5">
            ${[
              ['CA HT', fmtMoney(mData.ca, true)],
              ['EBE', fmtMoney(mData.ebe, true)],
              ['Résultat Exploit.', fmtMoney(mData.rex, true)],
              ['TVA Nette', fmtMoney(mData.tvaNette, true)],
              ['Paie Nette', fmtMoney(mData.netPaie, true)],
              ['CapEx', fmtMoney(mData.capex, true)],
            ].map(([l, v]) => `<div class="p-2.5 rounded-xl bg-[var(--background)] border border-[var(--card-border)]"><div class="text-[var(--muted-foreground)]">${l}</div><div class="font-mono font-bold tabular text-sm mt-0.5">${v}</div></div>`).join('')}
          </div>

          <label class="block space-y-1">
            <span class="font-bold uppercase tracking-wide text-[var(--muted-foreground)]">Commentaire DAF (inclus dans le Pack Conseil)</span>
            <textarea id="closeCommentInput" rows="3" ${isClosed || ro ? 'disabled' : ''} placeholder="Ex : Rapprochement AWB/BCP validé, SIMPL-TVA et CNSS Damancom déposés…" class="w-full rounded-xl border border-[var(--border)] bg-[var(--background)] px-3 py-2 text-xs focus:outline-none focus:border-[var(--primary)]">${selClose.comment || ''}</textarea>
          </label>

          <div class="flex flex-wrap items-center justify-between gap-2 pt-1">
            ${isClosed
              ? (isDaf
                  ? `<button onclick="appActions.unlockSelectedMonth()" class="px-3.5 py-2 rounded-lg border border-[var(--warning)] text-[var(--warning)] font-semibold hover:bg-[var(--background)]">🔓 Rouvrir ${MONTHS_FR[selIdx]} 2026 (DAF)</button>`
                  : `<span class="text-[var(--muted-foreground)]">Seul le rôle <strong>DAF</strong> peut rouvrir un mois clôturé.</span>`)
              : `<button ${ro ? 'disabled' : ''} onclick="appActions.lockSelectedMonth()" class="px-4 py-2 rounded-lg bg-[var(--primary)] text-[var(--primary-foreground)] font-semibold hover:opacity-95 disabled:opacity-50">🔒 Clôturer &amp; geler ${MONTHS_FR[selIdx]} 2026</button>`}
          </div>
        </div>
      </div>
    </div>`;
}

// -------------------- PILIER 3 : TRÉSORERIE 13S --------------------
function renderTreso() {
  const ref13 = ui.ws.plan13_ref, p13 = ui.ws.plan13, rs = p13.rows;
  const h = ui.ws.active_scenario.h13s, d = ui.ws.daily, ro = isReadOnly() ? 'disabled' : '';
  const isStress = ui.stressId !== 'ref';

  const kpis = `
    <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">
      ${[
        ['Ouverture S1 (AWB+BCP)', fmtMoney(p13.openInit, true), `AWB ${fmtMoney(d.awb_matin)} · BCP ${fmtMoney(d.bcp_matin)}`, 'tint-primary'],
        [`Point Bas (${p13.lowWeek})`, fmtMoney(p13.lowCash, true), p13.lowCash < h.plancher ? `Sous plancher (−${fmtMoney(h.plancher - p13.lowCash, true)})` : 'Au-dessus plancher', p13.lowCash < h.plancher ? 'tint-error' : 'tint-success'],
        ['Clôture S13', fmtMoney(p13.closeEnd, true), `Var. 13S : ${fmtMoney(p13.closeEnd - p13.openInit, true)}`, p13.closeEnd >= h.plancher ? 'tint-success' : 'tint-warning'],
        ['Liquidité + Lignes', fmtMoney(Math.min(...rs.map(x => x.liqDisp)), true), `Lignes ${fmtMoney(h.ligneBancaire, true)}`, 'tint-primary'],
      ].map(([l, v, s, cls]) => `<div class="surface-elevated rounded-2xl p-4"><div class="text-xs font-semibold text-[var(--muted-foreground)]">${l}</div><div class="text-2xl font-bold font-mono tabular mt-1">${v}</div><div class="inline-block mt-1.5 px-2 py-0.5 rounded-full border text-xs font-semibold ${cls}">${s}</div></div>`).join('')}
    </div>`;

  const tabs = subPillBar([{ items: [['plan13s', 'Plan Direct 13S'], ['banques', 'Banques (AWB & BCP)'], ['arap', 'Balance Âgée AR/AP']] }], ui.tresoTab, 'tresoTab');
  const tLine = (lbl, key, cls = '') => {
    const tot = key === 'open' ? rs[0].open : key === 'close' ? rs[12].close : (key === 'liqDisp' || key === 'margePlancher') ? Math.min(...rs.map(x => x[key])) : rs.reduce((a, x) => a + x[key], 0);
    return `<tr class="${cls || 'border-b border-[var(--card-border)] hover:bg-[var(--background)]'}"><td class="sticky-col ${cls || 'bg-[var(--card)]'} py-1.5 px-3 whitespace-nowrap">${lbl}</td>${rs.map(w => `<td class="py-1.5 px-2 text-right font-mono tabular whitespace-nowrap ${w[key] < 0 ? 'text-[var(--error)]' : ''}">${fmtMoney(w[key])}</td>`).join('')}<td class="py-1.5 px-2.5 text-right font-mono tabular font-semibold bg-[var(--background)] whitespace-nowrap">${fmtMoney(tot)}</td></tr>`;
  };
  const editLine = (lbl, field, sign) => {
    const arr = h[field];
    const tot = arr.reduce((a, b) => a + b, 0) * sign;
    return `<tr class="border-b border-[var(--card-border)]"><td class="sticky-col cell-input-bg py-1 px-3 font-semibold whitespace-nowrap">${lbl}</td>${arr.map((v, i) => `<td class="cell-input-bg p-0.5"><input ${ro} class="fin-num-input" style="min-width:74px;" type="number" step="100000" value="${v}" onchange="appActions.updateH13('${field}',${i},this.value)" /></td>`).join('')}<td class="py-1.5 px-2.5 text-right font-mono tabular font-semibold bg-[var(--background)] whitespace-nowrap">${fmtMoney(tot)}</td></tr>`;
  };

  let content = '';
  if (ui.tresoTab === 'plan13s') {
    content = `
      <div class="flex flex-wrap items-center gap-2 text-xs">
        <span class="font-bold text-[var(--muted-foreground)] uppercase tracking-wide">Stress Tests :</span>
        <div class="flex flex-wrap gap-1.5">${STRESS_LIST.map(c => `<button onclick="appActions.setStress('${c.id}')" class="px-3 py-1.5 rounded-full border font-semibold transition-colors whitespace-nowrap ${ui.stressId === c.id ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'bg-[var(--card)] border-[var(--border)] text-[var(--muted-foreground)] hover:text-[var(--foreground)] hover:border-[var(--primary)]'}">${c.nom}</button>`).join('')}</div>
      </div>
      <div class="surface-elevated rounded-2xl p-4 overflow-hidden space-y-2">
        <div class="flex flex-wrap justify-between items-center gap-2 text-xs">
          <span class="font-bold uppercase tracking-wide">Courbe de Trésorerie &amp; Flux Nets (S1 → S13) ${isStress ? `· Choc : ${p13.stressName}` : ''}</span>
          ${p13.maxBesoin > 0 ? `<span class="px-2.5 py-0.5 rounded-full border tint-error font-semibold">Action : mobiliser +${fmtMoney(p13.maxBesoin, true)} d'escompte LCN</span>` : `<button onclick="appActions.openPilotesTab('h13s')" class="font-semibold text-[var(--primary)] hover:underline">⚙ Paramètres 13S →</button>`}
        </div>
        <div class="overflow-x-auto">${render13SChartSVG(rs, h.plancher, fmtMoney, isStress ? ref13.rows : null)}</div>
      </div>
      <div class="surface-elevated rounded-2xl overflow-hidden">
        <div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] flex flex-wrap justify-between items-center gap-2 text-xs">
          <span class="font-bold uppercase">Plan Direct 13 Semaines — ${p13.stressName} (${ui.unit})</span>
          <span class="font-mono text-[var(--muted-foreground)]">Roll-forward : <strong class="text-[var(--success)]">${p13.rfMaxErr.toFixed(2)} DH</strong> · Lignes bleues persistées (MAD)</span>
        </div>
        <div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse">
          <thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="sticky-col bg-[var(--background)] py-2 px-3 text-left min-w-[190px] sm:min-w-[235px]">Flux Directs</th>${rs.map(w => `<th class="py-1.5 px-2 text-right font-mono whitespace-nowrap">${w.id}<div class="font-normal opacity-75">${w.d.slice(0, 5)}</div></th>`).join('')}<th class="py-2 px-2.5 text-right bg-[var(--card)] whitespace-nowrap">13S / Min</th></tr></thead>
          <tbody>
            ${tLine('SOLDE D\'OUVERTURE', 'open', 'row-subtotal')}
            <tr class="row-section"><td colspan="15" class="py-1 px-3">ENCAISSEMENTS</td></tr>
            ${tLine('Clients — encours ERP', 'encERP')}${tLine('Clients — ventes futures (AR)', 'encFut')}${editLine('Ajust. manuels (+) MAD', 'adjEnc', 1)}${tLine('TOTAL ENCAISSEMENTS', 'totEnc', 'row-subtotal')}
            <tr class="row-section"><td colspan="15" class="py-1 px-3">DÉCAISSEMENTS</td></tr>
            ${tLine('Fournisseurs — AP / LCN', 'decAP')}${tLine('Paie — salaires nets', 'paieNet')}${tLine('CNSS & IR (le 20)', 'cnssIr')}${tLine('TVA SIMPL (le 20)', 'tvaDec')}${tLine('CapEx industriel', 'capex')}${tLine('Service dette (P+I)', 'dette')}${tLine('Acompte IS (31/03)', 'isDec')}${editLine('Ajust. manuels (−) MAD', 'adjDec', -1)}${tLine('TOTAL DÉCAISSEMENTS', 'totDec', 'row-subtotal')}
            ${tLine('VARIATION NETTE', 'varNet')}${tLine('TRÉSORERIE DE CLÔTURE', 'close', 'row-total')}${tLine('Marge vs plancher', 'margePlancher')}${tLine('Liquidité incl. lignes', 'liqDisp')}
          </tbody>
        </table></div>
      </div>`;
  } else if (ui.tresoTab === 'banques') {
    const banks = [
      { nom: 'Attijariwafa Bank (AWB)', code: '514110', solde: d.awb_matin, facUsed: 12e6, facCap: 25e6, lcnUsed: 8.4e6, lcnCap: 18e6, caut: 14.2e6, taux: '5,6%' },
      { nom: 'Banque Populaire (BCP)', code: '514120', solde: d.bcp_matin, facUsed: 6.5e6, facCap: 20e6, lcnUsed: 5.1e6, lcnCap: 14e6, caut: 9.8e6, taux: '5,8%' },
    ];
    content = `<div class="grid grid-cols-1 lg:grid-cols-2 gap-4">${banks.map(b => `<div class="surface-elevated rounded-2xl p-5 space-y-4 text-xs"><div class="flex items-start justify-between gap-2"><div><div class="font-mono text-[var(--muted-foreground)]">${b.code}</div><h2 class="text-base font-bold">${b.nom}</h2></div><div class="text-right"><div class="text-[var(--muted-foreground)]">Solde courant</div><div class="text-xl font-mono font-bold tabular text-[var(--primary)]">${fmtMoney(b.solde, true)}</div></div></div>${[['Facilité de caisse', b.facUsed, b.facCap, 'var(--chart-1)'], ['Plafond Escompte LCN', b.lcnUsed, b.lcnCap, 'var(--chart-2)']].map(([l, u, cap, c]) => `<div class="space-y-1"><div class="flex justify-between"><span>${l}</span><span class="font-mono">${fmtMoney(u)} / ${fmtMoney(cap, true)} (${Math.round(u / cap * 100)}%)</span></div><div class="h-2.5 rounded-full bg-[var(--background)] overflow-hidden border border-[var(--card-border)]"><div class="h-full rounded-full" style="width:${(u / cap) * 100}%;background:${c};"></div></div></div>`).join('')}<div class="pt-3 border-t border-[var(--card-border)] flex justify-between"><span>Cautions BTP (ETIC B9) : <strong class="font-mono">${fmtMoney(b.caut, true)}</strong></span><span>Taux : <strong class="font-mono">${b.taux}</strong></span></div></div>`).join('')}</div>`;
  } else {
    const ar = ui.ws.active_scenario.ar_profile, ap = ui.ws.active_scenario.ap_profile;
    const arSum = ar.m0 + ar.m1 + ar.m2 + ar.m3 + ar.loss, apSum = ap.m0 + ap.m1 + ap.m2 + ap.m3 + ap.loss;
    const aging = [['3421 · Clients BTP', 62.4e6, 28.1e6, 14.2e6, 4.8e6, 2.1e6], ['3425 · Clients douteux', 0, 0, 1.8e6, 2.4e6, 3.6e6], ['3427 · Retenues garantie BTP', 18.5e6, 4.2e6, 2.1e6, 1.6e6, 3.4e6], ['4411 · Fournisseurs', 48.2e6, 19.4e6, 8.6e6, 1.2e6, 0]];
    content = `
      <div class="surface-elevated rounded-2xl overflow-hidden"><div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] text-xs font-bold uppercase">Balance Âgée Multi-Comptes (Illimité ERP · ${ui.unit})</div><div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse min-w-[700px]"><thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="py-2 px-3 text-left">Compte CGNC</th><th class="py-2 px-2.5 text-right">Non échu</th><th class="py-2 px-2.5 text-right">1–30 j</th><th class="py-2 px-2.5 text-right">31–60 j</th><th class="py-2 px-2.5 text-right">61–90 j</th><th class="py-2 px-2.5 text-right">&gt; 90 j</th><th class="py-2 px-3 text-right">Total</th></tr></thead><tbody>${aging.map(r => { const vals = r.slice(1); const tot = vals.reduce((a, b) => a + b, 0); return `<tr class="border-b border-[var(--card-border)] last:border-0"><td class="py-2 px-3 font-semibold">${r[0]}</td>${vals.map(v => `<td class="py-2 px-2.5 text-right font-mono tabular">${fmtMoney(v)}</td>`).join('')}<td class="py-2 px-3 text-right font-mono tabular font-bold bg-[var(--background)]">${fmtMoney(tot)}</td></tr>`; }).join('')}</tbody></table></div></div>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">${[['ar_profile', 'Profil Encaissement AR (%)', ar, arSum], ['ap_profile', 'Profil Décaissement AP (%)', ap, apSum]].map(([who, title, obj, sum]) => `<div class="surface-elevated rounded-xl overflow-hidden"><div class="px-3.5 py-2 border-b border-[var(--card-border)] bg-[var(--background)] flex justify-between text-xs"><span class="font-bold">${title}</span><span class="font-mono font-bold ${Math.abs(sum - 100) < 0.01 ? 'text-[var(--success)]' : 'text-[var(--error)]'}">Total = ${sum}%</span></div><table class="w-full text-xs fin-table border-collapse"><tbody>${[['m0', 'M (échéance)'], ['m1', 'M+1 (+30j)'], ['m2', 'M+2 (+60j)'], ['m3', 'M+3 (+90j)'], ['loss', 'Perte / écart']].map(([k, l]) => `<tr class="border-b border-[var(--card-border)]"><td class="py-1.5 px-3">${l}</td><td class="cell-input-bg px-2 py-1 text-right w-28"><input ${ro} class="fin-num-input" type="number" value="${obj[k]}" onchange="appActions.updateProfile('${who}','${k}',this.value)" /></td></tr>`).join('')}</tbody></table></div>`).join('')}</div>`;
  }
  return `<div><h1 class="text-xl sm:text-2xl font-bold tracking-tight">Gestion de Trésorerie 13 Semaines</h1><p class="text-xs text-[var(--muted-foreground)] mt-0.5">Méthode directe S1→S13, 5 Stress Tests, lignes AWB/BCP et balance âgée AR/AP</p></div>${kpis}${tabs}${content}`;
}

// -------------------- PILIER 4 : POSTES À SUIVRE --------------------
function renderPostes() {
  const m26 = ui.ws.model['2026'].months, t26 = ui.ws.model['2026'].totals, p = ui.ws.active_scenario.pilotes;
  const ro = isReadOnly() ? 'disabled' : '';
  const n69 = openLoi69Count();
  const exp69 = ui.ws.week_schedule.filter(w => w.is_loi69 && !w.is_paid).reduce((a, w) => a + w.montant, 0);
  const rTva = ui.ws.recu.tva.filter(x => x !== null).length;
  const rPaie = ui.ws.recu.paie.filter(x => x !== null).length;
  const seuilPct = Math.min(100, (t26.rnf / 150e6) * 100);

  const selectorCards = `
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
      ${[
        ['tva', 'TVA (SIMPL)', 'Échéance 20 du mois', fmtMoney(t26.tvaNette, true), `${p.tvaRegime} · ${rTva}/12 reçus`, 'tint-primary'],
        ['is', 'IS & CSS (LF 50-25)', 'Seuil 100 MDH', `${Math.round(t26.tauxIS * 100)}% · ${fmtMoney(t26.is, true)}`, `RNF ${fmtMoney(t26.rnf, true)}`, t26.rnf >= 100e6 ? 'tint-warning' : 'tint-success'],
        ['cnss', 'Paie, CNSS & IR', 'Échéance 10 Damancom', fmtMoney(t26.brut, true), `${Math.round(p.fteProd + p.fteAdmin)} sal. · ${rPaie}/12 reçus`, 'tint-success'],
        ['loi69', 'Loi 69-21 (Délais)', '60j / 120j dérog.', `${n69} alerte${n69 > 1 ? 's' : ''}`, n69 > 0 ? `Exposition ${fmtMoney(exp69, true)}` : 'Tout réglé S1', n69 > 0 ? 'tint-error' : 'tint-success'],
      ].map(([k, title, sub, val, meta, bcls]) => {
        const isAct = ui.posteActive === k;
        const pillTxt = k === 'is' ? (t26.rnf >= 100e6 ? '≥100M' : '<100M') : k === 'loi69' ? `${n69}!` : k === 'tva' ? `${rTva}/12` : `${rPaie}/12`;
        return `<button onclick="appActions.setSubTab('posteActive','${k}')" class="text-left surface-elevated rounded-2xl p-4 transition-all ${isAct ? 'surface-active-ring' : ''}">
          <div class="flex items-start justify-between gap-2"><div class="font-bold text-sm">${title}</div><span class="px-2 py-0.5 rounded-full border text-xs font-mono font-semibold whitespace-nowrap ${isAct && k !== 'loi69' ? 'tint-primary' : bcls}">${isAct ? '● Active' : pillTxt}</span></div>
          <div class="text-xs text-[var(--muted-foreground)] mt-0.5">${sub}</div>
          <div class="text-lg font-mono font-bold tabular mt-2.5">${val}</div>
          <div class="text-xs text-[var(--muted-foreground)] mt-0.5">${meta}</div>
          ${k === 'is' ? `<div class="mt-2 h-2 rounded-full bg-[var(--background)] border border-[var(--card-border)] overflow-hidden relative"><div class="h-full" style="width:${seuilPct}%;background:${t26.rnf >= 100e6 ? 'var(--warning)' : 'var(--success)'};"></div><div class="absolute top-0 bottom-0 w-0.5 bg-[var(--foreground)]" style="left:66.6%;"></div></div><div class="text-xs font-mono text-[var(--muted-foreground)] mt-1">Seuil 100 MDH (35 %)</div>` : ''}
        </button>`;
      }).join('')}
    </div>`;

  let detail = '';
  if (ui.posteActive === 'tva') {
    detail = `
      <div class="surface-elevated rounded-2xl p-4 space-y-3">
        <div class="flex flex-wrap items-center justify-between gap-3 text-xs">
          <div class="flex flex-wrap items-center gap-2">
            <span class="font-bold">Régime :</span>
            <button onclick="appActions.updatePilot('tvaRegime','Encaissement')" class="px-2.5 py-1 rounded-md border font-semibold ${p.tvaRegime === 'Encaissement' ? 'tint-primary' : 'bg-[var(--background)] border-[var(--border)]'}">Encaissement</button>
            <button onclick="appActions.updatePilot('tvaRegime','Débit')" class="px-2.5 py-1 rounded-md border font-semibold ${p.tvaRegime === 'Débit' ? 'tint-primary' : 'bg-[var(--background)] border-[var(--border)]'}">Débit (option)</button>
          </div>
          <a href="/api/export/simpl-tva.csv" class="font-semibold text-[var(--primary)] hover:underline">↓ Export SIMPL-TVA CSV</a>
        </div>
        <div class="overflow-x-auto">${renderTVAChartSVG(m26, fmtMoney)}</div>
      </div>
      <div class="surface-elevated rounded-2xl overflow-hidden">
        <div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] text-xs font-bold uppercase">Grille Mensuelle TVA 2026 + Zone Reçu SIMPL-TVA (Persisté SQLite · MAD)</div>
        <div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse">
          <thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="sticky-col bg-[var(--background)] py-2 px-3 text-left min-w-[180px] sm:min-w-[225px]">Ligne TVA (${ui.unit})</th>${MONTHS_FR.map((m, i) => `<th class="py-2 px-2 text-right font-mono whitespace-nowrap">${m}${isMonthClosed(i) ? ' <span title="Mois clôturé">🔒</span>' : ''}</th>`).join('')}<th class="py-2 px-2.5 text-right bg-[var(--card)]">Total</th></tr></thead>
          <tbody>
            <tr class="border-b border-[var(--card-border)]"><td class="sticky-col bg-[var(--card)] py-1.5 px-3">TVA Collectée</td>${m26.map(x => `<td class="py-1.5 px-2 text-right font-mono tabular">${fmtMoney(x.tvaColl)}</td>`).join('')}<td class="py-1.5 px-2.5 text-right font-mono tabular font-semibold bg-[var(--background)]">${fmtMoney(t26.tvaColl)}</td></tr>
            <tr class="border-b border-[var(--card-border)]"><td class="sticky-col bg-[var(--card)] py-1.5 px-3">TVA Déductible charges</td>${m26.map(x => `<td class="py-1.5 px-2 text-right font-mono tabular">${fmtMoney(x.tvaDedCh)}</td>`).join('')}<td class="py-1.5 px-2.5 text-right font-mono tabular font-semibold bg-[var(--background)]">${fmtMoney(t26.tvaDedCh)}</td></tr>
            <tr class="border-b border-[var(--card-border)]"><td class="sticky-col bg-[var(--card)] py-1.5 px-3">TVA Déductible immos</td>${m26.map(x => `<td class="py-1.5 px-2 text-right font-mono tabular">${fmtMoney(x.tvaDedIm)}</td>`).join('')}<td class="py-1.5 px-2.5 text-right font-mono tabular font-semibold bg-[var(--background)]">${fmtMoney(t26.tvaDedIm)}</td></tr>
            <tr class="row-subtotal"><td class="sticky-col row-subtotal py-1.5 px-3">TVA À DÉCAISSER (PROJ.)</td>${m26.map(x => `<td class="py-1.5 px-2 text-right font-mono tabular">${fmtMoney(x.tvaNette)}</td>`).join('')}<td class="py-1.5 px-2.5 text-right font-mono tabular">${fmtMoney(t26.tvaNette)}</td></tr>
            <tr class="border-b border-[var(--card-border)]"><td class="sticky-col cell-recu-bg py-1.5 px-3 font-semibold">SIMPL-TVA REÇU (MAD)</td>${ui.ws.recu.tva.map((v, i) => { const locked = isMonthClosed(i); return `<td class="cell-recu-bg p-1"><input ${ro || (locked ? 'disabled' : '')} title="${locked ? 'Mois clôturé — rouvrir dans États & Ratios > Clôture Mensuelle' : ''}" class="fin-num-input fin-num-input-recu ${locked ? 'opacity-65 cursor-not-allowed' : ''}" style="min-width:96px;" type="number" step="50000" value="${v !== null ? v : ''}" placeholder="—" onchange="appActions.updateRecu('tva',${i},this.value)" /></td>`; }).join('')}<td class="py-1.5 px-2.5 text-right font-mono tabular font-semibold bg-[var(--background)]">${fmtMoney(ui.ws.recu.tva.reduce((a, b) => a + (b || 0), 0))}</td></tr>
            <tr class="row-total"><td class="sticky-col row-total py-1.5 px-3">ÉCART REÇU − PROJETÉ</td>${ui.ws.recu.tva.map((v, i) => `<td class="py-1.5 px-2 text-right font-mono tabular ${v !== null && Math.abs(v - m26[i].tvaNette) > 2e5 ? 'text-[var(--warning)]' : ''}">${v !== null ? fmtMoney(v - m26[i].tvaNette) : '—'}</td>`).join('')}<td class="py-1.5 px-2.5 text-right font-mono tabular">${fmtMoney(ui.ws.recu.tva.reduce((a, v, i) => a + (v !== null ? v - m26[i].tvaNette : 0), 0))}</td></tr>
          </tbody>
        </table></div>
      </div>`;
  } else if (ui.posteActive === 'is') {
    const iRow = (l, k, cls = '', pct = false) => `<tr class="${cls || 'border-b border-[var(--card-border)]'}"><td class="sticky-col ${cls || 'bg-[var(--card)]'} py-2 px-3 whitespace-nowrap">${l}</td>${YEARS.map(yr => { const v = ui.ws.model[String(yr)].totals[k]; return `<td class="py-2 px-3 text-right font-mono tabular whitespace-nowrap">${pct ? Math.round(v * 100) + '%' : fmtMoney(v)}</td>`; }).join('')}</tr>`;
    const acVal = ui.ws.model['2025'].totals.isDu * 0.25;
    detail = `
      <div class="surface-elevated rounded-2xl p-4 space-y-3 text-xs">
        <div class="flex flex-wrap justify-between items-center gap-2"><span class="font-bold uppercase">Jauge Seuil IS 100 MDH (LF 50-25 · 2026)</span><span class="font-mono font-bold ${t26.rnf >= 100e6 ? 'text-[var(--warning)]' : 'text-[var(--success)]'}">RNF 2026P : ${fmtMoney(t26.rnf, true)} → ${Math.round(t26.tauxIS * 100)}%</span></div>
        <div class="relative h-4 rounded-full bg-[var(--background)] border border-[var(--card-border)] overflow-hidden"><div class="h-full" style="width:${seuilPct}%;background:${t26.rnf >= 100e6 ? 'var(--warning)' : 'var(--success)'};"></div><div class="absolute top-0 bottom-0 w-0.5 bg-[var(--foreground)]" style="left:66.6%;"></div></div>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
          <label class="p-2.5 rounded-lg border border-[var(--card-border)] cell-input-bg flex items-center justify-between gap-2"><span>Réintégrations / an (MAD)</span><input ${ro} type="number" step="200000" value="${p.reintAnnuel}" onchange="appActions.updatePilot('reintAnnuel',this.value)" class="fin-num-input" style="width:128px;" /></label>
          <label class="p-2.5 rounded-lg border border-[var(--card-border)] cell-input-bg flex items-center justify-between gap-2"><span>Déductions / an (MAD)</span><input ${ro} type="number" step="200000" value="${p.deducAnnuel}" onchange="appActions.updatePilot('deducAnnuel',this.value)" class="fin-num-input" style="width:128px;" /></label>
        </div>
      </div>
      <div class="surface-elevated rounded-2xl overflow-hidden"><div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] text-xs font-bold uppercase">Passage Fiscal IS &amp; CSS (2024R–2028P · ${ui.unit})</div><div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse min-w-[660px]"><thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="sticky-col bg-[var(--background)] py-2 px-3 text-left min-w-[235px]">Rubrique Fiscale</th>${YEARS.map(yr => `<th class="py-2 px-3 text-right font-mono">${yr}${yr <= 2025 ? 'R' : 'P'}</th>`).join('')}</tr></thead><tbody>${iRow('Résultat comptable avant impôt', 'rcai')}${iRow('(+) Réintégrations', 'reint')}${iRow('(−) Déductions', 'ded')}${iRow('BASE IMPOSABLE (RNF)', 'rnf', 'row-subtotal')}${iRow('Taux d\'IS (seuil 100 MDH)', 'tauxIS', '', true)}${iRow('IS calculé', 'isCalc')}${iRow('Cotisation Minimale (0,25%)', 'cm')}${iRow('IS DÛ = MAX(IS ; CM)', 'isDu', 'row-subtotal')}${iRow('CSS (1,5 % → 5 %)', 'css')}${iRow('CHARGE TOTALE → 670000', 'is', 'row-total')}</tbody></table></div></div>
      <div class="surface-elevated rounded-2xl overflow-hidden"><div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] text-xs font-bold uppercase">4 Acomptes Provisionnels 2026 (25% IS 2025 = ${fmtMoney(acVal, true)})</div><div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse min-w-[520px]"><thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="py-2 px-3 text-left">Acompte</th><th class="py-2 px-3 text-center">Échéance</th><th class="py-2 px-3 text-right">Calculé</th><th class="py-2 px-3 text-right cell-recu-bg">Reçu SIMPL-IS (MAD)</th><th class="py-2 px-3 text-right">Écart</th></tr></thead><tbody>${[['Acompte 1', '31/03/2026'], ['Acompte 2', '30/06/2026'], ['Acompte 3', '30/09/2026'], ['Acompte 4', '31/12/2026']].map(([lbl, dt], i) => { const rv = ui.ws.recu.is[i]; return `<tr class="border-b border-[var(--card-border)]"><td class="py-2 px-3 font-semibold">${lbl}</td><td class="py-2 px-3 text-center font-mono">${dt}</td><td class="py-2 px-3 text-right font-mono tabular">${fmtMoney(acVal)}</td><td class="cell-recu-bg p-1 text-right"><input ${ro} class="fin-num-input fin-num-input-recu" style="max-width:130px;" type="number" step="50000" value="${rv !== null ? rv : ''}" placeholder="—" onchange="appActions.updateRecu('is',${i},this.value)" /></td><td class="py-2 px-3 text-right font-mono tabular">${rv !== null ? fmtMoney(rv - acVal) : '—'}</td></tr>`; }).join('')}</tbody></table></div></div>`;
  } else if (ui.posteActive === 'cnss') {
    detail = `
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div class="lg:col-span-7 grid grid-cols-2 gap-3 text-xs">${[['Effectif Production', 'fteProd', 5, 'FTE'], ['Brut Moyen Prod.', 'salProd', 100, 'DH'], ['Effectif Admin.', 'fteAdmin', 2, 'FTE'], ['Brut Moyen Admin.', 'salAdmin', 200, 'DH']].map(([l, k, st, u]) => `<label class="surface-elevated rounded-xl p-3 flex items-center justify-between gap-2"><span class="font-medium">${l}</span><div class="flex items-center gap-1 cell-input-bg rounded px-1"><input ${ro} type="number" step="${st}" value="${p[k]}" onchange="appActions.updatePilot('${k}',this.value)" class="fin-num-input" style="width:86px;" /><span class="font-mono text-[var(--muted-foreground)]">${u}</span></div></label>`).join('')}</div>
        <div class="lg:col-span-5 surface-elevated rounded-xl p-3.5 text-xs space-y-1.5"><div class="font-bold uppercase text-[var(--muted-foreground)]">Barème IR 2026 Maroc</div><div class="grid grid-cols-3 gap-x-3 gap-y-1 font-mono"><span>0–40k:<strong>0%</strong></span><span>40–60k:<strong>10%</strong></span><span>60–80k:<strong>20%</strong></span><span>80–100k:<strong>30%</strong></span><span>100–180k:<strong>34%</strong></span><span>&gt;180k:<strong>37%</strong></span></div><div class="text-[var(--muted-foreground)] pt-1">Patronal <strong>21,09%</strong> · Salarial <strong>6,74%</strong></div></div>
      </div>
      <div class="surface-elevated rounded-2xl overflow-hidden"><div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] text-xs font-bold uppercase">Grille Mensuelle Paie, CNSS &amp; IR 2026 + Zone Reçu Damancom</div><div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse"><thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="sticky-col bg-[var(--background)] py-2 px-3 text-left min-w-[180px] sm:min-w-[225px]">Ligne Paie (${ui.unit})</th>${MONTHS_FR.map((m, i) => `<th class="py-2 px-2 text-right font-mono whitespace-nowrap">${m}${isMonthClosed(i) ? ' <span title="Mois clôturé">🔒</span>' : ''}</th>`).join('')}<th class="py-2 px-2.5 text-right bg-[var(--card)]">Total</th></tr></thead><tbody>
        <tr class="border-b border-[var(--card-border)]"><td class="sticky-col bg-[var(--card)] py-1.5 px-3 font-medium">Masse salariale brute</td>${m26.map(x => `<td class="py-1.5 px-2 text-right font-mono tabular">${fmtMoney(x.brut)}</td>`).join('')}<td class="py-1.5 px-2.5 text-right font-mono tabular font-semibold bg-[var(--background)]">${fmtMoney(t26.brut)}</td></tr>
        <tr class="border-b border-[var(--card-border)]"><td class="sticky-col bg-[var(--card)] py-1.5 px-3">Charges patronales (21,09%)</td>${m26.map(x => `<td class="py-1.5 px-2 text-right font-mono tabular">${fmtMoney(x.s6174 + x.tfp)}</td>`).join('')}<td class="py-1.5 px-2.5 text-right font-mono tabular font-semibold bg-[var(--background)]">${fmtMoney(t26.s6174 + t26.tfp)}</td></tr>
        <tr class="border-b border-[var(--card-border)]"><td class="sticky-col bg-[var(--card)] py-1.5 px-3">Cotisations salariales (6,74%)</td>${m26.map(x => `<td class="py-1.5 px-2 text-right font-mono tabular">${fmtMoney(x.cotSal)}</td>`).join('')}<td class="py-1.5 px-2.5 text-right font-mono tabular font-semibold bg-[var(--background)]">${fmtMoney(t26.cotSal)}</td></tr>
        <tr class="border-b border-[var(--card-border)]"><td class="sticky-col bg-[var(--card)] py-1.5 px-3">IR retenu à la source</td>${m26.map(x => `<td class="py-1.5 px-2 text-right font-mono tabular">${fmtMoney(x.irSal)}</td>`).join('')}<td class="py-1.5 px-2.5 text-right font-mono tabular font-semibold bg-[var(--background)]">${fmtMoney(t26.irSal)}</td></tr>
        <tr class="row-total"><td class="sticky-col row-total py-1.5 px-3">NET À PAYER SALARIÉS</td>${m26.map(x => `<td class="py-1.5 px-2 text-right font-mono tabular">${fmtMoney(x.netPaie)}</td>`).join('')}<td class="py-1.5 px-2.5 text-right font-mono tabular">${fmtMoney(t26.netPaie)}</td></tr>
        <tr class="border-b border-[var(--card-border)]"><td class="sticky-col cell-recu-bg py-1.5 px-3 font-semibold">Reçu RH / Damancom (MAD)</td>${ui.ws.recu.paie.map((v, i) => { const locked = isMonthClosed(i); return `<td class="cell-recu-bg p-1"><input ${ro || (locked ? 'disabled' : '')} title="${locked ? 'Mois clôturé — rouvrir dans États & Ratios > Clôture Mensuelle' : ''}" class="fin-num-input fin-num-input-recu ${locked ? 'opacity-65 cursor-not-allowed' : ''}" style="min-width:96px;" type="number" step="50000" value="${v !== null ? v : ''}" placeholder="—" onchange="appActions.updateRecu('paie',${i},this.value)" /></td>`; }).join('')}<td class="py-1.5 px-2.5 text-right font-mono tabular font-semibold bg-[var(--background)]">${fmtMoney(ui.ws.recu.paie.reduce((a, b) => a + (b || 0), 0))}</td></tr>
      </tbody></table></div></div>`;
  } else {
    const regRows = ui.ws.week_schedule.filter(w => w.is_loi69);
    detail = `
      <div class="surface-elevated rounded-2xl overflow-hidden">
        <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--background)] flex flex-wrap justify-between items-center gap-2 text-xs">
          <span class="font-bold uppercase">Registre Loi 69-21 (${n69} alerte${n69 > 1 ? 's' : ''} ouverte${n69 > 1 ? 's' : ''})</span>
          <a href="/api/export/loi6921.csv" class="font-semibold text-[var(--primary)] hover:underline">↓ Export DGI CSV</a>
        </div>
        <div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse min-w-[620px]">
          <thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="py-2 px-3 text-left">Fournisseur</th><th class="py-2 px-2 text-left">ICE</th><th class="py-2 px-2 text-center">Ancienneté</th><th class="py-2 px-2 text-center">Banque</th><th class="py-2 px-3 text-right">TTC (${ui.unit})</th><th class="py-2 px-3 text-center">Action</th></tr></thead>
          <tbody>${regRows.map(w => `<tr class="border-b border-[var(--card-border)] ${w.is_paid ? 'opacity-65' : ''}"><td class="py-2 px-3 font-semibold">${w.tiers}</td><td class="py-2 px-2 font-mono text-[var(--muted-foreground)]">${w.ice}</td><td class="py-2 px-2 text-center font-mono font-semibold">${w.anciennete}</td><td class="py-2 px-2 text-center font-mono">${w.banque}</td><td class="py-2 px-3 text-right font-mono tabular">${fmtMoney(w.montant)}</td><td class="py-1.5 px-3 text-center"><button onclick="appActions.toggleSchedule(${w.id})" class="px-2.5 py-1 rounded-md border font-semibold whitespace-nowrap ${w.is_paid ? 'tint-success' : 'tint-error'}">${w.is_paid ? '✓ Réglée' : 'Marquer réglée'}</button></td></tr>`).join('')}</tbody>
        </table></div>
      </div>`;
  }

  const timeline = `
    <div class="surface-elevated rounded-2xl p-4 space-y-3">
      <div class="text-xs font-bold uppercase tracking-wide text-[var(--muted-foreground)]">Frise des Échéances T1</div>
      <div class="relative pl-5 space-y-3.5 before:content-[''] before:absolute before:left-[6px] before:top-2 before:bottom-2 before:w-px before:bg-[var(--border)]">
        ${[['10 Janv — CNSS Damancom', 'Déclaration mensuelle salaires & AMO', 'cnss', 'var(--chart-2)'], ['20 Janv — SIMPL-TVA', 'Télépaiement net (Encaissement)', 'tva', 'var(--primary)'], ['31 Janv — Loi 69-21', 'Déclaration trimestrielle délais', 'loi69', 'var(--error)'], ['31 Mars — Acompte IS', '1er acompte provisionnel (25%)', 'is', 'var(--warning)']].map(([title, sub, tab, dot]) => `
          <button onclick="appActions.setSubTab('posteActive','${tab}')" class="relative w-full text-left block group">
            <span class="w-3 h-3 rounded-full absolute -left-[19px] top-0.5 border-2 border-[var(--card)]" style="background:${dot};"></span>
            <div class="text-xs font-bold group-hover:text-[var(--primary)] transition-colors">${title}</div>
            <div class="text-xs text-[var(--muted-foreground)]">${sub}</div>
          </button>`).join('')}
      </div>
    </div>`;

  const rasCard = `
    <div class="surface-elevated rounded-2xl p-4 space-y-2.5">
      <div class="flex items-center justify-between gap-2"><div class="text-xs font-bold uppercase tracking-wide text-[var(--muted-foreground)]">Contrôle RAS TVA (75% / 100%)</div><button onclick="appActions.setSubTab('posteActive','tva')" class="text-xs font-semibold text-[var(--primary)] hover:underline">TVA</button></div>
      <div class="divide-y divide-[var(--card-border)] text-xs">
        ${ui.ws.ras_vendors.map(v => `<div class="py-2 flex items-center justify-between gap-2"><div class="min-w-0"><div class="font-semibold truncate">${v.name}</div><div class="text-[var(--muted-foreground)] truncate">${v.attestation_status}</div></div><span class="px-2 py-0.5 rounded-full border font-mono font-bold shrink-0 ${v.ras_rate === '100%' ? 'tint-error' : 'tint-success'}">${v.ras_rate}</span></div>`).join('')}
      </div>
    </div>`;

  return `
    <div><h1 class="text-xl sm:text-2xl font-bold tracking-tight">Postes à Suivre — Fiscal &amp; Social</h1><p class="text-xs text-[var(--muted-foreground)] mt-0.5">Tour de contrôle unifiée : TVA (SIMPL), IS &amp; CSS (LF 50-25), Paie/CNSS/IR et délais Loi 69-21</p></div>
    ${selectorCards}
    <div class="grid grid-cols-1 xl:grid-cols-12 gap-4 items-start">
      <div class="xl:col-span-8 space-y-4 min-w-0">${detail}</div>
      <div class="xl:col-span-4 space-y-4 min-w-0">${timeline}${rasCard}</div>
    </div>`;
}

// -------------------- PILIER 5 : DONNÉES, IMPORT RÉEL & AUDIT --------------------
function renderAudit() {
  const tabs = subPillBar([{ items: [['import', 'Import Réel & Coffre'], ['mapping', 'Mapping CGNC / PCG'], ['controles', `Contrôles (${ui.ws.controls.passed}/${ui.ws.controls.total})`], ['trail', 'Piste d\'Audit']] }], ui.auditTab, 'auditTab');
  let body = '';
  if (ui.auditTab === 'import') {
    const rep = ui.lastImportReport;
    body = `
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
        ${[['ERP Maison Menara', 'Prêt (CSV / API)', 'Import encours AR/AP & stocks', 'tint-success'], ['Comptabilité Interne', 'Adaptateur CGNC', 'Mapping auto 8 règles', 'tint-primary'], ['Banques AWB & BCP', 'Relevés PDF / CSV', 'Soldes matin & LCN', 'tint-success'], ['Modele-Marocain-CGNC-v2', 'Excel Natif', '30 onglets synchronisables', 'tint-success']].map(([n, st, d, cls]) => `<div class="surface-elevated rounded-xl p-3.5 space-y-1"><div class="font-bold">${n}</div><span class="inline-block px-2 py-0.5 rounded-full border font-semibold ${cls}">${st}</span><div class="text-[var(--muted-foreground)] pt-0.5">${d}</div></div>`).join('')}
      </div>
      <div class="surface-elevated rounded-2xl p-4 space-y-3 text-xs">
        <div class="flex flex-wrap justify-between items-center gap-3">
          <div>
            <div class="font-bold uppercase">Import Réel de Fichiers (.csv Balance, .xlsx CGNC, .pdf Liasses)</div>
            <div class="text-[var(--muted-foreground)] mt-0.5">Auto-détection 2 signaux Classes 6–7, mapping CGNC et archivage SQLite (${ui.ws.tb_count} lignes en base).</div>
          </div>
          <div class="flex flex-wrap gap-2">
            <label class="px-3 py-1.5 rounded-lg bg-[var(--primary)] text-[var(--primary-foreground)] font-semibold cursor-pointer hover:opacity-90">
              ↑ Importer CSV / XLSX / PDF
              <input type="file" accept=".csv,.xlsx,.pdf" class="hidden" onchange="appActions.handleFileUpload(this)" />
            </label>
            <button onclick="appActions.syncExcel()" class="px-3 py-1.5 rounded-lg border border-[var(--primary)] text-[var(--primary)] bg-[var(--card)] font-semibold hover:bg-[var(--background)]">⟳ Synchroniser Modele-Marocain-CGNC-v2.xlsx</button>
          </div>
        </div>
        ${rep ? `<div class="p-3 rounded-xl border tint-success space-y-1"><div class="font-bold">✓ ${rep.filename} — ${rep.status}</div><div>Convention : <strong>${rep.convention}</strong> ${rep.sheet_count ? `· ${rep.sheet_count} onglets · ${rep.formula_count} formules` : ''} ${rep.line_count ? `· ${rep.line_count} lignes importées (${rep.mapped_count} mappées)` : ''} ${rep.pages ? `· ${rep.pages} page(s)` : ''}</div></div>` : ''}
        <div class="flex flex-wrap gap-2 pt-2 border-t border-[var(--card-border)]">
          <a href="/api/export/pack-conseil.html?ratios=${encodeURIComponent(ui.ratioSelected.join(','))}&mode=${encodeURIComponent(ui.ratioCompareMode)}&year=${ui.selectedYear}" target="_blank" class="px-3 py-1.5 rounded-lg border border-[var(--border)] bg-[var(--background)] font-semibold hover:border-[var(--primary)]">↗ Pack Conseil Imprimable</a>
          <a href="/api/export/cgnc.csv" class="px-3 py-1.5 rounded-lg border border-[var(--border)] bg-[var(--background)] font-semibold hover:border-[var(--primary)]">↓ Export CGNC (.csv)</a>
          <a href="/api/export/simpl-tva.csv" class="px-3 py-1.5 rounded-lg border border-[var(--border)] bg-[var(--background)] font-semibold hover:border-[var(--primary)]">↓ Export SIMPL-TVA (.csv)</a>
          <a href="/api/export/loi6921.csv" class="px-3 py-1.5 rounded-lg border border-[var(--border)] bg-[var(--background)] font-semibold hover:border-[var(--primary)]">↓ Export Loi 69-21 (.csv)</a>
        </div>
      </div>
      <div class="surface-elevated rounded-2xl overflow-hidden">
        <div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] text-xs font-bold uppercase">Coffre Documents &amp; Liasses (${ui.ws.documents.length} fichiers)</div>
        <div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse min-w-[580px]">
          <thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="py-2 px-3 text-left">Fichier</th><th class="py-2 px-3 text-left">Type</th><th class="py-2 px-2 text-center">Ex.</th><th class="py-2 px-3 text-left">Convention / Note</th><th class="py-2 px-2 text-center">Taille</th><th class="py-2 px-3 text-right">Statut</th></tr></thead>
          <tbody>${ui.ws.documents.map(f => `<tr class="border-b border-[var(--card-border)]"><td class="py-2 px-3 font-medium">${f.filename}</td><td class="py-2 px-3 text-[var(--muted-foreground)]">${f.doc_type}</td><td class="py-2 px-2 text-center font-mono">${f.fiscal_year}</td><td class="py-2 px-3 text-[var(--muted-foreground)]">${f.detected_convention || '—'}</td><td class="py-2 px-2 text-center font-mono text-[var(--muted-foreground)]">${f.file_size}</td><td class="py-2 px-3 text-right"><span class="px-2 py-0.5 rounded-full border font-semibold ${f.status === 'Alerte' ? 'tint-error' : 'tint-success'}">${f.status}</span></td></tr>`).join('')}</tbody>
        </table></div>
      </div>`;
  } else if (ui.auditTab === 'mapping') {
    body = `
      <div class="surface-elevated rounded-2xl overflow-hidden">
        <div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] flex flex-wrap justify-between items-center gap-2 text-xs">
          <span class="font-bold uppercase">Table de Mapping CGNC / PCG (${ui.ws.mappings.length} règles persistées)</span>
          <button onclick="appActions.openAddMappingModal()" class="px-2.5 py-1 rounded-md bg-[var(--primary)] text-[var(--primary-foreground)] font-semibold">+ Ajouter règle</button>
        </div>
        <div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse min-w-[600px]">
          <thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="py-2 px-3 text-left">Compte Interne</th><th class="py-2 px-3 text-left">Libellé</th><th class="py-2 px-3 text-left">CGNC Officiel</th><th class="py-2 px-3 text-left">Note d'audit</th></tr></thead>
          <tbody>${ui.ws.mappings.map(m => `<tr class="border-b border-[var(--card-border)]"><td class="py-2 px-3 font-mono font-semibold text-[var(--warning)]">${m.internal_code}</td><td class="py-2 px-3">${m.label}</td><td class="py-2 px-3 font-mono font-semibold text-[var(--success)]">${m.official_cgnc}</td><td class="py-2 px-3 text-[var(--muted-foreground)]">${m.audit_note}</td></tr>`).join('')}</tbody>
        </table></div>
      </div>`;
  } else if (ui.auditTab === 'controles') {
    const items = ui.ws.controls.items.filter(r => ui.ctrlFilter === 'Tous' || r.criticite === ui.ctrlFilter);
    body = `
      <div class="surface-elevated rounded-2xl overflow-hidden">
        <div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] flex flex-wrap justify-between items-center gap-2 text-xs">
          <span class="font-bold uppercase">Contrôle Erreurs (${ui.ws.controls.passed}/${ui.ws.controls.total} · ${ui.ws.controls.critical_failures} échec critique)</span>
          <div class="flex gap-1">${['Tous', 'Critique', 'Majeur', 'Info'].map(f => `<button onclick="appActions.setSubTab('ctrlFilter','${f}')" class="px-2.5 py-0.5 rounded-md border font-semibold ${ui.ctrlFilter === f ? 'tint-primary' : 'border-[var(--card-border)]'}">${f}</button>`).join('')}</div>
        </div>
        <div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse min-w-[660px]">
          <thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="py-2 px-3 text-left">Module</th><th class="py-2 px-3 text-left">Contrôle</th><th class="py-2 px-2 text-right">Réel</th><th class="py-2 px-2 text-right">Attendu</th><th class="py-2 px-2 text-right">Écart</th><th class="py-2 px-2 text-center">Criticité</th><th class="py-2 px-3 text-center">Statut</th></tr></thead>
          <tbody>${items.map(r => `<tr class="border-b border-[var(--card-border)]"><td class="py-2 px-3 font-mono text-[var(--muted-foreground)]">${r.module}</td><td class="py-2 px-3 font-medium">${r.controle}</td><td class="py-2 px-2 text-right font-mono tabular">${r.reel}</td><td class="py-2 px-2 text-right font-mono tabular">${r.attendu}</td><td class="py-2 px-2 text-right font-mono tabular">${r.ecart}</td><td class="py-2 px-2 text-center">${r.criticite}</td><td class="py-2 px-3 text-center"><span class="px-2 py-0.5 rounded-full border font-semibold ${r.statut === 'OK' || r.statut === 'Prêt' ? 'tint-success' : 'tint-warning'}">${r.statut}</span></td></tr>`).join('')}</tbody>
        </table></div>
      </div>`;
  } else {
    body = `
      <div class="surface-elevated rounded-2xl overflow-hidden">
        <div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--background)] text-xs font-bold uppercase">Piste d'Audit Immuable (40 dernières actions SQLite)</div>
        <div class="overflow-x-auto"><table class="w-full text-xs fin-table border-collapse min-w-[640px]">
          <thead><tr class="bg-[var(--background)] border-b border-[var(--border)] text-[var(--muted-foreground)]"><th class="py-2 px-3 text-left">Horodatage UTC</th><th class="py-2 px-3 text-left">Utilisateur</th><th class="py-2 px-2 text-center">Rôle</th><th class="py-2 px-3 text-left">Action</th><th class="py-2 px-3 text-left">Détails</th></tr></thead>
          <tbody>${ui.ws.audit_logs.map(a => `<tr class="border-b border-[var(--card-border)]"><td class="py-2 px-3 font-mono text-[var(--muted-foreground)] whitespace-nowrap">${a.timestamp.replace('T', ' ').replace('Z', '')}</td><td class="py-2 px-3 font-semibold whitespace-nowrap">${a.user_name}</td><td class="py-2 px-2 text-center"><span class="px-2 py-0.5 rounded border tint-primary font-mono">${a.user_role}</span></td><td class="py-2 px-3 font-mono font-semibold">${a.action}</td><td class="py-2 px-3 font-mono text-[var(--muted-foreground)] truncate max-w-[340px]">${a.details_json}</td></tr>`).join('')}</tbody>
        </table></div>
      </div>`;
  }
  return `<div><h1 class="text-xl sm:text-2xl font-bold tracking-tight">Données, Import Réel &amp; Audit</h1><p class="text-xs text-[var(--muted-foreground)] mt-0.5">Import CSV/XLSX/PDF persisté en base SQLite, exports Conseil/DGI, Mapping CGNC et Piste d'Audit</p></div>${tabs}${body}`;
}

function renderMain() {
  if (!ui.ws) return;
  const html = ui.fullPilotes
    ? renderFullPilotes()
    : ({ jour: renderJour, etats: renderEtats, treso: renderTreso, postes: renderPostes, audit: renderAudit }[ui.activePillar] || renderEtats)();
  document.getElementById('mainCanvas').innerHTML = html;
  if (ui.pilotesOpen) renderPilotesImpact();
  if (ui.ratioDetailKey) renderRatioDetailDrawerContent(ui, fmtMoney, fmtPct, escAttr);
}

function renderAll() {
  if (!ui.ws) return;
  renderNav();
  updateControlsUI();
  updatePilotesPaneUI();
  renderMain();
  if (ui.pilotesOpen) renderPilotesPane();
}

async function applyWorkspace(promise, toastMsg = '') {
  try {
    ui.ws = await promise;
    renderAll();
    if (toastMsg) showToast(toastMsg);
  } catch (err) {
    showToast(err.message || 'Erreur serveur', true);
  }
}

// -------------------- ACTIONS EXPOSÉES AU DOM --------------------
window.appActions = {
  navigate(id) { ui.fullPilotes = false; ui.activePillar = id; renderAll(); window.scrollTo({ top: 0, behavior: 'smooth' }); },
  jumpControls() { ui.fullPilotes = false; ui.activePillar = 'audit'; ui.auditTab = 'controles'; renderAll(); },
  jumpPoste(tab) { ui.posteActive = tab; ui.activePillar = 'postes'; ui.fullPilotes = false; renderAll(); },
  handleAlertAction(type, target) {
    ui.fullPilotes = false;
    if (type === 'poste') {
      ui.posteActive = target;
      ui.activePillar = 'postes';
      renderAll();
    } else if (type === 'pillar') {
      ui.activePillar = target;
      if (target === 'treso') ui.tresoTab = 'stress';
      renderAll();
    } else if (type === 'ratio') {
      ui.activePillar = 'etats';
      ui.etatsTab = 'ratios';
      ui.ratioViewMode = 'categories';
      renderAll();
      this.openRatioDetail(target);
    } else if (type === 'cloture') {
      ui.activePillar = 'etats';
      ui.etatsTab = 'cloture';
      renderAll();
    }
  },
  selectCloseMonth(idx) { ui.selectedCloseMonth = Number(idx); renderMain(); },
  lockSelectedMonth() {
    const idx = ui.selectedCloseMonth;
    const comment = (document.getElementById('closeCommentInput')?.value || '').trim();
    applyWorkspace(api.lockMonth(2026, idx, comment), `${MONTHS_FR[idx]} 2026 clôturé & gelé`);
  },
  unlockSelectedMonth() {
    const idx = ui.selectedCloseMonth;
    applyWorkspace(api.unlockMonth(2026, idx), `${MONTHS_FR[idx]} 2026 rouvert`);
  },
  setSubTab(key, val) { ui[key] = val; renderMain(); },
  setRatioCatFilter(cat) { ui.ratioCatFilter = cat; renderMain(); },
  setRatioViewMode(mode) { ui.ratioViewMode = mode; ui.ratioAddMenuOpen = false; renderMain(); },
  setRatioCompareMode(mode) { ui.ratioCompareMode = mode; renderMain(); },
  toggleRatioAddMenu() { ui.ratioAddMenuOpen = !ui.ratioAddMenuOpen; renderMain(); },
  toggleRatioSelect(key, ev) {
    if (ev) ev.stopPropagation();
    const idx = ui.ratioSelected.indexOf(key);
    if (idx >= 0) {
      ui.ratioSelected.splice(idx, 1);
    } else {
      if (ui.ratioSelected.length >= 4) {
        showToast('Maximum 4 ratios dans le comparateur — retirez-en un d\'abord.');
        return;
      }
      ui.ratioSelected.push(key);
    }
    ui.ratioAddMenuOpen = false;
    renderMain();
  },
  clearRatioSelection() {
    ui.ratioSelected = [];
    if (ui.ratioViewMode === 'compare') ui.ratioViewMode = 'categories';
    renderMain();
  },
  applyRatioPack(packId) {
    const pack = RATIO_PACKS.find(p => p.id === packId);
    if (!pack) return;
    ui.ratioSelected = [...pack.keys];
    ui.ratioCatFilter = 'all';
    showToast(`${pack.label} sélectionné (${pack.keys.length} ratios)`);
    renderMain();
  },
  openRatioDetail(key) {
    ui.ratioDetailKey = key;
    renderRatioDetailDrawerContent(ui, fmtMoney, fmtPct, escAttr);
    document.getElementById('ratioDetailDrawer').classList.remove('hidden');
  },
  closeRatioDetail() {
    ui.ratioDetailKey = null;
    const el = document.getElementById('ratioDetailDrawer');
    if (el) el.classList.add('hidden');
  },
  setGranularity(g) { ui.granularity = g; updateControlsUI(); renderMain(); },
  setYear(y) { ui.selectedYear = Number(y); updateControlsUI(); renderMain(); },
  setUnit(u) { ui.unit = u; updateControlsUI(); renderMain(); if (ui.pilotesOpen) renderPilotesImpact(); },
  toggleExp(g) { ui.expanded[g] = !ui.expanded[g]; renderMain(); },
  toggleMobileRibbon() {
    ui.mobileRibbonOpen = !ui.mobileRibbonOpen;
    const rc = document.getElementById('ribbonControls');
    rc.classList.toggle('hidden', !ui.mobileRibbonOpen);
    rc.classList.toggle('flex', ui.mobileRibbonOpen);
    document.getElementById('mobileRibbonChev').textContent = ui.mobileRibbonOpen ? '▴' : '▾';
  },
  toggleTheme() {
    const cur = document.documentElement.getAttribute('data-theme') || 'light';
    const nxt = cur === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', nxt);
    localStorage.setItem('menara_theme', nxt);
    document.getElementById('btnTheme').textContent = nxt === 'dark' ? '☀' : '☾';
  },
  togglePilotesPane(force) {
    ui.pilotesOpen = typeof force === 'boolean' ? force : !ui.pilotesOpen;
    if (ui.pilotesOpen && ui.fullPilotes) ui.fullPilotes = false;
    updatePilotesPaneUI();
    if (ui.pilotesOpen) renderPilotesPane();
  },
  setPilotesTab(t) { ui.pilotesPaneTab = t; renderPilotesPane(); },
  openPilotesTab(t) { ui.pilotesPaneTab = t || 'cgnc'; ui.pilotesOpen = true; updatePilotesPaneUI(); renderPilotesPane(); },
  openFullPilotes() { ui.prevPillar = ui.activePillar; ui.fullPilotes = true; ui.pilotesOpen = false; updatePilotesPaneUI(); renderMain(); },
  closeFullPilotes() { ui.fullPilotes = false; ui.activePillar = ui.prevPillar || 'etats'; renderAll(); },

  // Mutations persistées API
  activateScenario(slug) { applyWorkspace(api.activateScenario(slug, ui.stressId), `Scénario activé : ${slug}`); },
  resetScenario() { applyWorkspace(api.resetScenario(ui.stressId), 'Pilotes réinitialisés (Central)'); },
  updatePilot(key, raw) {
    const val = key === 'tvaRegime' ? raw : parseFloat(raw);
    if (key !== 'tvaRegime' && isNaN(val)) return;
    applyWorkspace(api.patchScenario({ pilotes: { [key]: val } }, ui.stressId), `Pilote ${key} = ${val} sauvegardé`);
  },
  updateH13(field, idx, raw) {
    const v = parseFloat(raw);
    if (isNaN(v)) return;
    const h = structuredClone(ui.ws.active_scenario.h13s);
    if (idx === null) h[field] = v;
    else h[field][idx] = v;
    applyWorkspace(api.patchScenario({ h13s: h }, ui.stressId), 'Hypothèses 13S sauvegardées');
  },
  updateBudget(k, raw) {
    const v = parseFloat(raw);
    if (isNaN(v)) return;
    applyWorkspace(api.patchScenario({ budget_2026: { [k]: v } }, ui.stressId), 'Budget 2026 mis à jour');
  },
  updateReconcil(k, raw) { applyWorkspace(api.patchScenario({ reconcil: { [k]: raw } }, ui.stressId), 'Réconciliation sauvegardée'); },
  updateProfile(who, k, raw) {
    const v = parseFloat(raw);
    if (isNaN(v)) return;
    applyWorkspace(api.patchScenario({ [who]: { [k]: v } }, ui.stressId), 'Courbe AR/AP mise à jour');
  },
  setStress(id) { ui.stressId = id; applyWorkspace(api.getWorkspace(id)); },
  updateDaily(field, raw) {
    const v = parseFloat(raw);
    if (isNaN(v)) return;
    applyWorkspace(api.patchDaily({ [field]: v }), 'Position bancaire du jour enregistrée');
  },
  toggleSchedule(id) { applyWorkspace(api.toggleSchedule(id), 'Pointage enregistré en base SQLite'); },
  cycleTask(id) { applyWorkspace(api.cycleTask(id), 'Statut tâche mis à jour'); },
  updateRecu(mod, idx, raw) {
    const v = raw === '' ? null : parseFloat(raw);
    applyWorkspace(api.upsertRecu(mod, idx, isNaN(v) ? null : v), 'Zone Reçu enregistrée');
  },
  async handleFileUpload(input) {
    const file = input.files?.[0];
    if (!file) return;
    try {
      const ws = await api.uploadFile(file, String(ui.selectedYear), true);
      ui.lastImportReport = ws.import_report;
      ui.ws = ws;
      renderAll();
      showToast(`Fichier importé : ${file.name}`);
    } catch (err) {
      showToast(err.message, true);
    } finally {
      input.value = '';
    }
  },
  async syncExcel() {
    try {
      const ws = await api.syncBundledExcel();
      ui.lastImportReport = ws.import_report;
      ui.ws = ws;
      renderAll();
      showToast('Modele-Marocain-CGNC-v2.xlsx synchronisé');
    } catch (err) {
      showToast(err.message, true);
    }
  },

  // Traçabilité & Copilot
  inspectCell(ref, label, valStr, formula, pilotTab = 'cgnc') {
    document.getElementById('auditTitle').textContent = `${ref} — ${label}`;
    document.getElementById('auditBody').innerHTML = `
      <div class="p-3.5 rounded-xl border border-[var(--border)] bg-[var(--background)] space-y-1"><div class="text-xs font-semibold uppercase text-[var(--muted-foreground)]">Valeur calculée (${ui.unit})</div><div class="text-2xl font-mono font-bold tabular text-[var(--primary)]">${valStr}</div></div>
      <div class="p-3.5 rounded-xl border border-[var(--border)] bg-[var(--card)] space-y-1.5"><div class="text-xs font-semibold uppercase text-[var(--muted-foreground)]">Formule &amp; Règle CGNC v2</div><div class="font-mono leading-relaxed">${formula}</div></div>
      <div class="p-3.5 rounded-xl border tint-success space-y-1"><div class="font-semibold">Statut d'audit : CONTRÔLÉ (${ui.ws.controls.passed}/${ui.ws.controls.total})</div><div>Scénario : <strong>${ui.ws.active_scenario.name}</strong> · Menara Préfa Global</div></div>
      <button onclick="appActions.closeAudit(); appActions.openPilotesTab('${pilotTab}')" class="w-full py-2.5 px-3 rounded-lg bg-[var(--primary)] text-[var(--primary-foreground)] font-semibold hover:opacity-90 flex items-center justify-center gap-2"><span>⚙ Modifier le pilote associé</span><span>→</span></button>`;
    document.getElementById('auditDrawer').classList.remove('hidden');
  },
  closeAudit() { document.getElementById('auditDrawer').classList.add('hidden'); },
  openCopilot() {
    document.getElementById('copilotChips').innerHTML = ['Impact ciment +2%', 'DSO +10 jours', 'Point bas stress combiné', 'Seuil IS 100 MDH', 'Alertes Loi 69-21', 'Écarts budget'].map(q => `<button onclick="appActions.askCop('${q}')" class="px-2.5 py-1 rounded-full border border-[var(--border)] bg-[var(--background)] text-xs hover:border-[var(--primary)]">${q}</button>`).join('');
    renderCop();
    document.getElementById('copilotBackdrop').classList.remove('hidden');
    setTimeout(() => document.getElementById('copilotInput').focus(), 50);
  },
  closeCopilot() { document.getElementById('copilotBackdrop').classList.add('hidden'); },
  sendCopilot(e) { e.preventDefault(); const i = document.getElementById('copilotInput'); if (!i.value.trim()) return; this.askCop(i.value.trim()); i.value = ''; },
  async askCop(q) {
    ui.copilotMsgs.push({ role: 'user', txt: q });
    renderCop();
    try {
      const res = await api.askCopilot(q);
      ui.copilotMsgs.push({ role: 'ai', txt: res.reply });
    } catch (err) {
      ui.copilotMsgs.push({ role: 'ai', txt: `Erreur Copilot : ${err.message}` });
    }
    renderCop();
  },

  // Modales (RBAC / Version Scénario / Flux S1 / Tâche / Mapping)
  openModal(title, html) {
    document.getElementById('modalTitle').textContent = title;
    document.getElementById('modalBody').innerHTML = html;
    document.getElementById('modalBackdrop').classList.remove('hidden');
  },
  closeModal() { document.getElementById('modalBackdrop').classList.add('hidden'); },
  openRoleModal() {
    this.openModal('Profil & Rôle RBAC (Sécurité)', `
      <p class="text-[var(--muted-foreground)]">Sélectionnez un rôle pour tester les permissions serveur (le rôle <strong>LECTURE / CAC</strong> bloque toute écriture avec HTTP 403).</p>
      <div class="space-y-2">${ui.ws.users.map(u => `<button onclick="appActions.switchRole('${u.email}')" class="w-full p-2.5 rounded-xl border flex items-center justify-between text-left ${u.email === ui.ws.user.email ? 'tint-primary font-semibold' : 'border-[var(--border)] bg-[var(--background)] hover:border-[var(--primary)]'}"><div><div>${u.full_name}</div><div class="text-[var(--muted-foreground)] font-mono">${u.email}</div></div><span class="px-2 py-0.5 rounded border font-mono">${u.role}</span></button>`).join('')}</div>`);
  },
  async switchRole(email) {
    try {
      const res = await api.switchRole(email);
      api.setToken(res.token);
      this.closeModal();
      await applyWorkspace(api.getWorkspace(ui.stressId), `Connecté : ${res.user.full_name} (${res.user.role})`);
    } catch (err) { showToast(err.message, true); }
  },
  openCloneModal() {
    this.openModal('Sauvegarder une version du scénario', `
      <form onsubmit="appActions.submitClone(event)" class="space-y-3">
        <label class="block"><span class="font-semibold">Nom de la version</span><input id="cloneNameInp" required placeholder="Ex: Forecast T2 — Hausse Ciment" class="mt-1 w-full rounded-lg border border-[var(--border)] bg-[var(--background)] px-3 py-2 text-xs" /></label>
        <button type="submit" class="w-full py-2 rounded-lg bg-[var(--primary)] text-[var(--primary-foreground)] font-semibold">Sauvegarder en base SQLite</button>
      </form>`);
  },
  submitClone(e) {
    e.preventDefault();
    const name = document.getElementById('cloneNameInp').value.trim();
    this.closeModal();
    applyWorkspace(api.cloneScenario(name, ui.stressId), `Version « ${name} » sauvegardée`);
  },
  openAddFlowModal() {
    this.openModal('Ajouter un flux à l\'échéancier S1', `
      <form onsubmit="appActions.submitFlow(event)" class="space-y-2.5">
        <div class="grid grid-cols-2 gap-2">
          <input id="flDate" required value="Ven 25/12" placeholder="Date" class="rounded-lg border border-[var(--border)] bg-[var(--background)] px-2.5 py-1.5" />
          <select id="flBanque" class="rounded-lg border border-[var(--border)] bg-[var(--background)] px-2.5 py-1.5"><option value="AWB">AWB</option><option value="BCP">BCP</option></select>
        </div>
        <input id="flTiers" required placeholder="Tiers / Fournisseur / Client" class="w-full rounded-lg border border-[var(--border)] bg-[var(--background)] px-2.5 py-1.5" />
        <input id="flNature" required placeholder="Nature (ex: Béton, LCN chantier…)" class="w-full rounded-lg border border-[var(--border)] bg-[var(--background)] px-2.5 py-1.5" />
        <input id="flMontant" required type="number" step="50000" placeholder="Montant TTC (MAD)" class="w-full rounded-lg border border-[var(--border)] bg-[var(--background)] px-2.5 py-1.5" />
        <div class="flex gap-4 pt-1"><label class="flex items-center gap-1.5"><input id="flIn" type="checkbox" /> Encaissement (+)</label><label class="flex items-center gap-1.5"><input id="fl69" type="checkbox" /> Alerte Loi 69-21</label></div>
        <button type="submit" class="w-full py-2 rounded-lg bg-[var(--primary)] text-[var(--primary-foreground)] font-semibold">Enregistrer le flux</button>
      </form>`);
  },
  submitFlow(e) {
    e.preventDefault();
    const payload = {
      due_date: document.getElementById('flDate').value,
      banque: document.getElementById('flBanque').value,
      tiers: document.getElementById('flTiers').value,
      nature: document.getElementById('flNature').value,
      montant: Number(document.getElementById('flMontant').value),
      is_in: document.getElementById('flIn').checked,
      is_loi69: document.getElementById('fl69').checked,
      anciennete: document.getElementById('fl69').checked ? 'J+54' : '—',
    };
    this.closeModal();
    applyWorkspace(api.addSchedule(payload), 'Flux ajouté à l\'échéancier S1');
  },
  openAddTaskModal() {
    this.openModal('Nouvelle tâche DAF', `
      <form onsubmit="appActions.submitTask(event)" class="space-y-2.5">
        <div class="grid grid-cols-2 gap-2">
          <input id="tkEch" required placeholder="Échéance (ex: 16h00)" class="rounded-lg border border-[var(--border)] bg-[var(--background)] px-2.5 py-1.5" />
          <input id="tkPole" required placeholder="Pôle (ex: Trésorerie)" class="rounded-lg border border-[var(--border)] bg-[var(--background)] px-2.5 py-1.5" />
        </div>
        <input id="tkTache" required placeholder="Description de la tâche" class="w-full rounded-lg border border-[var(--border)] bg-[var(--background)] px-2.5 py-1.5" />
        <input id="tkResp" required value="M. Tazi" placeholder="Responsable" class="w-full rounded-lg border border-[var(--border)] bg-[var(--background)] px-2.5 py-1.5" />
        <button type="submit" class="w-full py-2 rounded-lg bg-[var(--primary)] text-[var(--primary-foreground)] font-semibold">Ajouter à la cadence ${ui.orgCadence}</button>
      </form>`);
  },
  submitTask(e) {
    e.preventDefault();
    const payload = { cadence: ui.orgCadence, echeance: document.getElementById('tkEch').value, pole: document.getElementById('tkPole').value, tache: document.getElementById('tkTache').value, responsable: document.getElementById('tkResp').value };
    this.closeModal();
    applyWorkspace(api.addTask(payload), 'Tâche DAF enregistrée');
  },
  openAddMappingModal() {
    this.openModal('Ajouter une règle de Mapping CGNC', `
      <form onsubmit="appActions.submitMapping(event)" class="space-y-2.5">
        <div class="grid grid-cols-2 gap-2">
          <input id="mpInt" required placeholder="Code interne (ex: 6129)" class="rounded-lg border border-[var(--border)] bg-[var(--background)] px-2.5 py-1.5" />
          <input id="mpOff" required placeholder="CGNC officiel (ex: 61219)" class="rounded-lg border border-[var(--border)] bg-[var(--background)] px-2.5 py-1.5" />
        </div>
        <input id="mpLbl" required placeholder="Libellé du compte" class="w-full rounded-lg border border-[var(--border)] bg-[var(--background)] px-2.5 py-1.5" />
        <input id="mpNote" placeholder="Note d'audit" class="w-full rounded-lg border border-[var(--border)] bg-[var(--background)] px-2.5 py-1.5" />
        <button type="submit" class="w-full py-2 rounded-lg bg-[var(--primary)] text-[var(--primary-foreground)] font-semibold">Enregistrer la règle</button>
      </form>`);
  },
  submitMapping(e) {
    e.preventDefault();
    const payload = { internal_code: document.getElementById('mpInt').value, official_cgnc: document.getElementById('mpOff').value, label: document.getElementById('mpLbl').value, audit_note: document.getElementById('mpNote').value };
    this.closeModal();
    applyWorkspace(api.addMapping(payload), 'Règle de mapping enregistrée');
  },
};

function renderCop() {
  const box = document.getElementById('copilotMsgs');
  box.innerHTML = ui.copilotMsgs.map(m => `<div class="flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}"><div class="max-w-[90%] rounded-xl px-3.5 py-2 border ${m.role === 'user' ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'bg-[var(--background)] border-[var(--border)]'}">${m.txt}</div></div>`).join('');
  box.scrollTop = box.scrollHeight;
}

document.addEventListener('keydown', e => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); window.appActions.openCopilot(); }
  else if (e.key === 'Escape') { window.appActions.closeRatioDetail(); window.appActions.closeAudit(); window.appActions.closeCopilot(); window.appActions.closeModal(); }
});

initTheme();
applyWorkspace(api.getWorkspace(ui.stressId));
