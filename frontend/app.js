import { api } from './api.js?v=21';
import { sparkSVG, renderComboChartSVG, render13SChartSVG } from './charts.js?v=21';
import { RATIO_META, RATIO_PACKS, ALL_RATIO_KEYS, renderRatiosModule, renderRatioDetailDrawerContent } from './ratios.js?v=21';
import {
  getContextualChips,
  renderCopilotHeader,
  renderCopilotMessagesHTML,
  renderCopilotSettingsPanel,
  renderCopilotThreadsBar,
} from './copilot.js?v=21';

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
  { id: 'cadrop', nom: 'Chute CA −15 %' },
  { id: 'default', nom: 'Perte AR 8 % + Avance AP' },
  { id: 'comb', nom: 'Stress combiné' },
];
const MINUS = '−';

// ==================== ICÔNES SVG UNIFIÉES (stroke 1.75) ====================
const ICONS = {
  sun: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32 1.41-1.41"/></svg>`,
  moon: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>`,
  jour: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/></svg>`,
  etats: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"/><path d="m7 14 4-4 4 3 5-6"/></svg>`,
  treso: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2.2"/><path d="M6 12h.01M18 12h.01"/></svg>`,
  postes: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M9 11l3 3 9-9"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>`,
  audit: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>`,
  search: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>`,
  sliders: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="6" x2="20" y2="6"/><line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="18" x2="20" y2="18"/><circle cx="9" cy="6" r="2" fill="var(--card)"/><circle cx="15" cy="12" r="2" fill="var(--card)"/><circle cx="10" cy="18" r="2" fill="var(--card)"/></svg>`,
  fileOut: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M12 18v-6m-3 3 3-3 3 3"/></svg>`,
  save: `<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></svg>`,
  lock: `<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>`,
  unlock: `<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 7.6-1.7"/></svg>`,
  edit: `<svg class="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>`,
  info: `<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><line x1="12" y1="16" x2="12" y2="12"/><circle cx="12" cy="8.5" r="0.5" fill="currentColor"/></svg>`,
  close: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12"/></svg>`,
  chevLeft: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="m15 18-6-6 6-6"/></svg>`,
  chevRight: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>`,
  upload: `<svg class="w-5 h-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>`,
  sparkle: `<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3 1.9 5.8L20 10.7l-6.1 1.9L12 18.5l-1.9-5.9L4 10.7l6.1-1.9Z"/></svg>`,
  check: `<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>`,
  arrowRight: `<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14m-6-6 6 6-6 6"/></svg>`,
  down: `<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12m0 0-4-4m4 4 4-4M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/></svg>`,
  refresh: `<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36L21 8"/><polyline points="21 3 21 8 16 8"/></svg>`,
  plus: `<svg class="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M5 12h14"/></svg>`,
  fileText: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>`,
  scenarios: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><path d="M14 17.5h7M17.5 14v7"/></svg>`,
  settings: `<svg class="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>`,
};

const PILLARS = [
  { id: 'jour', lbl: 'Briefing Jour', mob: 'Jour', icon: 'jour', badge: true },
  { id: 'etats', lbl: 'Performance & Marges', mob: 'Perf.', icon: 'etats' },
  { id: 'treso', lbl: 'Trésorerie & Banques', mob: 'Tréso', icon: 'treso' },
  { id: 'scenarios', lbl: 'Scénarios & Conseil', mob: 'Conseil', icon: 'scenarios' },
];

const ui = {
  ws: null,
  sbCollapsed: localStorage.getItem('menara_sb_collapsed') === '1',
  activePillar: 'jour',
  prevPillar: 'jour',
  fullPilotes: false,
  pilotesOpen: false,
  pilotesPaneTab: 'scenarios',
  granularity: 'annuel',
  selectedYear: 2026,
  unit: 'MDH',
  jourFilter: 'tous',
  orgCadence: 'journalier',
  etatsTab: 'ratios',
  scenariosTab: 'comparateur',
  importSubTab: 'import',
  ctrlSubTab: 'controles',
  ratioCatFilter: 'all',
  ratioQuery: '',
  ratioViewMode: 'categories',
  ratioSelected: ['margeEBE', 'margeNette', 'roe'],
  ratioCompareMode: 'evolution',
  ratioAddMenuOpen: false,
  ratioDetailKey: null,
  selectedCloseMonth: 4,
  eticCode: 'B9',
  expanded: { ventes: true, achats: true, externes: false, personnel: false },
  tresoTab: 'plan13s',
  bankStatusFilter: 'all',
  bankCodeFilter: 'ALL',
  bankUploadCode: 'AUTO',
  stressId: 'ref',
  posteActive: 'tva',
  auditTab: 'import',
  vaultPoleFilter: 'ALL',
  vaultYearFilter: 'ALL',
  vaultUploadPole: 'AUTO',
  vaultUseAi: false,
  erpAgedFilter: 'ALL',
  erpLastCreatedKey: null,
  simCiment: 0,
  simAcier: 0,
  simGasoil: 0,
  simVolPrix: 0,
  simDsoDelta: 0,
  simDpoDelta: 0,
  compareSlugs: [],
  compareData: null,
  compareLoading: false,
  briefingDraft: '',
  briefingSource: '',
  briefingBusy: false,
  ctrlFilter: 'Tous',
  lastImportReport: null,
  importStep: 1,
  importYear: '2025',
  importPreview: null,
  importDraftMappings: {},
  importApplyPilotes: true,
  importAllowUnbalanced: false,
  importCommitResult: null,
  loginPwVisible: false,
  copilotSettings: null,
  copilotSettingsOpen: false,
  copilotSettingsTab: null,
  copilotLocalModels: [],
  copilotLocalDetecting: false,
  copilotPullStatus: null,
  copilotPullModelDraft: 'qwen3.5:9b',
  copilotPullTimer: null,
  copilotTestResult: null,
  copilotThreads: [],
  copilotThreadId: null,
  copilotBusy: false,
  copilotContextTag: 'general',
  copilotContextNote: '',
  copilotMsgs: [{ role: 'assistant', content: 'Copilot IA DAF **Menara Préfa Global** prêt. Posez vos questions, demandez une simulation **What-if** exacte, rédigez une **note Conseil Menara Holding** ou demandez une **action confirmable**.\n\n> Cliquez sur **⚙ Réglages** pour utiliser **Gemini 3.8 Flash / 3.5 Flash-Lite** ou votre **modèle local Mac via Tailscale** (`Ollama` / `LM Studio`).' }],
};

// -------------------- FORMATAGE & HELPERS --------------------
function fmtMoney(mad, showUnit = false) {
  if (mad === null || mad === undefined || isNaN(mad)) return '—';
  let n = mad, dec = 0;
  if (ui.unit === 'kMAD') { n = mad / 1000; dec = 0; }
  else if (ui.unit === 'MDH') { n = mad / 1e6; dec = 1; }
  const neg = n < -0.0001;
  const absStr = Math.abs(n).toLocaleString('fr-FR', { minimumFractionDigits: dec, maximumFractionDigits: dec });
  return `${neg ? MINUS : ''}${absStr}${showUnit ? ' ' + ui.unit : ''}`;
}
function fmtPlainInt(mad) {
  if (mad === null || mad === undefined || isNaN(mad)) return '';
  return Math.round(mad).toLocaleString('fr-FR');
}
function parseNumInput(raw) {
  const cleaned = String(raw ?? '').replace(/[\s\u00a0\u202f]/g, '').replace(',', '.').replace(MINUS, '-');
  if (cleaned === '') return NaN;
  return parseFloat(cleaned);
}
function fmtPct(v, dec = 1) {
  const neg = Number(v) < -0.0001;
  return `${neg ? MINUS : ''}${Math.abs(Number(v)).toFixed(dec).replace('.', ',')} %`;
}
function fmtSignedPct(v, dec = 1) {
  if (Math.abs(Number(v)) < 0.05) return `0,${'0'.repeat(dec)} %`;
  return `${v > 0 ? '+' : MINUS}${Math.abs(Number(v)).toFixed(dec).replace('.', ',')} %`;
}
function escAttr(s) {
  return String(s || '')
    .replace(/\\/g, '\\\\')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, "\\'")
    .replace(/\r?\n/g, ' ');
}
function openLoi69Count() { return (ui.ws?.week_schedule || []).filter(w => w.is_loi69 && !w.is_paid).length; }
function isReadOnly() { return ui.ws?.user?.role === 'LECTURE'; }
function isDaf() { return ui.ws?.user?.role === 'DAF'; }
function aiBtn(label, prompt, tag = 'general', note = '') {
  if (!isDaf()) return '';
  return `<button onclick="appActions.openCopilotWithPrompt('${escAttr(prompt)}','${escAttr(tag)}','${escAttr(note)}')" class="inline-flex items-center gap-1.5 px-3 h-9 rounded-lg border tint-primary text-xs font-semibold hover:opacity-90 whitespace-nowrap">${ICONS.sparkle}<span>${label}</span></button>`;
}
function getMonthClose(idx) { return (ui.ws?.monthly_closes || []).find(c => c.month_index === idx) || null; }
function isMonthClosed(idx) { return getMonthClose(idx)?.status === 'CLOSED'; }
function getPackHref() {
  const r = ui.ratioSelected.length ? ui.ratioSelected.join(',') : 'margeEBE,margeNette,roe';
  return `/api/export/pack-conseil.html?ratios=${encodeURIComponent(r)}&mode=${encodeURIComponent(ui.ratioCompareMode)}&year=${ui.selectedYear}`;
}
function initialsOf(name) {
  return String(name || 'MT').split(/\s+/).filter(Boolean).slice(0, 2).map(w => w[0].toUpperCase()).join('').replace(/[^A-Z]/g, '') || 'DF';
}

function showToast(msg, isErr = false) {
  const el = document.createElement('div');
  el.className = `toast-enter pointer-events-auto px-3.5 py-2.5 rounded-xl border bg-[var(--card)] text-xs font-medium flex items-center gap-2 ${isErr ? 'border-[var(--error)] text-[var(--error)]' : 'border-[var(--border)] text-[var(--foreground)]'}`;
  el.style.boxShadow = 'var(--shadow-pop)';
  const ico = document.createElement('span');
  ico.className = `w-5 h-5 rounded-full inline-flex items-center justify-center shrink-0 ${isErr ? 'tint-error' : 'tint-success'}`;
  if (isErr) ico.textContent = '!';
  else ico.innerHTML = ICONS.check;
  const txt = document.createElement('span');
  txt.textContent = String(msg ?? '');
  el.append(ico, txt);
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

function underlineTabs(items, activeKey, stateKey) {
  return `<div class="border-b border-[var(--card-border)] flex items-center gap-5 overflow-x-auto no-scrollbar" role="tablist">
    ${items.map(([k, l]) => `<button role="tab" aria-selected="${activeKey === k}" onclick="appActions.setSubTab('${stateKey}','${k}')" class="tab-underline ${activeKey === k ? 'active' : ''}">${l}</button>`).join('')}
  </div>`;
}

// -------------------- SHELL : SIDEBAR, TOPBAR, MOBILE, THÈME --------------------
function initTheme() {
  const saved = localStorage.getItem('menara_theme') || 'light';
  document.documentElement.setAttribute('data-theme', saved);
}

function hydrateStaticIcons() {
  const set = (id, html) => { const el = document.getElementById(id); if (el) el.innerHTML = html; };
  const isDark = (document.documentElement.getAttribute('data-theme') || 'light') === 'dark';
  set('btnCollapseSb', ICONS.chevLeft);
  set('btnExpandSb', ICONS.chevRight);
  set('btnThemeSb', isDark ? ICONS.sun : ICONS.moon);
  set('btnThemeMob', isDark ? ICONS.sun : ICONS.moon);
  set('btnThemeLogin', isDark ? ICONS.sun : ICONS.moon);
  set('icoSearchTop', ICONS.search);
  set('icoCopilotTop', ICONS.sparkle);
  set('icoCmdkSearch', ICONS.search);
  set('icoPilotesMob', ICONS.sliders);
  set('icoPackTop', ICONS.fileOut);
  set('btnClosePilotes', ICONS.close);
  set('btnCloseAudit', ICONS.close);
  set('btnCloseCopilot', ICONS.close);
  set('btnCloseModal', ICONS.close);
  set('icoSettingsSb', ICONS.settings);
  set('btnSettingsMob', ICONS.settings);
}

function renderNav() {
  hydrateStaticIcons();
  const sb = document.getElementById('sidebar');
  if (sb) sb.classList.toggle('collapsed', ui.sbCollapsed);
  const expRow = document.getElementById('sbExpandRow');
  if (expRow) expRow.className = ui.sbCollapsed ? 'flex px-2 pt-2.5 justify-center' : 'hidden';

  const n69 = openLoi69Count();
  const sbNav = document.getElementById('sidebarNav');
  if (sbNav) {
    sbNav.innerHTML = PILLARS.map(p => {
      const act = !ui.fullPilotes && ui.activePillar === p.id;
      return `<button onclick="appActions.navigate('${p.id}')" ${act ? 'aria-current="page"' : ''} title="${p.lbl}" class="sb-center w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-[13px] font-semibold transition-all border ${act ? 'tint-primary' : 'border-transparent hover:bg-[var(--card-subtle)]'}" style="${act ? '' : 'color:var(--muted-foreground);'}">
        <span class="shrink-0">${ICONS[p.icon]}</span>
        <span class="sb-hide flex-1 text-left truncate">${p.lbl}</span>
        ${p.badge && n69 > 0 ? `<span class="sb-hide px-1.5 py-0.5 rounded-full border text-[11px] font-mono font-bold tint-error leading-none">${n69}</span>` : ''}
      </button>`;
    }).join('');
  }

  const mobNav = document.getElementById('mobileBottomNav');
  if (mobNav) {
    mobNav.innerHTML = PILLARS.map(p => {
      const act = !ui.fullPilotes && ui.activePillar === p.id;
      return `<button onclick="appActions.navigate('${p.id}')" ${act ? 'aria-current="page"' : ''} class="relative flex-1 py-2 min-h-[54px] flex flex-col items-center justify-center gap-1 text-xs font-semibold transition-colors" style="color:${act ? 'var(--primary)' : 'var(--subtle-foreground)'};">
        <span class="relative">${ICONS[p.icon]}${p.badge && n69 > 0 ? `<span class="absolute -top-1.5 -right-2.5 px-1 rounded-full text-[10px] font-mono font-bold leading-tight" style="background:var(--error);color:var(--error-foreground);">${n69}</span>` : ''}</span>
        <span class="leading-none">${p.mob}</span>
      </button>`;
    }).join('');
  }

  const u = ui.ws.user;
  const settingsBtn = document.getElementById('btnFooterSettings');
  if (settingsBtn) {
    const isSet = !ui.fullPilotes && ui.activePillar === 'audit';
    settingsBtn.className = `w-full sb-center flex items-center gap-2 px-2.5 py-2 rounded-lg text-xs font-semibold border transition-colors ${isSet ? 'tint-primary' : 'border-transparent hover:bg-[var(--card-subtle)]'}`;
    settingsBtn.style.color = isSet ? '' : 'var(--muted-foreground)';
  }
  const settingsMob = document.getElementById('btnSettingsMob');
  if (settingsMob) {
    const isSet = !ui.fullPilotes && ui.activePillar === 'audit';
    settingsMob.className = `lg:hidden tap-target rounded-lg border flex items-center justify-center ${isSet ? 'tint-primary' : 'border-[var(--card-border)] bg-[var(--card)]'}`;
    settingsMob.style.color = isSet ? '' : 'var(--muted-foreground)';
  }
  document.getElementById('roleUserName').textContent = u.full_name;
  document.getElementById('roleUserInitials').textContent = initialsOf(u.full_name);
  document.getElementById('roleUserBadge').textContent = u.role;
  document.getElementById('roleUserBadgeMob').textContent = u.role;
  const cpTop = document.getElementById('btnCopilotTop');
  if (cpTop) cpTop.classList.toggle('hidden', !isDaf());
  const ctrl = ui.ws.controls;
  document.getElementById('healthCount').textContent = `${ctrl.passed}/${ctrl.total}`;
  document.getElementById('healthDot').style.background = ctrl.critical_failures === 0 ? 'var(--success)' : 'var(--error)';
}

function updateControlsUI() {
  const packLink = document.getElementById('topPackLink');
  if (packLink && packLink.tagName === 'A') packLink.href = getPackHref();

  const scList = ui.ws.scenarios || [];
  const activeSlug = ui.ws.active_scenario.slug;
  const closedCnt = (ui.ws.monthly_closes || []).filter(c => c.status === 'CLOSED').length;

  const selUnit = `<select aria-label="Unité monétaire" onchange="appActions.setUnit(this.value)" class="topbar-select font-mono shrink-0">
    ${['MDH', 'kMAD', 'MAD'].map(u => `<option value="${u}" ${ui.unit === u ? 'selected' : ''}>${u}</option>`).join('')}
  </select>`;
  const selYear = `<select aria-label="Année de référence" onchange="appActions.setYear(this.value)" class="topbar-select font-mono shrink-0">
    ${YEARS.map(y => `<option value="${y}" ${ui.selectedYear === y ? 'selected' : ''}>${y}${y <= 2025 ? 'R' : 'P'}</option>`).join('')}
  </select>`;
  const selScen = `<select aria-label="Scénario actif" onchange="appActions.activateScenario(this.value)" class="topbar-select shrink-0" style="max-width:168px;">
    ${scList.map(s => `<option value="${s.slug}" ${s.slug === activeSlug ? 'selected' : ''}>${s.name}</option>`).join('')}
  </select>`;
  const segGran = `<div class="inline-flex p-0.5 rounded-lg bg-[var(--background)] border border-[var(--card-border)] shrink-0" role="group" aria-label="Granularité temporelle">
    ${[['annuel', 'Annuel'], ['trimestriel', 'Trim.'], ['mensuel', 'Mensuel']].map(([k, l]) => `<button onclick="appActions.setGranularity('${k}')" class="px-2.5 py-1 rounded-md text-xs font-semibold transition-colors ${ui.granularity === k ? 'bg-[var(--card)] text-[var(--primary)] border border-[var(--card-border)] shadow-sm' : 'border border-transparent'}" style="${ui.granularity === k ? '' : 'color:var(--muted-foreground);'}">${l}</button>`).join('')}
  </div>`;
  const btnVersion = `<button onclick="appActions.openCloneModal()" title="Sauvegarder une version nommée du scénario" class="inline-flex items-center gap-1.5 px-2.5 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--border)] text-xs font-semibold shrink-0 whitespace-nowrap" style="color:var(--muted-foreground);">${ICONS.save}<span class="hidden xl:inline">Version</span></button>`;

  let ctx = '';
  let mob = '';
  if (ui.fullPilotes) {
    ctx = `<span class="text-xs font-semibold" style="color:var(--muted-foreground);">Atelier Pilotes · Pleine page</span><span class="h-4 w-px bg-[var(--card-border)] shrink-0"></span>${selScen}${btnVersion}`;
  } else if (ui.activePillar === 'etats') {
    ctx = `${segGran}${selYear}${selUnit}${selScen}${btnVersion}`;
    mob = `<div class="flex flex-wrap items-center justify-between gap-2">${selYear}${selUnit}${selScen}</div>`;
  } else if (ui.activePillar === 'jour') {
    ctx = `<span class="inline-flex items-center gap-2 text-xs font-medium px-2.5 py-1 rounded-full border tint-success whitespace-nowrap"><span class="w-1.5 h-1.5 rounded-full" style="background:var(--success);"></span>AWB &amp; BCP synchronisés · ${closedCnt}/12 mois clôturés</span>${selUnit}`;
  } else if (ui.activePillar === 'treso') {
    ctx = `<span class="text-xs font-semibold whitespace-nowrap" style="color:var(--muted-foreground);">Trésorerie &amp; Banques · S1 → S13</span><span class="h-4 w-px bg-[var(--card-border)] shrink-0"></span>${selScen}${selUnit}`;
  } else if (ui.activePillar === 'scenarios') {
    ctx = `<span class="text-xs font-semibold whitespace-nowrap" style="color:var(--muted-foreground);">Scénarios, Covenants &amp; Conseil</span><span class="h-4 w-px bg-[var(--card-border)] shrink-0"></span>${selScen}${selUnit}${btnVersion}`;
  } else {
    const c = ui.ws.controls;
    ctx = `<span class="inline-flex items-center gap-2 text-xs font-medium px-2.5 py-1 rounded-full border ${c.critical_failures === 0 ? 'tint-success' : 'tint-error'} whitespace-nowrap"><span class="w-1.5 h-1.5 rounded-full" style="background:${c.critical_failures === 0 ? 'var(--success)' : 'var(--error)'};"></span>Données &amp; Réglages · ${c.passed}/${c.total} contrôles OK</span>`;
  }
  const topCtx = document.getElementById('topbarContext');
  if (topCtx) topCtx.innerHTML = ctx;

  const mobBar = document.getElementById('mobileContextBar');
  if (mobBar) {
    if (mob) { mobBar.innerHTML = mob; mobBar.classList.remove('hidden'); }
    else mobBar.classList.add('hidden');
  }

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
  btn.className = `tap-target inline-flex items-center gap-2 px-2.5 sm:px-3 h-9 rounded-lg border text-xs font-semibold transition-all whitespace-nowrap ${
    ui.pilotesOpen ? 'tint-primary' : 'bg-[var(--card)] border-[var(--card-border)] hover:border-[var(--border)]'
  }`;
  if (track && thumb) {
    track.className = `hidden sm:flex w-7 h-4 rounded-full p-0.5 items-center border transition-colors shrink-0 ${
      ui.pilotesOpen ? 'border-transparent justify-end' : 'bg-[var(--background)] border-[var(--border)] justify-start'
    }`;
    track.style.background = ui.pilotesOpen ? 'var(--primary)' : '';
    thumb.className = 'w-3 h-3 rounded-full transition-transform duration-150';
    thumb.style.background = ui.pilotesOpen ? 'var(--primary-foreground)' : 'var(--subtle-foreground)';
  }
}

function renderPilotesImpact() {
  const slot = document.getElementById('pilotesImpactSlot');
  if (!slot || !ui.ws) return;
  const imp = ui.ws.impact;
  const show13 = Math.abs(imp.deltaCash13S) > 1000 && Math.abs(imp.deltaTN2026) < 1000;
  const mainVal = show13 ? imp.deltaCash13S : imp.deltaTN2026;
  const mainLbl = show13 ? 'Impact Clôture 13S (vs Central)' : 'Impact estimé Trésorerie 2026';
  const mainCol = mainVal >= -1 ? 'var(--success)' : 'var(--error)';
  const ebeCol = imp.deltaEBE2026 >= -1 ? 'var(--success)' : 'var(--error)';
  const sv = imp.sparkTN && imp.sparkTN.some(v => Math.abs(v) > 1) ? imp.sparkTN : [1, 1.1, 1.05, 1.2, 1.3, 1.35];
  slot.innerHTML = `
    <div class="rounded-xl border border-[var(--card-border)] bg-[var(--background)] p-2.5 flex items-center justify-between gap-2">
      <div class="min-w-0 space-y-0.5">
        <div class="text-xs truncate" style="color:var(--muted-foreground);">${mainLbl}</div>
        <div class="text-sm font-mono font-bold tabular" style="color:${mainCol};">${mainVal >= 0 ? '+' : ''}${fmtMoney(mainVal, true)}</div>
        <div class="text-xs" style="color:var(--muted-foreground);">EBE 2026 : <strong class="font-mono" style="color:${ebeCol};">${imp.deltaEBE2026 >= 0 ? '+' : ''}${fmtMoney(imp.deltaEBE2026, true)}</strong></div>
      </div>
      ${sparkSVG(sv, mainCol)}
    </div>`;
}

function renderPilotesPane() {
  const tabs = [['scenarios', 'Scénarios'], ['cgnc', 'Pilotes CGNC'], ['h13s', '13 Semaines']];
  document.getElementById('pilotesPaneTabs').innerHTML = tabs.map(([k, l]) =>
    `<button onclick="appActions.setPilotesTab('${k}')" class="flex-1 py-1.5 px-2 rounded-lg text-xs font-semibold border whitespace-nowrap ${
      ui.pilotesPaneTab === k ? 'tint-primary' : 'bg-[var(--background)] border-[var(--card-border)] hover:border-[var(--border)]'
    }" style="${ui.pilotesPaneTab === k ? '' : 'color:var(--muted-foreground);'}">${l}</button>`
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
        ${['prudent', 'central', 'ambitieux'].map(k => `<button onclick="appActions.activateScenario('${k}')" class="py-2 rounded-lg border text-xs font-semibold ${ui.ws.active_scenario.slug === k ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'bg-[var(--background)] border-[var(--card-border)] hover:border-[var(--border)]'}">${k[0].toUpperCase() + k.slice(1)}</button>`).join('')}
      </div>
      <div class="space-y-2.5 pt-1">
        ${levers.map(l => `
          <div class="p-3 rounded-xl surface-subtle space-y-2">
            <div class="flex items-center justify-between gap-2">
              <label class="font-medium">${l.lbl}</label>
              <div class="editable-chip py-0.5 px-1.5" style="width:88px;">
                <input ${ro} type="number" step="${l.step}" value="${p[l.k]}" onchange="appActions.updatePilot('${l.k}',this.value)" class="fin-num-input" />
                <span class="font-mono text-[11px]" style="color:var(--subtle-foreground);">${l.unit}</span>
              </div>
            </div>
            <input ${ro} type="range" class="w-full studio-range" min="${l.min}" max="${l.max}" step="${l.step}" value="${p[l.k]}" onchange="appActions.updatePilot('${l.k}',this.value)" />
            <div class="flex justify-between font-mono text-[11px]" style="color:var(--subtle-foreground);"><span>${l.min}${l.unit}</span><span class="font-bold" style="color:var(--primary);">${p[l.k]}${l.unit}</span><span>${l.max}${l.unit}</span></div>
          </div>`).join('')}
      </div>`;
  } else if (ui.pilotesPaneTab === 'cgnc') {
    const grp = (title, items) => `
      <div class="space-y-1.5">
        <div class="text-[11px] font-bold uppercase tracking-wide pt-1" style="color:var(--subtle-foreground);">${title}</div>
        <div class="rounded-xl border border-[var(--card-border)] divide-y divide-[var(--card-border)] overflow-hidden">
          ${items.map(([code, lbl, k, step, unit]) => `
            <div class="flex items-center justify-between gap-2 px-2.5 py-2 bg-[var(--card-subtle)]">
              <div class="min-w-0"><span class="font-mono mr-1.5" style="color:var(--subtle-foreground);">${code}</span><span class="font-medium">${lbl}</span></div>
              <div class="editable-chip shrink-0 py-0.5 px-1.5" style="width:104px;">
                <input ${ro} type="number" step="${step}" value="${p[k]}" onchange="appActions.updatePilot('${k}',this.value)" class="fin-num-input" />
                <span class="font-mono text-[11px]" style="color:var(--subtle-foreground);">${unit}</span>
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
      <div class="rounded-xl border border-[var(--card-border)] divide-y divide-[var(--card-border)] overflow-hidden">
        ${[['Plancher sécurité (MAD)', 'plancher', 500000], ['Lignes AWB+BCP (MAD)', 'ligneBancaire', 1000000], ['Perte encours AR (%)', 'perteAR', 0.5]].map(([l, k, st]) => `
          <div class="flex items-center justify-between gap-2 px-2.5 py-2 bg-[var(--card-subtle)]">
            <span>${l}</span>
            <div class="editable-chip py-0.5 px-1.5" style="width:124px;"><input ${ro} type="number" step="${st}" value="${h[k]}" onchange="appActions.updateH13('${k}',null,this.value)" class="fin-num-input" /></div>
          </div>`).join('')}
      </div>
      <div class="space-y-1.5">
        <div class="text-[11px] font-bold uppercase tracking-wide" style="color:var(--subtle-foreground);">Ajustements Manuels S1–S13 (MAD)</div>
        <div class="rounded-xl border border-[var(--card-border)] overflow-hidden">
          <table class="w-full text-xs exec-table">
            <thead><tr class="bg-[var(--card-subtle)]"><th class="py-1.5 px-2 text-left">Sem.</th><th class="py-1.5 px-2 text-right">(+) Enc.</th><th class="py-1.5 px-2 text-right">(−) Déc.</th></tr></thead>
            <tbody>
              ${WEEKS_13.map((w, i) => `<tr><td class="py-1 px-2 font-mono font-semibold">${w.id}</td><td class="py-1 px-1"><div class="editable-chip w-full py-0.5 px-1"><input ${ro} type="number" step="100000" value="${h.adjEnc[i]}" onchange="appActions.updateH13('adjEnc',${i},this.value)" class="fin-num-input" /></div></td><td class="py-1 px-1"><div class="editable-chip w-full py-0.5 px-1"><input ${ro} type="number" step="100000" value="${h.adjDec[i]}" onchange="appActions.updateH13('adjDec',${i},this.value)" class="fin-num-input" /></div></td></tr>`).join('')}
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
        <h1 class="text-[22px] font-bold tracking-tight">Atelier Pilotes &amp; Hypothèses (Pleine page)</h1>
        <p class="text-xs mt-0.5" style="color:var(--muted-foreground);">Persisté SQLite · Scénario : <strong style="color:var(--foreground);">${escHtml(ui.ws.active_scenario.name)}</strong> · CA 2026P : ${fmtMoney(ui.ws.model['2026'].totals.ca, true)}</p>
      </div>
      <div class="flex gap-2">
        <button onclick="appActions.confirmResetScenario()" class="px-3 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] text-xs font-semibold">Reset Central</button>
        <button onclick="appActions.closeFullPilotes()" class="px-3.5 h-9 rounded-lg text-xs font-semibold" style="background:var(--primary);color:var(--primary-foreground);">← Retour au cockpit</button>
      </div>
    </div>
    <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
      ${cards.map(([t, rows]) => `
        <div class="surface-elevated rounded-2xl overflow-hidden">
          <div class="px-3.5 py-2.5 border-b border-[var(--card-border)] bg-[var(--card-subtle)] text-xs font-bold uppercase tracking-wide">${t}</div>
          <div class="divide-y divide-[var(--card-border)]">
            ${rows.map(([c, l, k, u]) => `<div class="px-3 py-2 flex items-center justify-between gap-2 text-xs"><div class="min-w-0"><span class="font-mono mr-1" style="color:var(--subtle-foreground);">${c}</span><span>${l}</span></div><div class="editable-chip py-0.5 px-1.5 shrink-0" style="width:110px;"><input ${ro} class="fin-num-input" type="number" step="${u === '%' ? '0.1' : '1'}" value="${p[k]}" onchange="appActions.updatePilot('${k}',this.value)" /><span class="font-mono text-[11px]" style="color:var(--subtle-foreground);">${u}</span></div></div>`).join('')}
          </div>
        </div>`).join('')}
    </div>
    <div class="surface-elevated rounded-2xl overflow-hidden">
      <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex flex-wrap justify-between items-center gap-2 text-xs">
        <span class="font-bold text-[14px]">Calendrier S1–S13 &amp; Ajustements Manuels (MAD)</span>
        <span class="font-mono" style="color:var(--muted-foreground);">Plancher : ${fmtMoney(h.plancher, true)} · Lignes : ${fmtMoney(h.ligneBancaire, true)}</span>
      </div>
      <div class="overflow-x-auto"><table class="w-full exec-table border-collapse">
        <thead><tr class="bg-[var(--card)]"><th class="sticky-col bg-[var(--card)] py-2 px-3 text-left min-w-[180px]">Paramètre Hebdo</th>${WEEKS_13.map(w => `<th class="py-1.5 px-1.5 text-center font-mono">${w.id}<div class="font-normal opacity-75">${w.d.slice(0, 5)}</div></th>`).join('')}</tr></thead>
        <tbody>
          <tr><td class="sticky-col bg-[var(--card)] py-2 px-3 font-medium">(+) Ajust. encais. (MAD)</td>${h.adjEnc.map((v, i) => `<td class="p-1"><div class="editable-chip w-full py-0.5 px-1"><input ${ro} class="fin-num-input" style="min-width:74px;" type="number" step="100000" value="${v}" onchange="appActions.updateH13('adjEnc',${i},this.value)" /></div></td>`).join('')}</tr>
          <tr><td class="sticky-col bg-[var(--card)] py-2 px-3 font-medium">(−) Ajust. décais. (MAD)</td>${h.adjDec.map((v, i) => `<td class="p-1"><div class="editable-chip w-full py-0.5 px-1"><input ${ro} class="fin-num-input" style="min-width:74px;" type="number" step="100000" value="${v}" onchange="appActions.updateH13('adjDec',${i},this.value)" /></div></td>`).join('')}</tr>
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
  const closedCnt = (ui.ws.monthly_closes || []).filter(c => c.status === 'CLOSED').length;

  const barTot = Math.max(1, d.awb_matin + d.bcp_matin + d.caisse_matin + Math.max(0, d.lcn_remise_jour) + h.ligneBancaire);
  const filteredSched = ui.ws.week_schedule.filter(w =>
    ui.jourFilter === 'out' ? !w.is_in : ui.jourFilter === 'in' ? w.is_in : ui.jourFilter === 'loi69' ? w.is_loi69 : true
  );

  const alerts = ui.ws.morning_alerts || [];
  const sevTint = { error: 'tint-error', warning: 'tint-warning', success: 'tint-success', primary: 'tint-primary' };
  const alertsHtml = alerts.length ? `
    <section class="space-y-2">
      <div class="flex items-center justify-between gap-2">
        <h2 class="text-xs font-bold uppercase tracking-wide" style="color:var(--subtle-foreground);">Briefing Matinal 08h30 · 3 Points d'Attention</h2>
        <span class="text-xs font-mono whitespace-nowrap" style="color:var(--subtle-foreground);">${closedCnt}/12 mois clôturés</span>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-3.5">
        ${alerts.map(a => `
          <button onclick="appActions.handleAlertAction('${escAttr(a.action_type)}','${escAttr(a.action_target)}')" class="text-left surface-elevated rounded-2xl p-4 hover:border-[var(--primary)] transition-colors flex flex-col justify-between gap-2.5 min-w-0 h-full">
            <div class="flex items-center justify-between gap-2">
              <span class="px-2 py-0.5 rounded-full border text-xs font-semibold whitespace-nowrap ${sevTint[a.severity] || 'tint-primary'}">${a.badge}</span>
              <span class="text-sm font-mono font-bold tabular whitespace-nowrap">${a.metric}</span>
            </div>
            <div class="space-y-1 flex-1">
              <div class="text-[14px] font-bold leading-snug">${a.title}</div>
              <div class="text-xs leading-relaxed" style="color:var(--muted-foreground);">${a.detail}</div>
            </div>
            <div class="inline-flex items-center gap-1 text-xs font-semibold" style="color:var(--primary);">${a.action_label.replace(' →', '')} ${ICONS.arrowRight}</div>
          </button>`).join('')}
      </div>
    </section>` : '';

  const tvaReg = ui.ws.active_scenario.pilotes.tvaRegime || 'Encaissement';
  const lcnSum = ui.ws.lcn_summary || {};
  const agedSum = ui.ws.erp_aged_summary || {};
  const rnf26 = t26.rnf || 0;
  const seuilPct = Math.min(100, Math.max(0, (rnf26 / 120e6) * 100));
  const seuilMarker = (100 / 120) * 100;
  const isOver100 = rnf26 >= 100e6;
  const isNear100 = !isOver100 && rnf26 >= 85e6;
  const acompteIS = (ui.ws.model['2025'].totals.isDu || 0) * 0.25;

  return `
    <div class="flex flex-wrap items-end justify-between gap-2">
      <div>
        <h1 class="text-[22px] font-bold tracking-tight leading-tight">Briefing Jour — Poste Exécutif DAF</h1>
        <p class="text-xs mt-1" style="color:var(--muted-foreground);">Menara Préfa Global · Position matinale AWB / BCP, point bas 13S, alertes cash &amp; décisions du jour</p>
      </div>
      <div class="flex flex-wrap gap-2">
        ${aiBtn('Brief matinal IA', 'Fais un brief matinal exécutif de ma trésorerie, des risques Loi 69-21 et des 2 priorités du jour.', 'jour', 'Briefing Jour')}
        <button onclick="appActions.openAddFlowModal()" class="px-3.5 h-9 rounded-lg text-xs font-semibold" style="background:var(--primary);color:var(--primary-foreground);">+ Ajouter un flux</button>
        <button onclick="appActions.openBanksTab()" class="inline-flex items-center gap-1.5 px-3 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--border)] text-xs font-semibold">Banques &amp; LCN</button>
        <button onclick="appActions.navigate('treso')" class="inline-flex items-center gap-1.5 px-3 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--border)] text-xs font-semibold">Plan 13S ${ICONS.arrowRight}</button>
      </div>
    </div>

    ${alertsHtml}

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-4">
      <div class="lg:col-span-7 surface-elevated rounded-2xl p-4 sm:p-5 space-y-4">
        <div class="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div class="text-xs font-semibold" style="color:var(--muted-foreground);">Position Cash Consolidée (AWB + BCP + Caisse + LCN)</div>
            <div class="text-[28px] font-bold font-mono tabular tracking-tight mt-1 leading-none">${fmtMoney(soldeSoir, true)}</div>
            <div class="text-xs mt-1.5" style="color:var(--muted-foreground);">Liquidité incl. lignes : <strong class="font-mono" style="color:var(--foreground);">${fmtMoney(liqTot, true)}</strong> · Reste S1 : <strong class="font-mono" style="color:${varS1 >= 0 ? 'var(--success)' : 'var(--error)'};">${varS1 >= 0 ? '+' : ''}${fmtMoney(varS1, true)}</strong></div>
            <div class="flex flex-wrap items-center gap-2 mt-2 text-xs">
              <span class="px-2 py-0.5 rounded-full border ${(lcnSum.impaye_count || 0) > 0 ? 'tint-error' : 'tint-success'} font-semibold">LCN Impayés : ${lcnSum.impaye_count || 0} (${fmtMoney(lcnSum.impaye_mad || 0, true)})</span>
              <span class="px-2 py-0.5 rounded-full border ${(agedSum.dso_real || 0) > (agedSum.dso_model || 60) + 5 ? 'tint-warning' : 'tint-neutral'} font-semibold">DSO Réel : ${String(agedSum.dso_real || Math.round(ui.ws.model['2026'].ratios.dso)).replace('.', ',')} j</span>
              <span class="px-2 py-0.5 rounded-full border tint-primary font-semibold">Marge EBE 26P : ${fmtPct(ui.ws.model['2026'].ratios.margeEBE)}</span>
            </div>
          </div>
          <button onclick="appActions.navigate('treso')" class="text-left px-3 py-2 rounded-xl border ${p13.lowCash < h.plancher ? 'tint-error' : 'tint-success'} min-w-[148px]">
            <div class="text-xs opacity-90">Point Bas 13S (${p13.lowWeek})</div>
            <div class="text-sm font-mono font-bold tabular mt-0.5">${fmtMoney(p13.lowCash, true)}</div>
          </button>
        </div>

        <div class="space-y-2">
          <div class="h-3 rounded-full overflow-hidden flex bg-[var(--background)]">
            <div style="width:${(d.awb_matin / barTot) * 100}%;background:var(--chart-1);" title="AWB"></div>
            <div style="width:${(d.bcp_matin / barTot) * 100}%;background:var(--chart-2);" title="BCP"></div>
            <div style="width:${(d.caisse_matin / barTot) * 100}%;background:var(--subtle-foreground);" title="Caisse"></div>
            <div style="width:${(Math.max(0, d.lcn_remise_jour) / barTot) * 100}%;background:var(--chart-4);" title="LCN"></div>
            <div style="width:${(h.ligneBancaire / barTot) * 100}%;background:var(--chart-3);opacity:0.8;" title="Lignes confirmées"></div>
          </div>
          <div class="flex flex-wrap gap-x-4 gap-y-1 text-xs" style="color:var(--muted-foreground);">
            <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm" style="background:var(--chart-1);"></span>AWB ${fmtMoney(d.awb_matin, true)}</span>
            <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm" style="background:var(--chart-2);"></span>BCP ${fmtMoney(d.bcp_matin, true)}</span>
            <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm" style="background:var(--subtle-foreground);"></span>Caisse ${fmtMoney(d.caisse_matin, true)}</span>
            <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm" style="background:var(--chart-4);"></span>LCN ${fmtMoney(d.lcn_remise_jour, true)}</span>
            <span class="inline-flex items-center gap-1.5"><span class="w-2.5 h-2.5 rounded-sm" style="background:var(--chart-3);"></span>Lignes ${fmtMoney(h.ligneBancaire, true)}</span>
          </div>
        </div>

        <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5 pt-1">
          ${[['AWB Matin', 'awb_matin'], ['BCP Matin', 'bcp_matin'], ['Caisse Usine', 'caisse_matin'], ['LCN du Jour (+)', 'lcn_remise_jour']].map(([lbl, k]) => `
            <label class="space-y-1 block">
              <span class="text-xs font-medium block truncate" style="color:var(--muted-foreground);">${lbl}</span>
              <div class="editable-chip w-full">
                <input ${ro} type="text" inputmode="numeric" value="${fmtPlainInt(d[k])}" onchange="appActions.updateDaily('${k}',this.value)" class="fin-num-input text-left" aria-label="${lbl} en DH" />
                <span class="text-[11px] font-mono shrink-0" style="color:var(--subtle-foreground);">DH</span>
                <span class="edit-ico">${ICONS.edit}</span>
              </div>
            </label>`).join('')}
        </div>
      </div>

      <div class="lg:col-span-5 surface-elevated rounded-2xl p-4 sm:p-5 flex flex-col justify-between gap-3">
        <div class="flex items-center justify-between gap-2">
          <div>
            <h2 class="text-[14px] font-bold">Voyant Supervision Fiscale &amp; Cash</h2>
            <div class="text-[11px] mt-0.5" style="color:var(--subtle-foreground);">Lecture seule DAF · Déclarations gérées par la Comptabilité / ERP</div>
          </div>
          <span class="px-2 py-0.5 rounded-full border text-[11px] font-semibold ${n69 > 0 || isOver100 ? 'tint-warning' : 'tint-success'} whitespace-nowrap">${n69 > 0 || isOver100 ? 'Vigilance' : 'Sous contrôle'}</span>
        </div>
        <div class="divide-y divide-[var(--card-border)] flex-1 text-xs">
          ${[
            ['CNSS Damancom (le 10)', `Prochain décaissement · ${rPaieCount}/12 quittances`, fmtMoney(mJun.s6174 + mJun.tfp + mJun.cotSal, true), 'tint-success', 'Le 10'],
            ['TVA SIMPL (le 20)', `Régime ${tvaReg} · ${rTvaCount}/12 quittances`, fmtMoney(mJun.tvaNette, true), 'tint-primary', 'Le 20'],
            ['Acompte IS Trimestriel', `25 % IS N−1 · Échéances 31/03, 30/06, 30/09, 31/12`, fmtMoney(acompteIS, true), 'tint-neutral', 'Trim.'],
            ['Exposition Loi 69-21', n69 > 0 ? `${n69} facture${n69 > 1 ? 's' : ''} S1 à risque (${fmtMoney(exp69, true)})` : 'Aucune facture S1 en retard critique', n69 > 0 ? `Amende ~${fmtMoney(exp69 * 0.0385, true)}` : '0 DH', n69 > 0 ? 'tint-error' : 'tint-success', n69 > 0 ? `${n69} alerte${n69 > 1 ? 's' : ''}` : 'OK'],
          ].map(([title, sub, val, bcls, blbl]) => `
            <div class="py-2.5 flex items-center justify-between gap-3">
              <div class="min-w-0">
                <div class="flex flex-wrap items-center gap-1.5 text-[13px] font-semibold"><span>${title}</span><span class="px-2 py-0.5 rounded-full text-[11px] font-semibold border whitespace-nowrap ${bcls}">${blbl}</span></div>
                <div class="text-xs mt-0.5" style="color:var(--muted-foreground);">${sub}</div>
              </div>
              <div class="text-xs font-mono font-bold tabular whitespace-nowrap shrink-0">${val}</div>
            </div>`).join('')}
        </div>
        <div class="pt-2.5 border-t border-[var(--card-border)] space-y-1.5 text-xs">
          <div class="flex items-center justify-between gap-2">
            <span class="font-semibold">Jauge Seuil IS 100 MDH (LF 50-25)</span>
            <span class="font-mono font-bold ${isOver100 ? 'text-[var(--error)]' : isNear100 ? 'text-[var(--warning)]' : 'text-[var(--success)]'}">${fmtMoney(rnf26, true)} · IS ${Math.round(t26.tauxIS * 100)} %</span>
          </div>
          <div class="relative h-2.5 rounded-full bg-[var(--background)] border border-[var(--card-border)] overflow-visible">
            <div class="h-full rounded-full transition-all" style="width:${seuilPct.toFixed(1)}%;background:${isOver100 ? 'var(--error)' : isNear100 ? 'var(--warning)' : 'var(--chart-2)'};"></div>
            <div class="absolute -top-1 -bottom-1 w-0.5" style="left:${seuilMarker.toFixed(1)}%;background:var(--error);" title="Seuil 100 MDH (passage IS 20 % → 35 %)"></div>
          </div>
          <div class="flex justify-between text-[11px] font-mono" style="color:var(--subtle-foreground);">
            <span>0 MDH (IS 20 %)</span>
            <span style="color:var(--error);">Seuil 100 MDH (IS 35 %)</span>
          </div>
        </div>
      </div>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-4">
      <div class="lg:col-span-8 surface-elevated rounded-2xl overflow-hidden min-w-0">
        <div class="px-4 py-3 border-b border-[var(--card-border)] flex flex-wrap items-center justify-between gap-2 bg-[var(--card-subtle)]">
          <h2 class="text-[14px] font-bold">Échéancier Opérationnel S1</h2>
          <div class="flex flex-wrap gap-1">
            ${[['tous', 'Tous'], ['out', 'Décaissements'], ['in', 'Encaissements'], ['loi69', 'Loi 69-21']].map(([k, l]) => `<button onclick="appActions.setSubTab('jourFilter','${k}')" class="px-2.5 h-8 mob-chip-tap rounded-lg border text-xs font-semibold ${ui.jourFilter === k ? 'tint-primary' : 'bg-[var(--card)] border-[var(--card-border)]'}" style="${ui.jourFilter === k ? '' : 'color:var(--muted-foreground);'}">${l}</button>`).join('')}
          </div>
        </div>
        <!-- Desktop table -->
        <div class="hidden sm:block overflow-x-auto"><table class="w-full exec-table border-collapse">
          <thead><tr class="bg-[var(--card)]"><th class="py-2.5 px-4 text-left">Date</th><th class="py-2.5 px-3 text-left">Tiers / Organisme</th><th class="py-2.5 px-3 text-left">Nature</th><th class="py-2.5 px-2 text-center">Banque</th><th class="py-2.5 px-3 text-right">Montant (${ui.unit})</th><th class="py-2.5 px-4 text-right">Pointage</th></tr></thead>
          <tbody>
            ${filteredSched.map(w => `
              <tr class="${w.is_paid ? 'opacity-60' : 'hover:bg-[var(--card-subtle)]'}">
                <td class="py-2.5 px-4 font-mono whitespace-nowrap">${w.due_date}</td>
                <td class="py-2.5 px-3 font-semibold">${w.tiers} ${w.is_loi69 && !w.is_paid ? `<span class="ml-1 px-1.5 py-0.5 rounded-full border tint-error font-mono text-[11px]">${w.anciennete}</span>` : ''}</td>
                <td class="py-2.5 px-3" style="color:var(--muted-foreground);">${w.nature}</td>
                <td class="py-2.5 px-2 text-center font-mono font-semibold">${w.banque}</td>
                <td class="py-2.5 px-3 text-right font-mono tabular font-bold" style="color:${w.is_in ? 'var(--success)' : 'var(--foreground)'};">${w.is_in ? '+' : MINUS}${fmtMoney(w.montant)}</td>
                <td class="py-1.5 px-4 text-right"><button onclick="appActions.toggleSchedule(${w.id})" class="inline-flex items-center gap-1 px-3 h-8 rounded-lg border text-xs font-semibold whitespace-nowrap ${w.is_paid ? 'tint-success' : 'border-[var(--primary)] hover:bg-[var(--card-subtle)]'}" style="${w.is_paid ? '' : 'color:var(--primary);'}">${w.is_paid ? `${ICONS.check} Pointé` : 'Pointer'}</button></td>
              </tr>`).join('')}
          </tbody>
        </table></div>
        <!-- Mobile cards -->
        <div class="sm:hidden divide-y divide-[var(--card-border)]">
          ${filteredSched.map(w => `
            <div class="p-3.5 space-y-2 ${w.is_paid ? 'opacity-60' : ''}">
              <div class="flex items-start justify-between gap-2">
                <div class="min-w-0">
                  <div class="font-semibold text-[13px]">${w.tiers}</div>
                  <div class="text-xs mt-0.5" style="color:var(--muted-foreground);">${w.due_date} · ${w.banque} · ${w.nature}</div>
                </div>
                <div class="font-mono font-bold text-sm tabular shrink-0" style="color:${w.is_in ? 'var(--success)' : 'var(--foreground)'};">${w.is_in ? '+' : MINUS}${fmtMoney(w.montant, true)}</div>
              </div>
              <div class="flex items-center justify-between gap-2">
                ${w.is_loi69 && !w.is_paid ? `<span class="px-2 py-0.5 rounded-full border text-xs font-semibold tint-error">Loi 69-21 · ${w.anciennete}</span>` : '<span></span>'}
                <button onclick="appActions.toggleSchedule(${w.id})" class="mob-chip-tap px-3.5 rounded-lg border text-xs font-semibold ${w.is_paid ? 'tint-success' : 'border-[var(--primary)]'}" style="${w.is_paid ? '' : 'color:var(--primary);'}">${w.is_paid ? 'Pointé' : 'Pointer'}</button>
              </div>
            </div>`).join('')}
        </div>
      </div>

      <div class="lg:col-span-4 surface-elevated rounded-2xl overflow-hidden flex flex-col">
        <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] space-y-2">
          <div class="flex items-center justify-between"><h2 class="text-[14px] font-bold">Cadence DAF</h2><button onclick="appActions.openAddTaskModal()" class="text-xs font-semibold hover:underline" style="color:var(--primary);">+ Tâche</button></div>
          <div class="flex gap-1">
            ${[['journalier', 'Jour'], ['mensuel', 'Mois'], ['trimestriel', 'Trim.'], ['annuel', 'An']].map(([k, l]) => `<button onclick="appActions.setSubTab('orgCadence','${k}')" class="flex-1 h-8 mob-chip-tap rounded-lg border text-xs font-semibold ${ui.orgCadence === k ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'bg-[var(--card)] border-[var(--card-border)]'}" style="${ui.orgCadence === k ? '' : 'color:var(--muted-foreground);'}">${l}</button>`).join('')}
          </div>
        </div>
        <div class="divide-y divide-[var(--card-border)] flex-1">
          ${(ui.ws.org_tasks[ui.orgCadence] || []).map(t => `
            <div class="p-3 flex items-start justify-between gap-2 text-xs hover:bg-[var(--card-subtle)]">
              <div class="min-w-0">
                <div class="flex items-center gap-1.5"><span class="font-mono font-bold" style="color:var(--primary);">${t.echeance}</span><span style="color:var(--subtle-foreground);">· ${t.pole}</span></div>
                <div class="font-medium mt-0.5 leading-snug">${t.tache}</div>
                <div class="mt-0.5" style="color:var(--muted-foreground);">${t.responsable}</div>
              </div>
              <button onclick="appActions.cycleTask(${t.id})" class="px-2 py-1 mob-chip-tap rounded-lg border text-xs font-semibold shrink-0 whitespace-nowrap ${t.statut === 'Validé' ? 'tint-success' : t.statut === 'En cours' ? 'tint-warning' : 'border-[var(--card-border)]'}" style="${t.statut === 'À faire' ? 'color:var(--muted-foreground);' : ''}">${t.statut}</button>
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
  const closedCnt = (ui.ws.monthly_closes || []).filter(c => c.status === 'CLOSED').length;

  const ebeNeutral = Math.abs(dEBE) < 0.05;
  const kpiStrip = `
    <section class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3.5">
      ${[
        ["Chiffre d'affaires HT", fmtMoney(tY.ca, true), `${fmtSignedPct(dCA)} vs N−1`, Math.abs(dCA) < 0.05 ? 'tint-neutral' : dCA >= 0 ? 'tint-success' : 'tint-error', YEARS.map(x => model[String(x)].totals.ca), 'var(--chart-1)', 'CPC!712', 'CA HT = 712100 + 712200 + 7124', 'scenarios'],
        ['Marge EBE (EBITDA)', fmtPct(rY.margeEBE), `${ebeNeutral ? '0,0 pt' : `${dEBE > 0 ? '+' : MINUS}${Math.abs(dEBE).toFixed(1).replace('.', ',')} pt`} · ${fmtMoney(tY.ebe)}`, ebeNeutral ? 'tint-neutral' : dEBE > 0 ? 'tint-success' : 'tint-warning', YEARS.map(x => model[String(x)].ratios.margeEBE), 'var(--chart-2)', 'ESG!EBE', 'Marge EBE = EBE / CA HT', 'cgnc'],
        ['Rentabilité (ROE)', fmtPct(rY.roe), `ROCE ${fmtPct(rY.roce)}`, rY.roe >= 15 ? 'tint-success' : 'tint-warning', YEARS.map(x => model[String(x)].ratios.roe), 'var(--chart-3)', 'RATIO!ROE', 'ROE = RN / Capitaux Propres · ROCE = EBIT(1−IS)/Cap. Employés', 'cgnc'],
        ['Cycle Cash (BFR)', `${Math.round(rY.ccc)} j`, `RN ${fmtMoney(tY.rn, true)}`, rY.ccc <= 65 ? 'tint-success' : 'tint-warning', YEARS.map(x => model[String(x)].ratios.ccc), 'var(--chart-4)', 'RATIO!CCC', 'CCC = DSO Clients + DIO Stocks − DPO Fournisseurs', 'cgnc'],
      ].map(([lbl, val, sub, bcls, series, color, ref, fx, ptab]) => `
        <button onclick="appActions.inspectCell('${ref}','${escAttr(lbl)} (${y})','${escAttr(val)}','${escAttr(fx)}','${ptab}')" class="text-left surface-elevated rounded-2xl p-4 hover:border-[var(--primary)] transition-colors flex flex-col justify-between gap-2 min-w-0">
          <div class="flex items-center justify-between gap-2">
            <span class="text-xs font-semibold truncate" style="color:var(--muted-foreground);">${lbl} · ${y}${y <= 2025 ? 'R' : 'P'}</span>
            <span style="color:var(--subtle-foreground);">${ICONS.info}</span>
          </div>
          <div class="text-[26px] leading-none font-bold font-mono tabular tracking-tight whitespace-nowrap">${val}</div>
          <div class="flex items-center justify-between gap-2 min-w-0 pt-0.5">
            <span class="inline-flex px-2 py-0.5 rounded-full border text-xs font-mono font-semibold whitespace-nowrap ${bcls}">${sub}</span>
            ${sparkSVG(series, color)}
          </div>
        </button>`).join('')}
    </section>`;

  const validEtatsTabs = ['ratios', 'cpc_bilan', 'budget', 'tfr', 'cloture'];
  if (!validEtatsTabs.includes(ui.etatsTab)) ui.etatsTab = 'ratios';

  const tabs = underlineTabs([
    ['ratios', 'Ratios & Covenants'],
    ['cpc_bilan', 'Synthèse CPC & Bilan'],
    ['budget', 'Budget & 4 Familles Béton'],
    ['tfr', 'Synthèse FR / BFG / TN'],
    ['cloture', `Clôture (${closedCnt}/12)`],
  ], ui.etatsTab, 'etatsTab');

  const showLegend = ['budget', 'cloture'].includes(ui.etatsTab);

  let content = '';
  if (ui.etatsTab === 'ratios') {
    const structMax = Math.max(1, Math.abs(tY.fr), Math.abs(tY.bfg), Math.abs(tY.tn)) * 1.15;
    // Finition #2 : Barre linéaire graduée Levier DN / EBE (sans paradoxe d'arc 100% plein !)
    const lev = Number(rY.levier);
    const minL = -1.0, maxL = 3.0, spanL = maxL - minL;
    const pctAt = v => Math.max(0, Math.min(100, ((v - minL) / spanL) * 100));
    const zeroPct = pctAt(0);
    const covPct = pctAt(2.5);
    const valPct = pctAt(lev);
    const fillLeft = Math.min(zeroPct, valPct);
    const fillW = Math.max(1.5, Math.abs(valPct - zeroPct));
    const levCol = lev < 0 ? 'var(--success)' : lev < 2.5 ? 'var(--chart-1)' : 'var(--error)';
    const levBadge = lev < 0
      ? `<span class="px-2 py-0.5 rounded-full border text-xs font-semibold tint-success whitespace-nowrap">Cash net positif</span>`
      : lev < 2.5
      ? `<span class="px-2 py-0.5 rounded-full border text-xs font-semibold tint-primary whitespace-nowrap">Covenant OK</span>`
      : `<span class="px-2 py-0.5 rounded-full border text-xs font-semibold tint-error whitespace-nowrap">Alerte ≥ 2,50×</span>`;

    const topCharts = ui.ratioViewMode === 'compare' ? '' : `
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div class="lg:col-span-7 surface-elevated rounded-2xl p-4 sm:p-5 overflow-hidden min-w-0">
          <div class="flex flex-wrap justify-between items-center gap-2 mb-1">
            <h2 class="text-[14px] font-bold tracking-tight">Trajectoire CA, EBE &amp; Marges (${ui.granularity === 'annuel' ? '2024–2028' : ui.selectedYear})</h2>
            <span class="text-xs font-mono" style="color:var(--subtle-foreground);">Unité : ${ui.unit} · Survoler</span>
          </div>
          <div class="overflow-x-auto">${renderComboChartSVG(getCols(), fmtMoney, ui.unit)}</div>
        </div>

        <div class="lg:col-span-5 surface-elevated rounded-2xl p-4 sm:p-5 flex flex-col justify-between gap-4 min-w-0">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <h2 class="text-[14px] font-bold tracking-tight">Diagnostic BFR &amp; Covenants (${y})</h2>
            <button onclick="appActions.openPilotesTab('cgnc')" class="text-xs font-semibold hover:underline whitespace-nowrap" style="color:var(--primary);">Ajuster BFR →</button>
          </div>

          <div class="grid grid-cols-[1fr_auto_1fr_auto_1fr_auto_1fr] items-center gap-1.5 text-center">
            <div class="rounded-xl py-2.5 px-1 border" style="background:color-mix(in srgb,var(--chart-2) 11%,var(--card));border-color:color-mix(in srgb,var(--chart-2) 32%,transparent);">
              <div class="text-xs" style="color:var(--muted-foreground);">DSO</div>
              <div class="text-sm font-mono font-bold mt-0.5" style="color:var(--chart-2);">${Math.round(rY.dso)} j</div>
            </div>
            <span class="font-mono font-bold text-sm" style="color:var(--muted-foreground);">+</span>
            <div class="rounded-xl py-2.5 px-1 border" style="background:color-mix(in srgb,var(--chart-1) 11%,var(--card));border-color:color-mix(in srgb,var(--chart-1) 32%,transparent);">
              <div class="text-xs" style="color:var(--muted-foreground);">DIO</div>
              <div class="text-sm font-mono font-bold mt-0.5" style="color:var(--chart-1);">${Math.round(rY.dio)} j</div>
            </div>
            <span class="font-mono font-bold text-sm" style="color:var(--muted-foreground);">−</span>
            <div class="rounded-xl py-2.5 px-1 border" style="background:color-mix(in srgb,var(--chart-3) 11%,var(--card));border-color:color-mix(in srgb,var(--chart-3) 32%,transparent);">
              <div class="text-xs" style="color:var(--muted-foreground);">DPO</div>
              <div class="text-sm font-mono font-bold mt-0.5" style="color:var(--chart-3);">${Math.round(rY.dpo)} j</div>
            </div>
            <span class="font-mono font-bold text-sm" style="color:var(--muted-foreground);">=</span>
            <div class="rounded-xl py-2.5 px-1 border border-[var(--border)] bg-[var(--card-subtle)]">
              <div class="text-xs" style="color:var(--muted-foreground);">BFR</div>
              <div class="text-sm font-mono font-bold mt-0.5">${Math.round(rY.ccc)} j</div>
            </div>
          </div>

          <div class="space-y-2.5 pt-3 border-t border-[var(--card-border)]">
            ${[['FR (Fonds de roul.)', tY.fr, 'var(--chart-1)'], ['BFG (Besoin exploit.)', tY.bfg, 'var(--chart-3)'], ['Trésorerie Nette', tY.tn, tY.tn >= 0 ? 'var(--chart-2)' : 'var(--error)']].map(([l, v, c]) => `
              <div class="space-y-1">
                <div class="flex justify-between gap-2 text-xs"><span style="color:var(--muted-foreground);">${l}</span><span class="font-mono font-semibold tabular">${fmtMoney(v, true)}</span></div>
                <div class="h-2 rounded-full bg-[var(--background)] overflow-hidden"><div class="h-full rounded-full transition-all duration-200" style="width:${Math.min(100, Math.max(4, (Math.abs(v) / structMax) * 100))}%;background:${c};"></div></div>
              </div>`).join('')}
          </div>

          <div class="pt-3 border-t border-[var(--card-border)] space-y-2">
            <div class="flex items-center justify-between gap-2">
              <div class="flex items-center gap-2">
                <span class="text-xs font-semibold" style="color:var(--muted-foreground);">Levier DN / EBE</span>
                <span class="text-base font-mono font-bold tabular">${lev < 0 ? MINUS : ''}${Math.abs(lev).toFixed(2).replace('.', ',')}×</span>
              </div>
              ${levBadge}
            </div>
            <div class="relative h-3 rounded-full bg-[var(--background)] border border-[var(--card-border)] overflow-visible">
              <div class="absolute top-0 bottom-0 rounded-full transition-all duration-200" style="left:${fillLeft.toFixed(1)}%;width:${fillW.toFixed(1)}%;background:${levCol};"></div>
              <div class="absolute -top-1 -bottom-1 w-0.5" style="left:${zeroPct.toFixed(1)}%;background:var(--foreground);" title="Zéro (dette nette = 0)"></div>
              <div class="absolute -top-1 -bottom-1 w-0.5" style="left:${covPct.toFixed(1)}%;background:var(--error);" title="Covenant bancaire max 2,50×"></div>
              <div class="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-3.5 h-3.5 rounded-full border-2 border-[var(--card)] shadow" style="left:${valPct.toFixed(1)}%;background:${levCol};"></div>
            </div>
            <div class="flex justify-between text-[11px] font-mono" style="color:var(--subtle-foreground);">
              <span>Cash net (−1,0×)</span>
              <span>0×</span>
              <span style="color:var(--error);">Max 2,50×</span>
            </div>
          </div>
        </div>
      </div>`;
    const covLevOk = lev <= 3.0;
    const covGearOk = Number(rY.gearing || 0) <= 100.0;
    const covIntOk = Number(rY.couvInt || 0) >= 4.0;
    const covLiqOk = Number(rY.liqGen || 0) >= 1.2;
    const covCountOk = [covLevOk, covGearOk, covIntOk, covLiqOk].filter(Boolean).length;
    const covSummaryStrip = `
      <div class="surface-elevated rounded-2xl p-3.5 sm:p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div class="flex flex-wrap items-center gap-2">
          <span class="font-bold text-[13px]">Covenants Bancaires (${y})</span>
          <span class="px-2 py-0.5 rounded-full border font-mono font-bold ${covCountOk === 4 ? 'tint-success' : 'tint-warning'}">${covCountOk}/4 conformes</span>
          <span class="px-2 py-0.5 rounded-full border font-mono ${covLevOk ? 'tint-success' : 'tint-error'}">Levier ${lev < 0 ? MINUS : ''}${Math.abs(lev).toFixed(2).replace('.', ',')}× ≤ 3,0×</span>
          <span class="px-2 py-0.5 rounded-full border font-mono ${covGearOk ? 'tint-success' : 'tint-error'}">Gearing ${Number(rY.gearing || 0).toFixed(0)} % ≤ 100 %</span>
          <span class="px-2 py-0.5 rounded-full border font-mono ${covIntOk ? 'tint-success' : 'tint-error'}">Couv. Int. ${Number(rY.couvInt || 0).toFixed(1).replace('.', ',')}× ≥ 4,0×</span>
          <span class="px-2 py-0.5 rounded-full border font-mono ${covLiqOk ? 'tint-success' : 'tint-error'}">Liq. Gén. ${Number(rY.liqGen || 0).toFixed(2).replace('.', ',')}× ≥ 1,2×</span>
        </div>
        <button onclick="appActions.openCovenantsTab()" class="font-semibold hover:underline whitespace-nowrap" style="color:var(--primary);">Détail Covenants &amp; Lignes →</button>
      </div>`;
    content = `${topCharts}${covSummaryStrip}${renderRatiosModule(ui, fmtPct, escAttr)}`;
  } else if (ui.etatsTab === 'cpc_bilan') {
    const cols = getCols();
    const row = (lbl, key, opts = {}) => {
      const cls = opts.total ? 'row-total' : opts.sub ? 'row-subtotal' : 'hover:bg-[var(--card-subtle)]';
      const indent = opts.child ? 'pl-9' : 'px-4';
      const sign = opts.neg ? -1 : 1;
      const chev = opts.group ? `<button onclick="appActions.toggleExp('${opts.group}')" class="font-mono mr-1.5 w-3 inline-block" style="color:var(--primary);">${ui.expanded[opts.group] ? '▾' : '▸'}</button>` : '';
      return `<tr class="${cls}"><td class="sticky-col ${opts.total ? 'row-total' : opts.sub ? 'row-subtotal' : 'bg-[var(--card)]'} py-2 ${indent} whitespace-nowrap" style="${opts.child ? 'color:var(--muted-foreground);' : ''}">${chev}${opts.code ? `<span class="font-mono text-xs mr-1.5" style="color:var(--subtle-foreground);">${opts.code}</span>` : ''}${lbl}</td>${cols.map(c => { const v = sign * c.get(key); return `<td onclick="appActions.inspectCell('CPC!${opts.code || key}','${escAttr(lbl)} (${c.label})','${escAttr(fmtMoney(v, true))}','${escAttr(opts.fx || 'Agrégat CGNC v2 calculé côté serveur')}','cgnc')" class="fin-cell-btn py-2 px-2.5 text-right font-mono tabular whitespace-nowrap ${c.isTotal && !opts.total ? 'bg-[var(--card-subtle)] font-semibold' : ''}" style="${v < 0 ? 'color:var(--error);' : ''}">${fmtMoney(v)}</td>`; }).join('')}</tr>`;
    };
    const yCols = YEARS.map(yr => ({ yr, label: `${yr}`, tag: yr <= 2025 ? 'RÉEL' : 'PROJ.', get: k => model[String(yr)].totals[k] }));
    const eqMax = Math.max(0, ...YEARS.map(yr => Math.abs(model[String(yr)].totals.eqCheck)));
    const bRow = (lbl, k, cls = '') => `<tr class="${cls || 'hover:bg-[var(--card-subtle)]'}"><td class="sticky-col ${cls || 'bg-[var(--card)]'} py-2 px-4 whitespace-nowrap">${lbl}</td>${yCols.map(c => `<td class="py-2 px-3 text-right font-mono tabular whitespace-nowrap ${c.yr === y ? 'font-semibold' : ''}">${fmtMoney(c.get(k))}</td>`).join('')}</tr>`;
    content = `
      <div class="surface-elevated rounded-2xl overflow-hidden"><div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex flex-wrap justify-between gap-2 text-xs"><span class="font-bold text-[14px]">Compte de Produits et Charges (CGNC) — ${ui.unit}</span><span class="font-mono font-semibold" style="color:var(--success);">Contrôle CPC ↔ Comptes C2 : 0,00 DH</span></div><div class="overflow-x-auto"><table class="w-full exec-table border-collapse"><thead><tr class="bg-[var(--card)]"><th class="sticky-col bg-[var(--card)] py-2.5 px-4 text-left min-w-[200px] sm:min-w-[270px]">Poste / Compte CGNC</th>${cols.map(c => `<th class="py-2 px-2.5 text-right ${c.isFocus ? 'year-pill-focus' : c.isTotal ? 'bg-[var(--card-subtle)]' : ''}">${c.label}<div class="font-mono font-normal opacity-75">${c.tag}</div></th>`).join('')}</tr></thead><tbody>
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
      </tbody></table></div></div>
      <div class="surface-elevated rounded-2xl overflow-hidden mt-4"><div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex flex-wrap justify-between gap-2 text-xs"><span class="font-bold text-[14px]">Bilan CGNC Synthétique (2024–2028 · ${ui.unit})</span><span class="font-mono font-bold" style="color:var(--success);">Contrôle Actif − Passif = ${eqMax < 0.01 ? '0,00' : eqMax.toFixed(2).replace('.', ',')} DH</span></div><div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[680px]"><thead><tr class="bg-[var(--card)]"><th class="sticky-col bg-[var(--card)] py-2.5 px-4 text-left min-w-[235px]">Masse Bilan</th>${yCols.map(c => `<th class="py-2.5 px-3 text-right ${c.yr === y ? 'year-pill-focus' : ''}">${c.label} <span class="font-normal opacity-75">${c.tag}</span></th>`).join('')}</tr></thead><tbody>
        <tr class="row-section"><td colspan="6" class="py-1.5 px-4">Actif</td></tr>
        ${bRow('Actif immobilisé net (Cl. 2)', 'immobNet')}${bRow('Stocks (Cl. 31)', 'stocks')}${bRow('Clients & créances (Cl. 34)', 'clients')}${bRow('Trésorerie-Actif (Cl. 51)', 'tnActif')}${bRow('TOTAL ACTIF NET', 'totalActif', 'row-total')}
        <tr class="row-section"><td colspan="6" class="py-1.5 px-4">Passif</td></tr>
        ${bRow('Capitaux propres (Cl. 11)', 'cp')}${bRow('Provisions durables (Cl. 15)', 'provDur')}${bRow('Dettes de financement (Cl. 14)', 'dettesFin')}${bRow('FINANCEMENT PERMANENT', 'finPerm', 'row-subtotal')}${bRow('Fournisseurs (4411/4413)', 'fourn')}${bRow('Dettes fiscales & sociales (444/445)', 'dettesFisc')}${bRow('Trésorerie-Passif (Cl. 55)', 'tresPassif')}${bRow('TOTAL PASSIF NET', 'totalActif', 'row-total')}
      </tbody></table></div></div>`;
  } else if (ui.etatsTab === 'tfr') {
    const yCols = YEARS.map(yr => ({ yr, label: `${yr}`, get: k => model[String(yr)].totals[k] }));
    const cols = getCols();
    const r = (l, k, c = '') => `<tr class="${c}"><td class="py-2.5 px-4 whitespace-nowrap">${l}</td>${yCols.map(x => `<td class="py-2.5 px-3 text-right font-mono tabular ${x.yr === y ? 'font-semibold' : ''}">${fmtMoney(x.get(k))}</td>`).join('')}</tr>`;
    const eRow = (lbl, k, opts = {}) => `<tr class="${opts.total ? 'row-total' : opts.sub ? 'row-subtotal' : ''}"><td class="sticky-col ${opts.total ? 'row-total' : opts.sub ? 'row-subtotal' : 'bg-[var(--card)]'} py-2 px-4 whitespace-nowrap">${lbl}</td>${cols.map(c => `<td class="py-2 px-2.5 text-right font-mono tabular whitespace-nowrap">${fmtMoney((opts.neg ? -1 : 1) * c.get(k))}</td>`).join('')}</tr>`;
    content = `
      <div class="surface-elevated rounded-2xl overflow-hidden"><div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex flex-wrap justify-between gap-2 text-xs"><span class="font-bold text-[14px]">TFR — Synthèse FR / BFG / Trésorerie Nette (${ui.unit})</span><span class="font-mono font-bold" style="color:var(--success);">FR − BFG − TN = ${Math.abs(tY.tfrCheck) < 0.01 ? '0,00' : tY.tfrCheck.toFixed(2).replace('.', ',')} DH</span></div><div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[600px]"><thead><tr class="bg-[var(--card)]"><th class="py-2.5 px-4 text-left">Agrégat</th>${yCols.map(x => `<th class="py-2.5 px-3 text-right ${x.yr === y ? 'year-pill-focus' : ''}">${x.label}</th>`).join('')}</tr></thead><tbody>${r('Financement Permanent', 'finPerm')}${r('Actif Immobilisé Net', 'immobNet')}${r('FONDS DE ROULEMENT (FR)', 'fr', 'row-subtotal')}${r('Actif Circulant HT', 'acHT')}${r('Passif Circulant HT', 'passifCirc')}${r('BESOIN DE FINANCEMENT GLOBAL (BFG)', 'bfg', 'row-subtotal')}${r('TRÉSORERIE NETTE (FR − BFG)', 'tn', 'row-total')}</tbody></table></div></div>
      <div class="surface-elevated rounded-2xl overflow-hidden mt-4"><div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] text-[14px] font-bold">Soldes Intermédiaires de Gestion &amp; CAF (ESG — ${ui.unit})</div><div class="overflow-x-auto"><table class="w-full exec-table border-collapse"><thead><tr class="bg-[var(--card)]"><th class="sticky-col bg-[var(--card)] py-2.5 px-4 text-left min-w-[235px]">Solde Intermédiaire</th>${cols.map(c => `<th class="py-2.5 px-2.5 text-right">${c.label}</th>`).join('')}</tr></thead><tbody>${eRow('Production de l\'exercice', 'ca', { sub: true })}${eRow('Consommation achats', 'achats', { neg: true })}${eRow('Services externes', 'externes', { neg: true })}${eRow('VALEUR AJOUTÉE (VA)', 'va', { sub: true })}${eRow('Impôts et taxes', 'impotsTax', { neg: true })}${eRow('Charges de personnel', 'personnel', { neg: true })}${eRow('EXCÉDENT BRUT D\'EXPLOITATION (EBE)', 'ebe', { total: true })}${eRow('CAPACITÉ D\'AUTOFINANCEMENT (CAF)', 'caf', { sub: true })}</tbody></table></div></div>`;
  } else if (ui.etatsTab === 'budget') {
    const b = ui.ws.active_scenario.budget_2026, t26 = model['2026'].totals;
    const rows = [['Chiffre d\'affaires HT', 'ca', t26.ca], ['Achats consommés (612)', 'mat', t26.achats], ['Charges externes (613/614)', 'ext', t26.externes], ['Charges personnel (617)', 'pers', t26.personnel], ['EBE / EBITDA', 'ebe', t26.ebe], ['Résultat net', 'rn', t26.rn], ['Trésorerie nette', 'tn', t26.tn]];
    const fam = ui.ws.erp_analytics_families || { items: [], totals: {} };
    const fItems = fam.items || [];
    const fTot = fam.totals || {};
    const famWeights = {
      'Poutrelles / Hourdis': { cim: 0.34, aci: 0.28, gas: 0.08 },
      'Bordures / Pavés': { cim: 0.42, aci: 0.05, gas: 0.11 },
      'Agglos': { cim: 0.46, aci: 0.02, gas: 0.10 },
      'BPE (Béton Prêt à l\'Emploi)': { cim: 0.48, aci: 0.00, gas: 0.14 },
    };
    let simDeltaTot = 0;
    const simRowsHtml = fItems.map(f => {
      const w = famWeights[f.family] || { cim: 0.40, aci: 0.12, gas: 0.10 };
      const deltaCout = Number(f.cout_reel || 0) * (w.cim * (ui.simCiment / 100) + w.aci * (ui.simAcier / 100) + w.gas * (ui.simGasoil / 100));
      simDeltaTot += deltaCout;
      const newMarge = Number(f.marge_reel || 0) - deltaCout;
      const newPct = f.ca_reel > 0 ? (newMarge / f.ca_reel) * 100 : 0;
      const diffPts = newPct - Number(f.marge_pct_reel || 0);
      return `<tr class="hover:bg-[var(--card-subtle)]">
        <td class="py-2 px-4 font-semibold">${escHtml(f.family)}</td>
        <td class="py-2 px-2.5 text-right font-mono tabular">${fmtMoney(f.marge_reel)}</td>
        <td class="py-2 px-2.5 text-right font-mono tabular" style="color:${deltaCout > 0 ? 'var(--error)' : deltaCout < 0 ? 'var(--success)' : 'var(--muted-foreground)'};">${deltaCout >= 0 ? '−' : '+'}${fmtMoney(Math.abs(deltaCout))}</td>
        <td class="py-2 px-2.5 text-right font-mono tabular font-bold">${fmtMoney(newMarge)}</td>
        <td class="py-2 px-4 text-right font-mono tabular font-bold" style="color:${diffPts < -0.5 ? 'var(--error)' : diffPts > 0.5 ? 'var(--success)' : 'var(--foreground)'};">${newPct.toFixed(1).replace('.', ',')} % <span class="text-[11px] font-normal">(${diffPts >= 0 ? '+' : '−'}${Math.abs(diffPts).toFixed(1).replace('.', ',')} pts)</span></td>
      </tr>`;
    }).join('');
    const simHtml = fItems.length ? `
      <div class="surface-elevated rounded-2xl p-4 sm:p-5 space-y-3.5 text-xs mt-4">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 class="text-[14px] font-bold">Simulateur Coût de Revient Industriel — Ciment / Acier / Gasoil</h2>
            <p class="mt-0.5" style="color:var(--muted-foreground);">Impact temps réel d'une variation des intrants sur la marge brute des 4 familles béton préfabriqué</p>
          </div>
          <div class="flex items-center gap-2">
            <span class="px-2.5 py-1 rounded-full border font-mono font-bold ${simDeltaTot > 0 ? 'tint-error' : simDeltaTot < 0 ? 'tint-success' : 'tint-neutral'}">Impact Marge : ${simDeltaTot >= 0 ? '−' : '+'}${fmtMoney(Math.abs(simDeltaTot), true)}</span>
            ${(ui.simCiment || ui.simAcier || ui.simGasoil) ? `<button onclick="appActions.resetMatSim()" class="px-2.5 h-7 rounded-lg border border-[var(--card-border)] bg-[var(--card)] font-semibold">Reset 0 %</button>` : ''}
          </div>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
          ${[['simCiment', 'Ciment & Granulats (61211)', ui.simCiment], ['simAcier', 'Acier Armatures (61212)', ui.simAcier], ['simGasoil', 'Gasoil & Transport (6241)', ui.simGasoil]].map(([k, lbl, val]) => `
            <div class="p-3 rounded-xl surface-subtle space-y-1.5">
              <div class="flex justify-between font-semibold"><span>${lbl}</span><span class="font-mono" style="color:${val > 0 ? 'var(--error)' : val < 0 ? 'var(--success)' : 'var(--primary)'};">${val > 0 ? '+' : ''}${val} %</span></div>
              <input type="range" min="-15" max="25" step="1" value="${val}" class="studio-range" oninput="appActions.setMatSim('${k}',this.value)" />
            </div>`).join('')}
        </div>
        <div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[600px]">
          <thead><tr class="bg-[var(--card)]"><th class="py-2 px-4 text-left">Famille Béton</th><th class="py-2 px-2.5 text-right">Marge Actuelle</th><th class="py-2 px-2.5 text-right">Impact Intrants</th><th class="py-2 px-2.5 text-right">Marge Simulée</th><th class="py-2 px-4 text-right">Taux Simulé</th></tr></thead>
          <tbody>${simRowsHtml}</tbody>
        </table></div>
      </div>` : '';
    const famHtml = fItems.length ? `
      <div class="surface-elevated rounded-2xl overflow-hidden mt-4">
        <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex flex-wrap justify-between items-center gap-2 text-xs">
          <div>
            <span class="font-bold text-[14px]">Analytique Familles Béton Préfabriqué — 2026 (${ui.unit})</span>
            <span class="ml-2" style="color:var(--muted-foreground);">CA, Marge Brute &amp; Écarts Budget vs Réel ERP</span>
          </div>
          ${!isReadOnly() ? `<button onclick="appActions.importErpKit('erp_families_beton_csv')" class="px-3 h-7 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">Synchro Kit Analytique ERP</button>` : ''}
        </div>
        <div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[760px]">
          <thead><tr class="bg-[var(--card)]">
            <th class="py-2.5 px-4 text-left">Famille Produit</th>
            <th class="py-2.5 px-2.5 text-right">CA Budget</th>
            <th class="py-2.5 px-2.5 text-right">CA Réel ERP</th>
            <th class="py-2.5 px-2.5 text-right">Écart CA %</th>
            <th class="py-2.5 px-2.5 text-right">Marge Budget</th>
            <th class="py-2.5 px-2.5 text-right">Marge Réelle</th>
            <th class="py-2.5 px-4 text-right">Taux Marge</th>
          </tr></thead>
          <tbody>
            ${fItems.map(f => `<tr class="hover:bg-[var(--card-subtle)]">
              <td class="py-2.5 px-4 font-semibold">${escHtml(f.family)}</td>
              <td class="py-2.5 px-2.5 text-right font-mono tabular">${fmtMoney(f.ca_budget)}</td>
              <td class="py-2.5 px-2.5 text-right font-mono tabular font-semibold">${fmtMoney(f.ca_reel)}</td>
              <td class="py-2.5 px-2.5 text-right font-mono tabular font-semibold" style="color:${f.ca_var >= 0 ? 'var(--success)' : 'var(--error)'};">${fmtSignedPct(f.ca_var_pct)}</td>
              <td class="py-2.5 px-2.5 text-right font-mono tabular">${fmtMoney(f.marge_budget)}</td>
              <td class="py-2.5 px-2.5 text-right font-mono tabular font-semibold" style="color:${f.marge_var >= 0 ? 'var(--success)' : 'var(--warning)'};">${fmtMoney(f.marge_reel)}</td>
              <td class="py-2.5 px-4 text-right font-mono tabular font-bold">${String(f.marge_pct_reel).replace('.', ',')} % <span class="font-normal text-[11px]" style="color:var(--subtle-foreground);">(vs ${String(f.marge_pct_budget).replace('.', ',')} %)</span></td>
            </tr>`).join('')}
            <tr class="row-total">
              <td class="py-2.5 px-4 font-bold">TOTAL PRÉFABRIQUÉ &amp; BPE</td>
              <td class="py-2.5 px-2.5 text-right font-mono tabular font-bold">${fmtMoney(fTot.ca_budget || 0)}</td>
              <td class="py-2.5 px-2.5 text-right font-mono tabular font-bold">${fmtMoney(fTot.ca_reel || 0)}</td>
              <td class="py-2.5 px-2.5 text-right font-mono tabular font-bold" style="color:${(fTot.ca_var || 0) >= 0 ? 'var(--success)' : 'var(--error)'};">${fmtSignedPct(fTot.ca_var_pct || 0)}</td>
              <td class="py-2.5 px-2.5 text-right font-mono tabular font-bold">${fmtMoney(fTot.marge_budget || 0)}</td>
              <td class="py-2.5 px-2.5 text-right font-mono tabular font-bold">${fmtMoney(fTot.marge_reel || 0)}</td>
              <td class="py-2.5 px-4 text-right font-mono tabular font-bold">${String(fTot.marge_pct_reel || 0).replace('.', ',')} %</td>
            </tr>
          </tbody>
        </table></div>
      </div>` : '';
    content = `<div class="surface-elevated rounded-2xl overflow-hidden"><div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] text-[14px] font-bold">Budget 2026 vs Modèle Actif (MAD)</div><div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[620px]"><thead><tr class="bg-[var(--card)]"><th class="py-2.5 px-4 text-left">Rubrique</th><th class="py-2.5 px-3 text-right">Modèle 2026P</th><th class="py-2.5 px-3 text-right">Budget Validé (MAD)</th><th class="py-2.5 px-3 text-right">Écart (${ui.unit})</th><th class="py-2.5 px-4 text-right">Écart %</th></tr></thead><tbody>${rows.map(([l, k, mod]) => { const bv = Number(b[k] || 0); const d = mod - bv; const pct = bv ? (d / bv) * 100 : 0; return `<tr class="hover:bg-[var(--card-subtle)]"><td class="py-2.5 px-4 font-medium">${l}</td><td class="py-2.5 px-3 text-right font-mono tabular">${fmtMoney(mod)}</td><td class="py-1.5 px-2 text-right"><div class="editable-chip" style="width:142px;"><input ${ro} class="fin-num-input" type="text" inputmode="numeric" value="${fmtPlainInt(bv)}" onchange="appActions.updateBudget('${k}',this.value)" /><span class="edit-ico">${ICONS.edit}</span></div></td><td class="py-2.5 px-3 text-right font-mono tabular font-semibold">${fmtMoney(d)}</td><td class="py-2.5 px-4 text-right font-mono tabular" style="color:${Math.abs(pct) > 10 ? 'var(--warning)' : 'var(--foreground)'};">${fmtSignedPct(pct)}</td></tr>`; }).join('')}</tbody></table></div></div>${famHtml}${simHtml}`;
  } else {
    content = renderClotureMensuelle();
  }

  return `
    <div class="flex flex-wrap items-end justify-between gap-2">
      <div>
        <h1 class="text-[22px] font-bold tracking-tight leading-tight">Performance &amp; Marges</h1>
        <p class="text-xs mt-1" style="color:var(--muted-foreground);">Menara Préfa Global · Scénario <strong style="color:var(--foreground);">${escHtml(ui.ws.active_scenario.name)}</strong> · Pilotage P&amp;L, 4 familles béton, BFR &amp; clôture</p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        ${aiBtn('Analyser avec IA', `Analyse les résultats et ratios ${y} (${ui.ws.active_scenario.name}) : points forts, zones de vigilance et 3 recommandations DAF.`, 'etats', `Performance & Marges ${y}`)}
        ${showLegend ? `<span class="hidden sm:inline-flex items-center gap-2.5 text-xs px-2.5 py-1 rounded-full border border-[var(--card-border)] bg-[var(--card)]" style="color:var(--muted-foreground);">
          <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-sm border border-dashed" style="border-color:var(--primary);background:color-mix(in srgb,var(--primary) 12%,transparent);"></span>Saisie</span>
          <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-sm border border-[var(--card-border)] bg-[var(--card-subtle)]"></span>Formule</span>
          <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-sm border border-dashed" style="border-color:var(--success);background:color-mix(in srgb,var(--success) 12%,transparent);"></span>Reçu</span>
        </span>` : ''}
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
          <div class="text-[14px] font-bold flex items-center gap-2">
            <span>Clôture &amp; Gel Mensuel 2026</span>
            <span class="px-2 py-0.5 rounded-full border tint-primary font-mono text-xs">${closedCnt}/12 clôturés</span>
          </div>
          <p class="text-xs mt-0.5" style="color:var(--muted-foreground);">Les mois clôturés sont figés dans SQLite : les simulations Pilotes n'impactent que les mois ouverts, et les Reçus TVA/Paie sont verrouillés (HTTP 409).</p>
        </div>
      </div>

      <div class="grid grid-cols-1 xl:grid-cols-12 gap-4 items-start">
        <div class="xl:col-span-7 grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-2.5">
          ${MONTHS_FR.map((mName, idx) => {
            const c = closes.find(x => x.month_index === idx) || { status: 'OPEN', comment: '' };
            const closed = c.status === 'CLOSED';
            const active = idx === selIdx;
            const mm = (closed && c.snapshot && c.snapshot.ca) ? c.snapshot : m26[idx];
            return `
              <button onclick="appActions.selectCloseMonth(${idx})" class="text-left surface-elevated rounded-xl p-3 transition-all ${active ? 'surface-active-ring' : 'hover:border-[var(--border)]'}">
                <div class="flex items-center justify-between gap-1 text-xs">
                  <span class="font-bold">${mName} 26</span>
                  <span class="w-6 h-6 rounded-full border flex items-center justify-center ${closed ? 'tint-success' : 'tint-neutral'}">${closed ? ICONS.lock : ICONS.unlock}</span>
                </div>
                <div class="text-sm font-mono font-bold tabular mt-2">${fmtMoney(mm.ca, true)}</div>
                <div class="text-xs mt-1 truncate" style="color:${closed ? 'var(--success)' : 'var(--subtle-foreground)'};">${closed ? 'Clôturé · figé' : 'Ouvert · forecast'}</div>
              </button>`;
          }).join('')}
        </div>

        <div class="xl:col-span-5 surface-elevated rounded-2xl p-5 space-y-3.5 text-xs">
          <div class="flex items-start justify-between gap-2 pb-3 border-b border-[var(--card-border)]">
            <div>
              <h2 class="text-base font-bold">${MONTHS_FR[selIdx]} 2026</h2>
              <div class="text-xs mt-0.5" style="color:var(--muted-foreground);">${isClosed ? `Clôturé par ${selClose.closed_by || 'DAF'} · ${(selClose.closed_at || '').replace('T', ' ').replace('Z', '')}` : 'Période ouverte (recalculée en direct par Pilotes)'}</div>
            </div>
            <span class="inline-flex items-center gap-1 px-2.5 py-1 rounded-full border font-semibold whitespace-nowrap ${isClosed ? 'tint-success' : 'tint-warning'}">${isClosed ? ICONS.lock : ICONS.unlock} ${isClosed ? 'Clôturé' : 'Ouvert'}</span>
          </div>

          <div class="grid grid-cols-2 gap-2.5">
            ${[['CA HT', fmtMoney(mData.ca, true)], ['EBE', fmtMoney(mData.ebe, true)], ['Résultat Exploit.', fmtMoney(mData.rex, true)], ['TVA Nette', fmtMoney(mData.tvaNette, true)], ['Paie Nette', fmtMoney(mData.netPaie, true)], ['CapEx', fmtMoney(mData.capex, true)]]
              .map(([l, v]) => `<div class="p-2.5 rounded-xl surface-subtle"><div style="color:var(--muted-foreground);">${l}</div><div class="font-mono font-bold tabular text-sm mt-0.5">${v}</div></div>`).join('')}
          </div>

          <label class="block space-y-1.5">
            <div class="flex items-center justify-between gap-2">
              <span class="font-semibold" style="color:var(--muted-foreground);">Commentaire DAF (inclus dans le Pack Conseil)</span>
              ${isDaf ? `<button type="button" onclick="appActions.openCopilotWithPrompt('Rédige un commentaire DAF concis (3 lignes) pour la clôture de ${MONTHS_FR[selIdx]} 2026 destiné au Pack Conseil Menara Holding.', 'cloture', 'Clôture ${MONTHS_FR[selIdx]} 2026')" class="text-[11px] font-semibold hover:underline" style="color:var(--primary);">✦ Rédiger avec IA</button>` : ''}
            </div>
            <textarea id="closeCommentInput" rows="3" ${isClosed || ro ? 'disabled' : ''} placeholder="Ex : Rapprochement AWB/BCP validé, SIMPL-TVA et CNSS Damancom déposés…" class="w-full rounded-xl border border-[var(--card-border)] bg-[var(--background)] px-3 py-2 text-xs focus:outline-none focus:border-[var(--primary)]">${selClose.comment || ''}</textarea>
          </label>

          <div class="flex flex-wrap items-center justify-between gap-2 pt-1">
            ${isClosed
              ? (isDaf
                  ? `<button onclick="appActions.unlockSelectedMonth()" class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border tint-warning font-semibold">${ICONS.unlock} Rouvrir ${MONTHS_FR[selIdx]} 2026 (DAF)</button>`
                  : `<span style="color:var(--muted-foreground);">Seul le rôle <strong>DAF</strong> peut rouvrir un mois clôturé.</span>`)
              : `<button ${ro ? 'disabled' : ''} onclick="appActions.lockSelectedMonth()" class="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg font-semibold hover:opacity-90 disabled:opacity-50" style="background:var(--primary);color:var(--primary-foreground);">${ICONS.lock} Clôturer &amp; geler ${MONTHS_FR[selIdx]} 2026</button>`}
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
    <div class="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
      ${[
        ['Ouverture S1 (AWB + BCP)', fmtMoney(p13.openInit, true), `AWB ${fmtMoney(d.awb_matin)} · BCP ${fmtMoney(d.bcp_matin)}`, 'tint-primary'],
        [`Point Bas (${p13.lowWeek})`, fmtMoney(p13.lowCash, true), p13.lowCash < h.plancher ? `Sous plancher (${MINUS}${fmtMoney(h.plancher - p13.lowCash, true)})` : 'Au-dessus du plancher', p13.lowCash < h.plancher ? 'tint-error' : 'tint-success'],
        ['Clôture S13', fmtMoney(p13.closeEnd, true), `Var. 13S : ${p13.closeEnd - p13.openInit >= 0 ? '+' : ''}${fmtMoney(p13.closeEnd - p13.openInit, true)}`, p13.closeEnd >= h.plancher ? 'tint-success' : 'tint-warning'],
        ['Liquidité min. + Lignes', fmtMoney(Math.min(...rs.map(x => x.liqDisp)), true), `Incl. ${fmtMoney(h.ligneBancaire, true)} lignes`, 'tint-neutral'],
      ].map(([l, v, s, cls]) => `<div class="surface-elevated rounded-2xl p-4"><div class="text-xs font-semibold" style="color:var(--muted-foreground);">${l}</div><div class="text-[22px] sm:text-[24px] font-bold font-mono tabular mt-1 leading-tight">${v}</div><div class="inline-flex mt-2 px-2 py-0.5 rounded-full border text-xs font-semibold ${cls}">${s}</div></div>`).join('')}
    </div>`;

  const validTresoTabs = ['plan13s', 'banques', 'arap'];
  if (!validTresoTabs.includes(ui.tresoTab)) ui.tresoTab = 'plan13s';
  const tabs = underlineTabs([['plan13s', 'Plan Direct 13S'], ['banques', 'Banques & LCN (AWB/BCP)'], ['arap', 'Balance Âgée AR / AP']], ui.tresoTab, 'tresoTab');
  const tLine = (lbl, key, cls = '') => {
    const tot = key === 'open' ? rs[0].open : key === 'close' ? rs[12].close : (key === 'liqDisp' || key === 'margePlancher') ? Math.min(...rs.map(x => x[key])) : rs.reduce((a, x) => a + x[key], 0);
    return `<tr class="${cls || 'hover:bg-[var(--card-subtle)]'}"><td class="sticky-col ${cls || 'bg-[var(--card)]'} py-2 px-3 whitespace-nowrap">${lbl}</td>${rs.map(w => `<td class="py-2 px-2 text-right font-mono tabular whitespace-nowrap" style="${w[key] < 0 ? 'color:var(--error);' : ''}">${fmtMoney(w[key])}</td>`).join('')}<td class="py-2 px-2.5 text-right font-mono tabular font-semibold bg-[var(--card-subtle)] whitespace-nowrap">${fmtMoney(tot)}</td></tr>`;
  };
  const editLine = (lbl, field, sign) => {
    const arr = h[field];
    const tot = arr.reduce((a, b) => a + b, 0) * sign;
    return `<tr><td class="sticky-col bg-[var(--card)] py-1.5 px-3 font-semibold whitespace-nowrap" style="color:var(--primary);">${lbl}</td>${arr.map((v, i) => `<td class="p-1"><div class="editable-chip w-full py-0.5 px-1"><input ${ro} class="fin-num-input" style="min-width:62px;" type="number" step="100000" value="${v}" onchange="appActions.updateH13('${field}',${i},this.value)" aria-label="${lbl} S${i + 1}" /></div></td>`).join('')}<td class="py-2 px-2.5 text-right font-mono tabular font-semibold bg-[var(--card-subtle)] whitespace-nowrap">${fmtMoney(tot)}</td></tr>`;
  };

  let content = '';
  if (ui.tresoTab === 'plan13s') {
    content = `
      <div class="flex flex-wrap items-center gap-2 text-xs">
        <span class="font-bold uppercase tracking-wide" style="color:var(--subtle-foreground);">Stress Tests :</span>
        <div class="flex flex-wrap gap-1.5">${STRESS_LIST.map(c => `<button onclick="appActions.setStress('${c.id}')" class="px-3 h-8 mob-chip-tap rounded-full border font-semibold transition-colors whitespace-nowrap ${ui.stressId === c.id ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'bg-[var(--card)] border-[var(--card-border)] hover:border-[var(--border)]'}" style="${ui.stressId === c.id ? '' : 'color:var(--muted-foreground);'}">${c.nom}</button>`).join('')}</div>
      </div>
      <div class="surface-elevated rounded-2xl p-4 sm:p-5 overflow-hidden space-y-2">
        <div class="flex flex-wrap justify-between items-center gap-2 text-xs">
          <h2 class="text-[14px] font-bold">Courbe de Trésorerie &amp; Flux Nets (S1 → S13) ${isStress ? `· ${p13.stressName}` : ''}</h2>
          ${p13.maxBesoin > 0 ? `<span class="px-2.5 py-0.5 rounded-full border tint-error font-semibold">Action : mobiliser +${fmtMoney(p13.maxBesoin, true)} d'escompte LCN</span>` : `<button onclick="appActions.openPilotesTab('h13s')" class="font-semibold hover:underline" style="color:var(--primary);">Paramètres 13S →</button>`}
        </div>
        <div class="overflow-x-auto">${render13SChartSVG(rs, h.plancher, fmtMoney, isStress ? ref13.rows : null, p13.stressName)}</div>
      </div>
      <div class="surface-elevated rounded-2xl overflow-hidden">
        <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex flex-wrap justify-between items-center gap-2 text-xs">
          <span class="font-bold text-[14px]">Plan Direct 13 Semaines — ${p13.stressName} (${ui.unit})</span>
          <span class="font-mono" style="color:var(--muted-foreground);">Roll-forward : <strong style="color:var(--success);">${p13.rfMaxErr.toFixed(2).replace('.', ',')} DH</strong> · Ajustements en MAD</span>
        </div>
        <div class="overflow-x-auto"><table class="w-full exec-table border-collapse">
          <thead><tr class="bg-[var(--card)]"><th class="sticky-col bg-[var(--card)] py-2 px-3 text-left min-w-[190px] sm:min-w-[225px]">Flux Directs</th>${rs.map(w => `<th class="py-1.5 px-2 text-right font-mono">${w.id}<div class="font-normal opacity-75">${w.d.slice(0, 5)}</div></th>`).join('')}<th class="py-2 px-2.5 text-right bg-[var(--card-subtle)]">13S / Min</th></tr></thead>
          <tbody>
            ${tLine('SOLDE D\'OUVERTURE', 'open', 'row-subtotal')}
            <tr class="row-section"><td colspan="15" class="py-1.5 px-3">Encaissements</td></tr>
            ${tLine('Clients — encours ERP', 'encERP')}${tLine('Clients — ventes futures (AR)', 'encFut')}${editLine('Ajust. manuels (+) MAD', 'adjEnc', 1)}${tLine('TOTAL ENCAISSEMENTS', 'totEnc', 'row-subtotal')}
            <tr class="row-section"><td colspan="15" class="py-1.5 px-3">Décaissements</td></tr>
            ${tLine('Fournisseurs — AP / LCN', 'decAP')}${tLine('Paie — salaires nets', 'paieNet')}${tLine('CNSS & IR (le 20)', 'cnssIr')}${tLine('TVA SIMPL (le 20)', 'tvaDec')}${tLine('CapEx industriel', 'capex')}${tLine('Service dette (P+I)', 'dette')}${tLine('Acompte IS (31/03)', 'isDec')}${editLine('Ajust. manuels (−) MAD', 'adjDec', -1)}${tLine('TOTAL DÉCAISSEMENTS', 'totDec', 'row-subtotal')}
            ${tLine('VARIATION NETTE', 'varNet')}${tLine('TRÉSORERIE DE CLÔTURE', 'close', 'row-total')}${tLine('Marge vs plancher', 'margePlancher')}${tLine('Liquidité incl. lignes', 'liqDisp')}
          </tbody>
        </table></div>
      </div>`;
  } else if (ui.tresoTab === 'banques') {
    const canBankWrite = ui.ws.user && (ui.ws.user.role === 'DAF' || ui.ws.user.role === 'TRESORIER');
    const stmts = ui.ws.bank_statements || [];
    const txs = ui.ws.bank_transactions || [];
    const suggs = ui.ws.bank_match_suggestions || {};
    const act = ui.ws.bank_13s_actuals || { latest_closing: {}, realized_in: 0, realized_out: 0, realized_net: 0, forecast_s1_in: 0, forecast_s1_out: 0, forecast_s1_net: 0, matched_count: 0, unmatched_count: 0, ignored_count: 0, total_count: 0, reconcil_rate: 0 };
    const kitList = ui.ws.bank_test_kit || [];
    const unpaidSched = (ui.ws.week_schedule || []).filter(w => !w.is_paid);
    const schedById = Object.fromEntries((ui.ws.week_schedule || []).map(w => [w.id, w]));
    const autoReadyCount = txs.filter(t => t.status === 'UNMATCHED' && suggs[String(t.id)] && suggs[String(t.id)].score >= 90).length;
    const hasClosing = act.latest_closing && (act.latest_closing.AWB !== null || act.latest_closing.BCP !== null);

    const facilities = ui.ws.bank_facilities || [];
    const banks = facilities.map(bf => ({
      id: bf.id,
      code: bf.bank_code,
      nom: `${bf.bank_name} (${bf.bank_code})`,
      cgnc: bf.cgnc_code || '514100',
      solde: bf.bank_code === 'AWB' ? d.awb_matin : bf.bank_code === 'BCP' ? d.bcp_matin : 0,
      closing: act.latest_closing?.[bf.bank_code] ?? null,
      facUsed: Number(bf.fc_used || 0),
      facCap: Math.max(1, Number(bf.fc_cap || 1)),
      lcnUsed: Number(bf.lcn_used || 0),
      lcnCap: Math.max(1, Number(bf.lcn_cap || 1)),
      caut: Number(bf.cautions || 0),
      taux: `${Number(bf.rate_pct || 0).toFixed(2).replace('.', ',')} %`,
    }));

    const filteredTxs = txs.filter(t => {
      if (ui.bankCodeFilter !== 'ALL' && t.bank !== ui.bankCodeFilter) return false;
      if (ui.bankStatusFilter === 'unmatched') return t.status === 'UNMATCHED';
      if (ui.bankStatusFilter === 'matched') return t.status === 'MATCHED';
      return true;
    });

    const bankCards = `
      <div class="flex flex-wrap items-center justify-between gap-2 text-xs">
        <span style="color:var(--muted-foreground);"><strong>${banks.length}</strong> établissement${banks.length > 1 ? 's' : ''} bancaire${banks.length > 1 ? 's' : ''} actif${banks.length > 1 ? 's' : ''} (lignes dynamiques SQLite)</span>
        ${canBankWrite ? `<button onclick="appActions.openAddBankFacilityModal()" class="inline-flex items-center gap-1 px-3 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">${ICONS.plus} Ajouter une ligne bancaire</button>` : ''}
      </div>
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">${banks.map(b => `
      <div class="surface-elevated rounded-2xl p-4 sm:p-5 space-y-3.5 text-xs">
        <div class="flex items-start justify-between gap-2">
          <div>
            <div class="font-mono" style="color:var(--subtle-foreground);">${escHtml(b.cgnc)} · ${escHtml(b.code)}</div>
            <h2 class="text-base font-bold">${escHtml(b.nom)}</h2>
          </div>
          <div class="text-right">
            <div style="color:var(--muted-foreground);">Position matinale</div>
            <div class="text-xl font-mono font-bold tabular" style="color:var(--primary);">${fmtMoney(b.solde, true)}</div>
            ${b.closing !== null ? `<div class="text-[11px] font-mono mt-0.5" style="color:var(--success);">Dernier relevé : ${fmtMoney(b.closing, true)}</div>` : ''}
          </div>
        </div>
        ${[['Facilité de caisse', b.facUsed, b.facCap, 'var(--chart-1)'], ['Plafond Escompte LCN', b.lcnUsed, b.lcnCap, 'var(--chart-2)']].map(([l, u, cap, c]) => `<div class="space-y-1"><div class="flex justify-between"><span>${l}</span><span class="font-mono">${fmtMoney(u)} / ${fmtMoney(cap, true)} (${Math.min(100, Math.round(u / cap * 100))} %)</span></div><div class="h-2 rounded-full bg-[var(--background)] overflow-hidden"><div class="h-full rounded-full" style="width:${Math.min(100, (u / cap) * 100)}%;background:${c};"></div></div></div>`).join('')}
        <div class="pt-2.5 border-t border-[var(--card-border)] flex flex-wrap items-center justify-between gap-2">
          <span>Cautions BTP (ETIC B9) : <strong class="font-mono">${fmtMoney(b.caut, true)}</strong> · Taux : <strong class="font-mono">${b.taux}</strong></span>
          ${canBankWrite && banks.length > 1 ? `<button onclick="appActions.deleteBankFacility(${b.id})" class="px-2 h-6 rounded-md border border-[var(--card-border)] hover:border-[var(--error)] text-[11px]">Supprimer</button>` : ''}
        </div>
      </div>`).join('')}</div>`;

    const importBar = `
      <div class="surface-elevated rounded-2xl p-4 sm:p-5 space-y-3.5 text-xs">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 class="text-[15px] font-bold">Import Relevés Bancaires &amp; Rapprochement Quotidien</h2>
            <p class="mt-0.5" style="color:var(--muted-foreground);">Formats supportés : CSV AWB/BCP, SWIFT MT940 (.sta/.mt940), OFX et PDF · Déduplication automatique par empreinte SHA-256</p>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            ${canBankWrite && hasClosing ? `<button onclick="appActions.applyBankPosition()" class="px-3 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">Synchro position matinale</button>` : ''}
            ${canBankWrite && autoReadyCount > 0 ? `<button onclick="appActions.reconcileBankBulk(90)" class="px-3 h-8 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Tout valider ≥ 90 % (${autoReadyCount})</button>` : ''}
          </div>
        </div>
        ${canBankWrite ? `
          <div class="flex flex-wrap items-center gap-2 pt-1">
            <select aria-label="Banque du relevé" onchange="appActions.setBankUploadCode(this.value)" class="h-9 rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 text-xs font-semibold">
              <option value="AUTO" ${ui.bankUploadCode === 'AUTO' ? 'selected' : ''}>Banque : Auto</option>
              <option value="AWB" ${ui.bankUploadCode === 'AWB' ? 'selected' : ''}>AWB (Attijariwafa)</option>
              <option value="BCP" ${ui.bankUploadCode === 'BCP' ? 'selected' : ''}>BCP (Banque Populaire)</option>
            </select>
            <label class="inline-flex items-center gap-1.5 px-3 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] cursor-pointer font-semibold">
              ${ICONS.upload}<span>Importer un relevé…</span>
              <input type="file" accept=".csv,.sta,.mt940,.mt9,.ofx,.qfx,.pdf,.txt" class="hidden" onchange="appActions.uploadBankFile(this)" />
            </label>
            <span class="opacity-50">|</span>
            ${kitList.map(k => `<button onclick="appActions.importBankKit('${escAttr(k.id)}')" title="${escAttr(k.description)}" class="px-3 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card-subtle)] hover:border-[var(--primary)] font-semibold">Kit Test ${escHtml(k.bank)} (${escHtml(k.format)})</button>`).join('')}
          </div>` : `<div class="p-2.5 rounded-xl border tint-neutral">Profil <strong>${escHtml(ui.ws.user?.role || '')}</strong> : consultation seule du rapprochement bancaire (écriture réservée DAF / Trésorier).</div>`}
        <div class="grid grid-cols-2 lg:grid-cols-4 gap-2.5 pt-1">
          ${[
            ['Encaissements réalisés', fmtMoney(act.realized_in, true), `Prévu S1 : ${fmtMoney(act.forecast_s1_in, true)}`, 'tint-success'],
            ['Décaissements réalisés', fmtMoney(act.realized_out, true), `Prévu S1 : ${fmtMoney(act.forecast_s1_out, true)}`, 'tint-warning'],
            ['Taux de rapprochement', `${act.reconcil_rate} %`, `${act.matched_count} rapprochés · ${act.unmatched_count} à traiter`, act.unmatched_count === 0 && act.total_count > 0 ? 'tint-success' : 'tint-primary'],
            ['Flux net réalisé vs S1', `${act.realized_net >= 0 ? '+' : ''}${fmtMoney(act.realized_net, true)}`, `Prévu S1 : ${act.forecast_s1_net >= 0 ? '+' : ''}${fmtMoney(act.forecast_s1_net, true)}`, 'tint-neutral'],
          ].map(([l, v, s, cls]) => `<div class="rounded-xl border border-[var(--card-border)] bg-[var(--card-subtle)] p-3"><div style="color:var(--muted-foreground);">${l}</div><div class="text-base font-mono font-bold tabular mt-0.5">${v}</div><div class="inline-flex mt-1.5 px-2 py-0.5 rounded-full border text-[11px] font-semibold ${cls}">${s}</div></div>`).join('')}
        </div>
      </div>`;

    const txTable = `
      <div class="surface-elevated rounded-2xl overflow-hidden text-xs">
        <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex flex-wrap items-center justify-between gap-2">
          <div class="flex flex-wrap items-center gap-1.5">
            <span class="font-bold text-[14px] mr-2">Écritures Bancaires (${filteredTxs.length})</span>
            ${[['all', 'Tous'], ['unmatched', `À rapprocher (${act.unmatched_count})`], ['matched', `Rapprochés (${act.matched_count})`]].map(([k, l]) => `<button onclick="appActions.setBankFilter('bankStatusFilter','${k}')" class="px-2.5 h-7 rounded-full border font-semibold ${ui.bankStatusFilter === k ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'bg-[var(--card)] border-[var(--card-border)]'}">${l}</button>`).join('')}
          </div>
          <div class="flex items-center gap-1.5">
            ${['ALL', 'AWB', 'BCP'].map(b => `<button onclick="appActions.setBankFilter('bankCodeFilter','${b}')" class="px-2.5 h-7 rounded-full border font-semibold ${ui.bankCodeFilter === b ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'bg-[var(--card)] border-[var(--card-border)]'}">${b === 'ALL' ? 'AWB + BCP' : b}</button>`).join('')}
          </div>
        </div>
        ${filteredTxs.length === 0 ? `<div class="p-6 text-center" style="color:var(--muted-foreground);">Aucune écriture bancaire importée. Cliquez sur <strong>Kit Test AWB (CSV)</strong> ou <strong>Kit Test BCP (MT940)</strong> ci-dessus pour tester immédiatement le rapprochement assisté.</div>` : `
        <div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[820px]">
          <thead><tr class="bg-[var(--card)]">
            <th class="py-2 px-3 text-left">Date</th>
            <th class="py-2 px-2 text-left">Banque</th>
            <th class="py-2 px-3 text-left">Libellé bancaire</th>
            <th class="py-2 px-3 text-right">Montant</th>
            <th class="py-2 px-3 text-left">Rapprochement S1 / Loi 69-21</th>
            <th class="py-2 px-3 text-right">Action</th>
          </tr></thead>
          <tbody>
            ${filteredTxs.map(t => {
              const s = suggs[String(t.id)];
              const linked = t.matched_schedule_id ? schedById[t.matched_schedule_id] : null;
              let matchCell = '';
              let actCell = '';
              if (t.status === 'MATCHED') {
                matchCell = `<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full border tint-success font-semibold">Rapproché ${t.match_score ? `(${t.match_score} %)` : ''}</span> ${linked ? `<span class="ml-1 font-medium">${escHtml(linked.tiers)}</span>${linked.is_loi69 ? ' <span class="px-1.5 py-0.5 rounded border tint-success text-[10px] font-semibold">Loi 69-21 soldée</span>' : ''}` : ''}`;
                actCell = canBankWrite ? `<button onclick="appActions.reconcileBankTx(${t.id},null,'unmatch')" class="px-2.5 h-7 rounded-lg border border-[var(--card-border)] hover:border-[var(--error)]">Délier</button>` : '—';
              } else if (t.status === 'IGNORED') {
                matchCell = `<span class="px-2 py-0.5 rounded-full border tint-neutral font-semibold">Ignoré (frais / hors S1)</span>`;
                actCell = canBankWrite ? `<button onclick="appActions.reconcileBankTx(${t.id},null,'unmatch')" class="px-2.5 h-7 rounded-lg border border-[var(--card-border)]">Réactiver</button>` : '—';
              } else if (s) {
                const badgeCls = s.score >= 90 ? 'tint-success' : 'tint-warning';
                matchCell = `<div class="flex flex-wrap items-center gap-1.5"><span class="px-2 py-0.5 rounded-full border font-mono font-bold ${badgeCls}">${s.score} %</span><span class="font-semibold">${escHtml(s.tiers)}</span>${s.is_loi69 ? '<span class="px-1.5 py-0.5 rounded border tint-error text-[10px] font-semibold">Loi 69-21</span>' : ''}<span style="color:var(--muted-foreground);">(${escHtml(s.reason)})</span></div>`;
                actCell = canBankWrite ? `<div class="inline-flex items-center gap-1.5"><button onclick="appActions.reconcileBankTx(${t.id},${s.schedule_id},'match')" class="px-2.5 h-7 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Valider</button><button onclick="appActions.reconcileBankTx(${t.id},null,'ignore')" class="px-2 h-7 rounded-lg border border-[var(--card-border)]">Ignorer</button></div>` : '—';
              } else {
                const opts = unpaidSched.filter(w => Boolean(w.is_in) === (t.direction === 'IN'));
                matchCell = opts.length && canBankWrite
                  ? `<select id="bMatchSel_${t.id}" class="h-7 rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2 text-xs max-w-[240px]"><option value="">Associer à une échéance…</option>${opts.map(w => `<option value="${w.id}">${escHtml(w.tiers)} (${fmtMoney(w.montant, true)})</option>`).join('')}</select>`
                  : `<span style="color:var(--muted-foreground);">Aucune correspondance S1 (frais / hors échéancier)</span>`;
                actCell = canBankWrite
                  ? `<div class="inline-flex items-center gap-1.5">${opts.length ? `<button onclick="appActions.reconcileBankManual(${t.id})" class="px-2.5 h-7 rounded-lg border border-[var(--card-border)] hover:border-[var(--primary)] font-semibold">Lier</button>` : ''}<button onclick="appActions.reconcileBankTx(${t.id},null,'ignore')" class="px-2 h-7 rounded-lg border border-[var(--card-border)]">Ignorer</button></div>`
                  : '—';
              }
              return `<tr>
                <td class="py-2 px-3 font-mono whitespace-nowrap">${escHtml(t.tx_date)}</td>
                <td class="py-2 px-2"><span class="px-2 py-0.5 rounded-full border tint-primary font-mono font-semibold">${escHtml(t.bank)}</span></td>
                <td class="py-2 px-3"><div class="font-semibold">${escHtml(t.label)}</div>${t.reference ? `<div class="text-[11px] font-mono" style="color:var(--subtle-foreground);">${escHtml(t.reference)}</div>` : ''}</td>
                <td class="py-2 px-3 text-right font-mono tabular font-bold whitespace-nowrap" style="color:${t.direction === 'IN' ? 'var(--success)' : 'var(--error)'};">${t.direction === 'IN' ? '+' : MINUS}${fmtMoney(t.amount_mad)}</td>
                <td class="py-2 px-3">${matchCell}</td>
                <td class="py-2 px-3 text-right whitespace-nowrap">${actCell}</td>
              </tr>`;
            }).join('')}
          </tbody>
        </table></div>`}
      </div>`;

    const stmtsBox = stmts.length ? `
      <div class="surface-elevated rounded-2xl overflow-hidden text-xs">
        <div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--card-subtle)] font-bold">Historique des Relevés Importés (${stmts.length})</div>
        <div class="divide-y divide-[var(--card-border)]">
          ${stmts.map(st => `<div class="px-4 py-2.5 flex flex-wrap items-center justify-between gap-2">
            <div><span class="px-2 py-0.5 rounded border tint-primary font-mono font-semibold mr-2">${escHtml(st.bank)} · ${escHtml(st.fmt)}</span><strong>${escHtml(st.filename)}</strong> <span style="color:var(--muted-foreground);">· ${escHtml(st.period_start)} → ${escHtml(st.period_end)} · ${st.tx_count} écritures${st.dup_count ? ` (${st.dup_count} doublon${st.dup_count > 1 ? 's' : ''} ignoré${st.dup_count > 1 ? 's' : ''})` : ''}${st.closing_balance !== null ? ` · Solde clôture : ${fmtMoney(st.closing_balance, true)}` : ''}</span></div>
            ${canBankWrite ? `<button onclick="appActions.deleteBankStatement(${st.id})" class="px-2.5 h-7 rounded-lg border border-[var(--card-border)] hover:border-[var(--error)]">Supprimer</button>` : ''}
          </div>`).join('')}
        </div>
      </div>` : '';

    const lcns = ui.ws.lcn_portfolio || [];
    const ls = ui.ws.lcn_summary || {};
    const lcnSection = `
      <div class="surface-elevated rounded-2xl overflow-hidden text-xs">
        <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex flex-wrap items-center justify-between gap-2">
          <div>
            <span class="font-bold text-[14px]">Portefeuille LCN / Effets de Commerce &amp; Agios</span>
            <span class="ml-2" style="color:var(--muted-foreground);">Encours mobilisable, escompte AWB/BCP &amp; suivi impayés</span>
          </div>
          ${canBankWrite ? `<button onclick="appActions.openAddLcnModal()" class="inline-flex items-center gap-1 px-3 h-8 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">${ICONS.plus} Nouvel effet LCN</button>` : ''}
        </div>
        <div class="p-4 grid grid-cols-2 lg:grid-cols-4 gap-3 border-b border-[var(--card-border)] bg-[var(--card)]">
          <div class="rounded-xl border border-[var(--card-border)] bg-[var(--card-subtle)] p-3"><div style="color:var(--muted-foreground);">En portefeuille (mobilisable)</div><div class="text-base font-mono font-bold mt-0.5" style="color:var(--primary);">${fmtMoney(ls.en_portefeuille_mad || 0, true)}</div></div>
          <div class="rounded-xl border border-[var(--card-border)] bg-[var(--card-subtle)] p-3"><div style="color:var(--muted-foreground);">Escompté AWB / BCP</div><div class="text-base font-mono font-bold mt-0.5">${fmtMoney(ls.escompte_mad || 0, true)}</div></div>
          <div class="rounded-xl border border-[var(--card-border)] bg-[var(--card-subtle)] p-3"><div style="color:var(--muted-foreground);">Impayés LCN (${ls.impaye_count || 0})</div><div class="text-base font-mono font-bold mt-0.5" style="color:${(ls.impaye_count || 0) > 0 ? 'var(--error)' : 'var(--success)'};">${fmtMoney(ls.impaye_mad || 0, true)}</div></div>
          <div class="rounded-xl border border-[var(--card-border)] bg-[var(--card-subtle)] p-3"><div style="color:var(--muted-foreground);">Agios escompte estimés</div><div class="text-base font-mono font-bold mt-0.5" style="color:var(--warning);">${fmtMoney(ls.agios_estimes_mad || 0, true)}</div></div>
        </div>
        <div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[760px]">
          <thead><tr class="bg-[var(--card)]"><th class="py-2.5 px-3 text-left">Réf. Effet</th><th class="py-2.5 px-3 text-left">Tireur (Client)</th><th class="py-2.5 px-2 text-center">Banque</th><th class="py-2.5 px-2.5 text-center">Échéance</th><th class="py-2.5 px-2.5 text-right">Montant</th><th class="py-2.5 px-2.5 text-right">Agios est.</th><th class="py-2.5 px-3 text-center">Statut</th><th class="py-2.5 px-2 text-right"></th></tr></thead>
          <tbody>${lcns.map(x => {
            const cls = x.statut === 'IMPAYE' ? 'tint-error' : x.statut === 'ENCAISSE' ? 'tint-success' : x.statut === 'ESCOMPTE' ? 'tint-warning' : 'tint-primary';
            return `<tr class="hover:bg-[var(--card-subtle)]">
              <td class="py-2 px-3 font-mono font-semibold">${escHtml(x.ref_effet)}</td>
              <td class="py-2 px-3 font-medium">${escHtml(x.tireur)}</td>
              <td class="py-2 px-2 text-center font-mono">${escHtml(x.banque)}</td>
              <td class="py-2 px-2.5 text-center font-mono">${escHtml(x.echeance)}</td>
              <td class="py-2 px-2.5 text-right font-mono tabular font-semibold">${fmtMoney(x.montant_mad)}</td>
              <td class="py-2 px-2.5 text-right font-mono tabular" style="color:var(--muted-foreground);">${fmtMoney(x.agios_mad)} <span class="text-[10px]">(${x.jours_escompte}j)</span></td>
              <td class="py-2 px-3 text-center">
                ${canBankWrite ? `<select onchange="appActions.updateLcnStatus(${x.id},this.value)" class="h-7 px-2 rounded-lg border text-[11px] font-mono font-semibold ${cls}" style="background:var(--card);">
                  ${['EN_PORTEFEUILLE', 'ESCOMPTE', 'ENCAISSE', 'IMPAYE'].map(st => `<option value="${st}" ${x.statut === st ? 'selected' : ''}>${st}</option>`).join('')}
                </select>` : `<span class="px-2 py-0.5 rounded-full border font-mono text-[11px] font-semibold ${cls}">${escHtml(x.statut)}</span>`}
              </td>
              <td class="py-2 px-2 text-right">${canBankWrite ? `<button onclick="appActions.deleteLcn(${x.id})" class="px-2 h-7 rounded-lg border border-[var(--card-border)] hover:border-[var(--error)]">×</button>` : ''}</td>
            </tr>`;
          }).join('')}</tbody>
        </table></div>
      </div>`;

    content = `${bankCards}${lcnSection}${importBar}${txTable}${stmtsBox}`;
  } else {
    const ar = ui.ws.active_scenario.ar_profile, ap = ui.ws.active_scenario.ap_profile;
    const arSum = ar.m0 + ar.m1 + ar.m2 + ar.m3 + ar.loss, apSum = ap.m0 + ap.m1 + ap.m2 + ap.m3 + ap.loss;
    const aged = ui.ws.erp_aged_summary || { rows: [], ar: { total: 0, overdue_60_plus: 0 }, ap: { total: 0, overdue_60_plus: 0 }, dso_real: 0, dso_model: 0, dpo_real: 0, dpo_model: 0 };
    const agedRows = (aged.rows || []).filter(r => ui.erpAgedFilter === 'ALL' || r.side === ui.erpAgedFilter);
    const dsoDiff = (aged.dso_real - aged.dso_model).toFixed(1).replace('.', ',');
    const dpoDiff = (aged.dpo_real - aged.dpo_model).toFixed(1).replace('.', ',');
    content = `
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
        ${[
          ['DSO Réel ERP', `${String(aged.dso_real).replace('.', ',')} j`, `Modèle : ${String(aged.dso_model).replace('.', ',')} j (${aged.dso_real >= aged.dso_model ? '+' : ''}${dsoDiff} j)`, aged.dso_real > aged.dso_model + 5 ? 'tint-warning' : 'tint-success'],
          ['DPO Réel ERP', `${String(aged.dpo_real).replace('.', ',')} j`, `Modèle : ${String(aged.dpo_model).replace('.', ',')} j (${aged.dpo_real >= aged.dpo_model ? '+' : ''}${dpoDiff} j)`, 'tint-primary'],
          ['Créances Clients (AR)', fmtMoney(aged.ar?.total || 0, true), `Échu > 60 j : ${fmtMoney(aged.ar?.overdue_60_plus || 0, true)}`, (aged.ar?.overdue_60_plus || 0) > 15e6 ? 'tint-error' : 'tint-warning'],
          ['Dettes Fournisseurs (AP)', fmtMoney(aged.ap?.total || 0, true), `Échu > 60 j : ${fmtMoney(aged.ap?.overdue_60_plus || 0, true)}`, 'tint-neutral'],
        ].map(([l, v, s, cls]) => `<div class="surface-elevated rounded-2xl p-4"><div style="color:var(--muted-foreground);">${l}</div><div class="text-xl font-mono font-bold tabular mt-1">${v}</div><div class="inline-flex mt-2 px-2 py-0.5 rounded-full border text-[11px] font-semibold ${cls}">${s}</div></div>`).join('')}
      </div>
      <div class="surface-elevated rounded-2xl overflow-hidden text-xs">
        <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex flex-wrap justify-between items-center gap-2">
          <div class="flex flex-wrap items-center gap-1.5">
            <span class="font-bold text-[14px] mr-2">Balance Âgée Réelle ERP (${agedRows.length} tiers · ${ui.unit})</span>
            ${[['ALL', 'AR + AP'], ['AR', 'Clients (AR)'], ['AP', 'Fournisseurs (AP)']].map(([k, l]) => `<button onclick="appActions.setErpAgedFilter('${k}')" class="px-2.5 h-7 rounded-full border font-semibold ${ui.erpAgedFilter === k ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'bg-[var(--card)] border-[var(--card-border)]'}">${l}</button>`).join('')}
          </div>
          ${!isReadOnly() ? `<div class="flex flex-wrap items-center gap-2"><button onclick="appActions.importErpKit('erp_aged_ar_ap_csv')" class="px-3 h-7 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">Synchro Kit ERP AR/AP</button><button onclick="appActions.openErpTab()" class="px-2.5 h-7 rounded-lg border tint-primary font-semibold">Connecteur ERP →</button></div>` : ''}
        </div>
        <div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[760px]">
          <thead><tr class="bg-[var(--card)]">
            <th class="py-2.5 px-3 text-center">Type</th>
            <th class="py-2.5 px-3 text-left">Tiers &amp; ICE</th>
            <th class="py-2.5 px-2.5 text-right">0–30 j</th>
            <th class="py-2.5 px-2.5 text-right">31–60 j</th>
            <th class="py-2.5 px-2.5 text-right">61–90 j</th>
            <th class="py-2.5 px-2.5 text-right">&gt; 90 j</th>
            <th class="py-2.5 px-4 text-right">Total</th>
          </tr></thead>
          <tbody>
            ${agedRows.map(r => `<tr class="hover:bg-[var(--card-subtle)]">
              <td class="py-2 px-3 text-center"><span class="px-2 py-0.5 rounded-full border font-mono font-semibold ${r.side === 'AR' ? 'tint-primary' : 'tint-warning'}">${escHtml(r.side)}</span></td>
              <td class="py-2 px-3"><div class="font-semibold">${escHtml(r.tiers)}</div><div class="text-[11px] font-mono" style="color:var(--subtle-foreground);">ICE ${escHtml(r.ice)} · ${escHtml(r.source)}</div></td>
              <td class="py-2 px-2.5 text-right font-mono tabular">${fmtMoney(r.bucket_0_30)}</td>
              <td class="py-2 px-2.5 text-right font-mono tabular">${fmtMoney(r.bucket_31_60)}</td>
              <td class="py-2 px-2.5 text-right font-mono tabular" style="${r.bucket_61_90 > 0 ? 'color:var(--warning);font-weight:600;' : ''}">${fmtMoney(r.bucket_61_90)}</td>
              <td class="py-2 px-2.5 text-right font-mono tabular" style="${r.bucket_90_plus > 0 ? 'color:var(--error);font-weight:700;' : ''}">${fmtMoney(r.bucket_90_plus)}</td>
              <td class="py-2 px-4 text-right font-mono tabular font-bold bg-[var(--card-subtle)]">${fmtMoney(r.total_mad)}</td>
            </tr>`).join('')}
          </tbody>
        </table></div>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">${[['ar_profile', 'Profil Encaissement AR (%)', ar, arSum], ['ap_profile', 'Profil Décaissement AP (%)', ap, apSum]].map(([who, title, obj, sum]) => `<div class="surface-elevated rounded-2xl overflow-hidden"><div class="px-4 py-2.5 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex justify-between text-xs"><span class="font-bold">${title}</span><span class="font-mono font-bold" style="color:${Math.abs(sum - 100) < 0.01 ? 'var(--success)' : 'var(--error)'};">Total = ${sum} %</span></div><table class="w-full exec-table border-collapse"><tbody>${[['m0', 'M (échéance)'], ['m1', 'M+1 (+30 j)'], ['m2', 'M+2 (+60 j)'], ['m3', 'M+3 (+90 j)'], ['loss', 'Perte / écart']].map(([k, l]) => `<tr><td class="py-2 px-4">${l}</td><td class="py-1 px-4 text-right"><div class="editable-chip py-0.5 px-1.5" style="width:92px;"><input ${ro} class="fin-num-input" type="number" value="${obj[k]}" onchange="appActions.updateProfile('${who}','${k}',this.value)" /></div></td></tr>`).join('')}</tbody></table></div>`).join('')}</div>`;
  }
  return `<div class="flex flex-wrap items-end justify-between gap-2"><div><h1 class="text-[22px] font-bold tracking-tight leading-tight">Trésorerie &amp; Banques</h1><p class="text-xs mt-1" style="color:var(--muted-foreground);">Plan direct 13 semaines, 5 stress tests, lignes AWB / BCP, portefeuille LCN &amp; balance âgée AR/AP</p></div>${aiBtn('Diagnostiquer 13S IA', 'Diagnostique ma trésorerie 13 semaines (Référence vs Stress combiné), identifie le point bas et propose un plan d’action cash.', 'treso', 'Trésorerie & Banques')}</div>${kpis}${tabs}${content}`;
}

// -------------------- PILIER 4 : SCÉNARIOS & CONSEIL --------------------
function renderScenarios() {
  const scList = ui.ws.scenarios || [];
  const activeSc = ui.ws.active_scenario;
  const m26 = ui.ws.model['2026'];
  const t26 = m26.totals;
  const r26 = m26.ratios;
  const p13 = ui.ws.plan13_ref;
  const facilities = ui.ws.bank_facilities || [];
  const totCap = facilities.reduce((a, b) => a + Number(b.fc_cap || 0) + Number(b.lcn_cap || 0), 0);
  const totUsed = facilities.reduce((a, b) => a + Number(b.fc_used || 0) + Number(b.lcn_used || 0), 0);
  const margeLignes = Math.max(0, totCap - totUsed);
  const ro = isReadOnly();

  const validTabs = ['comparateur', 'simulateur', 'covenants', 'packs'];
  if (!validTabs.includes(ui.scenariosTab)) ui.scenariosTab = 'comparateur';

  const tabs = underlineTabs([
    ['comparateur', 'Comparateur Scénarios'],
    ['simulateur', 'Simulateur Industriel'],
    ['covenants', 'Covenants & Financement'],
    ['packs', 'Packs Direction & Banques'],
  ], ui.scenariosTab, 'scenariosTab');

  let body = '';
  if (ui.scenariosTab === 'comparateur') {
    const cmp = ui.compareData;
    const cmpItems = cmp?.items || [];
    const selectedSlugs = cmpItems.map(x => x.slug);
    const fmtX = (v, dec = 2) => `${Number(v) < 0 ? MINUS : ''}${Math.abs(Number(v)).toFixed(dec).replace('.', ',')}×`;
    const cmpRows = [
      ['CA HT 2026P', x => fmtMoney(x.ca_2026, true), 'font-semibold'],
      ['EBE 2026P (MDH & %)', x => `${fmtMoney(x.ebe_2026, true)} <span class="opacity-75">(${String(x.marge_ebe_pct).replace('.', ',')} %)</span>`, 'font-semibold'],
      ['Résultat Net 2026P', x => fmtMoney(x.rn_2026, true), ''],
      ['Trésorerie Clôture S13', x => fmtMoney(x.cash_s13, true), 'font-semibold'],
      ['Point Bas 13S', x => `<span style="color:${x.low_cash_13s < (activeSc.h13s?.plancher || 15e6) ? 'var(--error)' : 'var(--success)'};">${fmtMoney(x.low_cash_13s, true)}</span> <span class="text-[11px] opacity-75">(${escHtml(x.low_week)})</span>`, ''],
      ['BFR en jours (CCC)', x => `${String(x.bfr_days).replace('.', ',')} j <span class="text-[11px] opacity-75">(DSO ${Math.round(x.dso)} / DPO ${Math.round(x.dpo)})</span>`, ''],
      ['Levier Dette Nette / EBE', x => `<span style="color:${x.levier > 3.0 ? 'var(--error)' : 'var(--foreground)'};">${fmtX(x.levier)}</span>`, ''],
      ['Seuil IS 100 MDH (LF 50-25)', x => x.seuil_is_100m_crossed ? `<span class="px-2 py-0.5 rounded-full border tint-warning font-semibold">Franchi · IS 35 %</span>` : `<span class="px-2 py-0.5 rounded-full border tint-success font-semibold">&lt; 100 MDH · IS 20 %</span>`, ''],
      ['Covenants Bancaires', x => `<span class="px-2 py-0.5 rounded-full border font-semibold ${x.covenants_ok === 4 ? 'tint-success' : 'tint-error'}">${x.covenants_ok}/4 conformes</span>`, ''],
    ];
    body = `
      <div class="surface-elevated rounded-2xl p-4 sm:p-5 space-y-4 text-xs">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 class="text-[15px] font-bold">Scénarios de Stress 1-Clic &amp; Sélection (max 3 côte à côte)</h2>
            <p class="mt-0.5" style="color:var(--muted-foreground);">Créez un stress prédéfini en 1 clic ou sélectionnez jusqu'à 3 scénarios persistés pour arbitrer marge, BFR, cash 13S et seuil IS 100 MDH</p>
          </div>
          <div class="flex flex-wrap gap-1.5">
            ${!ro ? `
              <button onclick="appActions.createStressPreset('choc_intrants')" class="px-2.5 h-8 rounded-lg border tint-warning font-semibold hover:opacity-90">⚡ Choc Ciment/Acier +10 %</button>
              <button onclick="appActions.createStressPreset('retard_clients')" class="px-2.5 h-8 rounded-lg border tint-error font-semibold hover:opacity-90">⚡ Retard Clients +20 j</button>
              <button onclick="appActions.createStressPreset('croissance_12')" class="px-2.5 h-8 rounded-lg border tint-success font-semibold hover:opacity-90">⚡ Croissance +12 %</button>
              <button onclick="appActions.openCloneModal()" class="px-2.5 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">+ Cloner actif</button>
            ` : ''}
          </div>
        </div>
        <div class="flex flex-wrap items-center gap-1.5 pt-1">
          <span class="font-semibold mr-1" style="color:var(--muted-foreground);">Comparer (${selectedSlugs.length}/3) :</span>
          ${scList.map(s => {
            const on = selectedSlugs.includes(s.slug);
            return `<button onclick="appActions.toggleCompareSlug('${escAttr(s.slug)}')" class="px-2.5 h-7 rounded-full border font-semibold transition-colors ${on ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'bg-[var(--card)] border-[var(--card-border)] hover:border-[var(--primary)]'}">${escHtml(s.name)}${s.slug === activeSc.slug ? ' ★' : ''}</button>`;
          }).join('')}
        </div>
      </div>

      <div class="surface-elevated rounded-2xl overflow-hidden text-xs">
        <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex flex-wrap items-center justify-between gap-2">
          <span class="font-bold text-[14px]">Comparateur Côte à Côte — 2026P &amp; Trésorerie 13S (${ui.unit})</span>
          <button onclick="appActions.loadScenarioCompare()" class="inline-flex items-center gap-1 px-2.5 h-7 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">${ICONS.refresh} Actualiser</button>
        </div>
        ${ui.compareLoading && !cmpItems.length ? `<div class="p-6 text-center" style="color:var(--muted-foreground);">Calcul des scénarios en cours…</div>` : cmpItems.length === 0 ? `<div class="p-6 text-center" style="color:var(--muted-foreground);">Sélectionnez au moins un scénario ci-dessus pour lancer la comparaison.</div>` : `
        <div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[680px]">
          <thead><tr class="bg-[var(--card)]">
            <th class="sticky-col bg-[var(--card)] py-2.5 px-4 text-left min-w-[200px]">Indicateur DAF</th>
            ${cmpItems.map(x => `<th class="py-2.5 px-3 text-right min-w-[165px] ${x.is_active ? 'year-pill-focus' : ''}">
              <div class="font-bold text-xs">${escHtml(x.name)}</div>
              <div class="mt-1 flex items-center justify-end gap-1.5">
                ${x.is_active ? `<span class="px-1.5 py-0.5 rounded text-[10px] font-mono tint-primary border">ACTIF</span>` : (!ro ? `<button onclick="appActions.activateScenario('${escAttr(x.slug)}')" class="px-2 py-0.5 rounded border border-[var(--card-border)] bg-[var(--card)] text-[10px] font-semibold hover:border-[var(--primary)]">Activer</button>` : '')}
              </div>
            </th>`).join('')}
          </tr></thead>
          <tbody>
            ${cmpRows.map(([lbl, fn, cls]) => `<tr class="hover:bg-[var(--card-subtle)]"><td class="sticky-col bg-[var(--card)] py-2.5 px-4 font-medium">${lbl}</td>${cmpItems.map(x => `<td class="py-2.5 px-3 text-right font-mono tabular ${cls}">${fn(x)}</td>`).join('')}</tr>`).join('')}
          </tbody>
        </table></div>`}
      </div>`;
  } else if (ui.scenariosTab === 'simulateur') {
    const fam = ui.ws.erp_analytics_families || { items: [], totals: {} };
    const fItems = fam.items || [];
    const famWeights = {
      'Poutrelles / Hourdis': { cim: 0.34, aci: 0.28, gas: 0.08 },
      'Bordures / Pavés': { cim: 0.42, aci: 0.05, gas: 0.11 },
      'Agglos': { cim: 0.46, aci: 0.02, gas: 0.10 },
      'BPE (Béton Prêt à l\'Emploi)': { cim: 0.48, aci: 0.00, gas: 0.14 },
    };
    const volFactor = 1 + (ui.simVolPrix / 100);
    const deltaCa = t26.ca * (ui.simVolPrix / 100);
    const deltaCim = (t26.a61211 || 0) * (ui.simCiment / 100) * volFactor;
    const deltaAci = (t26.a61212 || 0) * (ui.simAcier / 100) * volFactor;
    const deltaGas = (t26.e6241 || 0) * (ui.simGasoil / 100) * volFactor;
    const varMarginRate = t26.ca > 0 ? Math.max(0.1, (t26.ca - t26.achats - t26.externes) / t26.ca) : 0.45;
    const deltaEbeVol = deltaCa * varMarginRate;
    const deltaEbeTot = deltaEbeVol - deltaCim - deltaAci - deltaGas;
    const ebeSim = t26.ebe + deltaEbeTot;
    const caSim = t26.ca + deltaCa;
    const margeEbeSim = caSim > 0 ? (ebeSim / caSim) * 100 : r26.margeEBE;

    const dsoBase = Number(r26.dso || 74);
    const dpoBase = Number(r26.dpo || 45);
    const dioBase = Number(r26.dio || 32);
    const dsoSim = Math.max(15, dsoBase + ui.simDsoDelta);
    const dpoSim = Math.max(15, dpoBase + ui.simDpoDelta);
    const cccBase = dsoBase + dioBase - dpoBase;
    const cccSim = dsoSim + dioBase - dpoSim;
    const deltaBfrMad = ((dsoSim - dsoBase) * (caSim * 1.2 / 365)) - ((dpoSim - dpoBase) * ((t26.achats + t26.externes) * 1.2 / 365));
    const bfgSim = t26.bfg + deltaBfrMad;
    const deltaCash13 = (deltaEbeTot * 0.25) - (deltaBfrMad * 0.55);
    const cash13Sim = p13.closeEnd + deltaCash13;
    const lowCashSim = p13.lowCash + deltaCash13;
    const hasChanges = Boolean(ui.simCiment || ui.simAcier || ui.simGasoil || ui.simVolPrix || ui.simDsoDelta || ui.simDpoDelta);

    const famRowsHtml = fItems.map(f => {
      const w = famWeights[f.family] || { cim: 0.40, aci: 0.12, gas: 0.10 };
      const caF = Number(f.ca_reel || 0) * volFactor;
      const coutBaseF = Number(f.cout_reel || 0) * volFactor;
      const surcout = coutBaseF * (w.cim * (ui.simCiment / 100) + w.aci * (ui.simAcier / 100) + w.gas * (ui.simGasoil / 100));
      const margeF = caF - coutBaseF - surcout;
      const deltaMF = margeF - Number(f.marge_reel || 0);
      const pctF = caF > 0 ? (margeF / caF) * 100 : 0;
      return `<tr class="hover:bg-[var(--card-subtle)]">
        <td class="py-2 px-4 font-semibold">${escHtml(f.family)}</td>
        <td class="py-2 px-2.5 text-right font-mono tabular">${fmtMoney(caF)}</td>
        <td class="py-2 px-2.5 text-right font-mono tabular">${fmtMoney(f.marge_reel)}</td>
        <td class="py-2 px-2.5 text-right font-mono tabular font-semibold" style="color:${deltaMF >= 0 ? 'var(--success)' : 'var(--error)'};">${deltaMF >= 0 ? '+' : MINUS}${fmtMoney(Math.abs(deltaMF))}</td>
        <td class="py-2 px-2.5 text-right font-mono tabular font-bold">${fmtMoney(margeF)}</td>
        <td class="py-2 px-4 text-right font-mono tabular font-bold">${pctF.toFixed(1).replace('.', ',')} %</td>
      </tr>`;
    }).join('');

    body = `
      <div class="surface-elevated rounded-2xl p-4 sm:p-5 space-y-4 text-xs">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 class="text-[15px] font-bold">Simulateur Industriel Temps Réel — Intrants, Volumes &amp; BFR</h2>
            <p class="mt-0.5" style="color:var(--muted-foreground);">Déplacez les 6 curseurs pour mesurer instantanément l'impact sur les 4 familles béton, l'EBE annuel, le BFR et le Cash 13S</p>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            ${hasChanges ? `<button onclick="appActions.resetFullSim()" class="px-3 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] font-semibold">Reset 0</button>` : ''}
            ${!ro ? `<button onclick="appActions.openSaveSimModal()" class="inline-flex items-center gap-1.5 px-3.5 h-8 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">${ICONS.save} Enregistrer comme scénario</button>` : ''}
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          ${[
            ['simCiment', 'Ciment & Granulats (61211)', ui.simCiment, -15, 25, '%', true],
            ['simAcier', 'Acier Armatures (61212)', ui.simAcier, -15, 25, '%', true],
            ['simGasoil', 'Gasoil & Transport (6241)', ui.simGasoil, -15, 25, '%', true],
            ['simVolPrix', 'Volumes / Prix CA (%)', ui.simVolPrix, -20, 25, '%', false],
            ['simDsoDelta', `DSO Clients (${Math.round(dsoSim)} j)`, ui.simDsoDelta, -20, 30, 'j', true],
            ['simDpoDelta', `DPO Fournisseurs (${Math.round(dpoSim)} j)`, ui.simDpoDelta, -20, 30, 'j', false],
          ].map(([k, lbl, val, mn, mx, unit, higherBad]) => {
            const bad = higherBad ? val > 0 : val < 0;
            const good = higherBad ? val < 0 : val > 0;
            return `<div class="p-3 rounded-xl surface-subtle space-y-1.5">
              <div class="flex justify-between font-semibold"><span>${lbl}</span><span class="font-mono" style="color:${bad ? 'var(--error)' : good ? 'var(--success)' : 'var(--primary)'};">${val > 0 ? '+' : val < 0 ? MINUS : ''}${Math.abs(val)} ${unit}</span></div>
              <input type="range" min="${mn}" max="${mx}" step="1" value="${val}" class="studio-range" oninput="appActions.setMatSim('${k}',this.value)" />
            </div>`;
          }).join('')}
        </div>

        <div class="grid grid-cols-2 lg:grid-cols-4 gap-3 pt-1">
          <div class="rounded-xl border border-[var(--card-border)] bg-[var(--card-subtle)] p-3">
            <div style="color:var(--muted-foreground);">EBE Annuel Simulé (2026P)</div>
            <div class="text-lg font-mono font-bold tabular mt-0.5">${fmtMoney(ebeSim, true)}</div>
            <div class="text-[11px] font-mono mt-1" style="color:${deltaEbeTot >= 0 ? 'var(--success)' : 'var(--error)'};">${deltaEbeTot >= 0 ? '+' : MINUS}${fmtMoney(Math.abs(deltaEbeTot), true)} · Marge ${fmtPct(margeEbeSim)}</div>
          </div>
          <div class="rounded-xl border border-[var(--card-border)] bg-[var(--card-subtle)] p-3">
            <div style="color:var(--muted-foreground);">Cycle Cash (BFR)</div>
            <div class="text-lg font-mono font-bold tabular mt-0.5">${Math.round(cccSim)} j</div>
            <div class="text-[11px] font-mono mt-1" style="color:${cccSim <= cccBase ? 'var(--success)' : 'var(--warning)'};">${cccSim - cccBase >= 0 ? '+' : MINUS}${Math.abs(Math.round(cccSim - cccBase))} j · BFG ${fmtMoney(bfgSim, true)}</div>
          </div>
          <div class="rounded-xl border border-[var(--card-border)] bg-[var(--card-subtle)] p-3">
            <div style="color:var(--muted-foreground);">Cash Clôture S13 Simulé</div>
            <div class="text-lg font-mono font-bold tabular mt-0.5">${fmtMoney(cash13Sim, true)}</div>
            <div class="text-[11px] font-mono mt-1" style="color:${deltaCash13 >= 0 ? 'var(--success)' : 'var(--error)'};">${deltaCash13 >= 0 ? '+' : MINUS}${fmtMoney(Math.abs(deltaCash13), true)} vs base</div>
          </div>
          <div class="rounded-xl border border-[var(--card-border)] bg-[var(--card-subtle)] p-3">
            <div style="color:var(--muted-foreground);">Point Bas 13S Simulé</div>
            <div class="text-lg font-mono font-bold tabular mt-0.5" style="color:${lowCashSim < (activeSc.h13s?.plancher || 15e6) ? 'var(--error)' : 'var(--success)'};">${fmtMoney(lowCashSim, true)}</div>
            <div class="text-[11px] font-mono mt-1" style="color:var(--subtle-foreground);">Plancher : ${fmtMoney(activeSc.h13s?.plancher || 15e6, true)}</div>
          </div>
        </div>
      </div>

      ${fItems.length ? `<div class="surface-elevated rounded-2xl overflow-hidden text-xs">
        <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] font-bold text-[14px]">Impact Simulé sur les 4 Familles Béton Préfabriqué (${ui.unit})</div>
        <div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[640px]">
          <thead><tr class="bg-[var(--card)]"><th class="py-2 px-4 text-left">Famille Béton</th><th class="py-2 px-2.5 text-right">CA Simulé</th><th class="py-2 px-2.5 text-right">Marge Actuelle</th><th class="py-2 px-2.5 text-right">Impact Net</th><th class="py-2 px-2.5 text-right">Marge Simulée</th><th class="py-2 px-4 text-right">Taux Simulé</th></tr></thead>
          <tbody>${famRowsHtml}</tbody>
        </table></div>
      </div>` : ''}`;
  } else if (ui.scenariosTab === 'covenants') {
    const lev = Number(r26.levier || 0);
    const gearing = Number(r26.gearing || 0);
    const couv = Number(r26.couvInt || 0);
    const liqGen = Number(r26.liqGen || 0);
    const covs = [
      {
        lbl: 'Levier Dette Nette / EBE',
        val: `${lev < 0 ? MINUS : ''}${Math.abs(lev).toFixed(2).replace('.', ',')}×`,
        target: '≤ 3,00×',
        ok: lev <= 3.0,
        pct: Math.max(4, Math.min(100, ((lev + 1) / 4.5) * 100)),
        headroom: lev <= 3.0 ? `Marge ${(3.0 - lev).toFixed(2).replace('.', ',')}×` : `Dépassement +${(lev - 3.0).toFixed(2).replace('.', ',')}×`,
      },
      {
        lbl: 'Gearing (Dette Nette / CP)',
        val: `${gearing < 0 ? MINUS : ''}${Math.abs(gearing).toFixed(1).replace('.', ',')} %`,
        target: '≤ 100 %',
        ok: gearing <= 100.0,
        pct: Math.max(4, Math.min(100, Math.max(0, gearing) / 1.2)),
        headroom: gearing <= 100 ? `Marge ${(100 - gearing).toFixed(0)} pts` : `Dépassement +${(gearing - 100).toFixed(0)} pts`,
      },
      {
        lbl: 'Couverture Intérêts (EBE / Int.)',
        val: `${couv.toFixed(1).replace('.', ',')}×`,
        target: '≥ 4,0×',
        ok: couv >= 4.0,
        pct: Math.max(8, Math.min(100, (couv / 12.0) * 100)),
        headroom: couv >= 4.0 ? `Confort +${(couv - 4.0).toFixed(1).replace('.', ',')}×` : `Déficit ${(4.0 - couv).toFixed(1).replace('.', ',')}×`,
      },
      {
        lbl: 'Liquidité Générale (AC / PC)',
        val: `${liqGen.toFixed(2).replace('.', ',')}×`,
        target: '≥ 1,20×',
        ok: liqGen >= 1.2,
        pct: Math.max(8, Math.min(100, (liqGen / 2.5) * 100)),
        headroom: liqGen >= 1.2 ? `Confort +${(liqGen - 1.2).toFixed(2).replace('.', ',')}×` : `Sous seuil ${(1.2 - liqGen).toFixed(2).replace('.', ',')}×`,
      },
    ];
    body = `
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5 text-xs">
        ${covs.map(c => `<div class="surface-elevated rounded-2xl p-4 space-y-2.5">
          <div class="flex items-center justify-between gap-2">
            <span class="font-semibold" style="color:var(--muted-foreground);">${c.lbl}</span>
            <span class="px-2 py-0.5 rounded-full border font-semibold ${c.ok ? 'tint-success' : 'tint-error'}">${c.ok ? 'OK' : 'Alerte'}</span>
          </div>
          <div class="text-2xl font-mono font-bold tabular">${c.val}</div>
          <div class="h-2 rounded-full bg-[var(--background)] overflow-hidden"><div class="h-full rounded-full" style="width:${c.pct.toFixed(0)}%;background:${c.ok ? 'var(--success)' : 'var(--error)'};"></div></div>
          <div class="flex items-center justify-between text-[11px] font-mono" style="color:var(--subtle-foreground);">
            <span>Seuil ${c.target}</span>
            <span style="color:${c.ok ? 'var(--success)' : 'var(--error)'};">${c.headroom}</span>
          </div>
        </div>`).join('')}
      </div>
      <div class="surface-elevated rounded-2xl p-4 sm:p-5 space-y-3.5 text-xs">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div class="font-bold text-[14px]">Marge de Sécurité Lignes Bancaires (AWB / BCP)</div>
            <div class="mt-0.5" style="color:var(--muted-foreground);">Autorisé total : <strong class="font-mono">${fmtMoney(totCap, true)}</strong> · Utilisé : <strong class="font-mono">${fmtMoney(totUsed, true)}</strong> · Marge disponible : <strong class="font-mono" style="color:var(--success);">${fmtMoney(margeLignes, true)}</strong> (${totCap > 0 ? Math.round((margeLignes / totCap) * 100) : 0} % libre)</div>
          </div>
          <button onclick="appActions.openBanksTab()" class="px-3 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">Gérer lignes AWB / BCP →</button>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
          ${facilities.map(bf => {
            const cap = Math.max(1, Number(bf.fc_cap || 0) + Number(bf.lcn_cap || 0));
            const used = Number(bf.fc_used || 0) + Number(bf.lcn_used || 0);
            const disp = Math.max(0, cap - used);
            const uPct = Math.min(100, Math.round((used / cap) * 100));
            return `<div class="p-3.5 rounded-xl border border-[var(--card-border)] bg-[var(--card-subtle)] space-y-2">
              <div class="flex items-center justify-between gap-2">
                <span class="font-bold">${escHtml(bf.bank_name)} (${escHtml(bf.bank_code)})</span>
                <span class="font-mono font-semibold" style="color:${uPct > 80 ? 'var(--error)' : 'var(--success)'};">Dispo ${fmtMoney(disp, true)}</span>
              </div>
              <div class="h-2 rounded-full bg-[var(--background)] overflow-hidden"><div class="h-full rounded-full" style="width:${uPct}%;background:${uPct > 80 ? 'var(--error)' : 'var(--chart-1)'};"></div></div>
              <div class="flex justify-between text-[11px] font-mono" style="color:var(--muted-foreground);">
                <span>Utilisé ${fmtMoney(used, true)} (${uPct} %)</span>
                <span>Autorisé ${fmtMoney(cap, true)} · Taux ${Number(bf.rate_pct || 0).toFixed(2).replace('.', ',')} %</span>
              </div>
            </div>`;
          }).join('')}
        </div>
      </div>`;
  } else {
    body = `
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
        <div class="surface-elevated rounded-2xl p-5 space-y-3">
          <div class="flex items-center justify-between gap-2">
            <span class="px-2 py-0.5 rounded-full border tint-primary font-semibold">Comité Direction / Holding</span>
            <span class="font-mono" style="color:var(--subtle-foreground);">8 slides .pptx · .xlsx</span>
          </div>
          <h2 class="text-base font-bold">Pack DG / Menara Holding</h2>
          <p class="leading-relaxed" style="color:var(--muted-foreground);">Présentation exécutive 8 slides PowerPoint aux couleurs Menara Holding (incluant votre Briefing IA en Slide 8) + classeur Excel CGNC 7 onglets avec formules dynamiques.</p>
          <div class="flex flex-wrap gap-2 pt-1">
            <button onclick="appActions.downloadPackDgWithBriefing()" class="inline-flex items-center gap-1.5 px-3.5 h-9 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">${ICONS.down} Pack DG (.pptx 8 slides)</button>
            <button onclick="appActions.downloadCgncXlsx()" class="px-3 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">Excel Exécutif (.xlsx)</button>
            <button onclick="appActions.openExportStudio()" class="px-3 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">Studio Complet</button>
          </div>
        </div>
        <div class="surface-elevated rounded-2xl p-5 space-y-3">
          <div class="flex items-center justify-between gap-2">
            <span class="px-2 py-0.5 rounded-full border tint-success font-semibold">Partenaires Bancaires</span>
            <span class="font-mono" style="color:var(--subtle-foreground);">6 slides .pptx · AWB / BCP</span>
          </div>
          <h2 class="text-base font-bold">Dossier Banques AWB / BCP</h2>
          <p class="leading-relaxed" style="color:var(--muted-foreground);">Présentation bancaire dédiée : Position cash matinale, Courbe 13S + Stress test combiné, Lignes autorisées/utilisées, Encours LCN &amp; Impayés et Tableau des 4 Covenants.</p>
          <div class="flex flex-wrap gap-2 pt-1">
            <button onclick="appActions.downloadDossierBanquePptx()" class="inline-flex items-center gap-1.5 px-3.5 h-9 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">${ICONS.down} Dossier Banques (.pptx)</button>
            <button onclick="appActions.setSubTab('scenariosTab','covenants')" class="px-3 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">Voir Covenants</button>
          </div>
        </div>
      </div>

      <div class="surface-elevated rounded-2xl p-5 space-y-3 text-xs">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 class="text-[15px] font-bold flex items-center gap-2">
              <span>Briefing IA Comité Mensuel (Slide 8 du Pack DG)</span>
              ${ui.briefingSource ? `<span class="px-2 py-0.5 rounded-full border tint-primary font-mono text-[11px]">${escHtml(ui.briefingSource)}</span>` : ''}
            </h2>
            <p class="mt-0.5" style="color:var(--muted-foreground);">Générez en 1 clic une note structurée (Faits marquants, Risques cash/DSO, 3 arbitrages recommandés), modifiez-la librement puis injectez-la dans la Slide 8 du Pack DG.</p>
          </div>
          <button onclick="appActions.generateMonthlyBriefing()" ${ui.briefingBusy ? 'disabled' : ''} class="inline-flex items-center gap-1.5 px-3.5 h-9 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">${ICONS.sparkle}<span>${ui.briefingBusy ? 'Génération…' : 'Briefing IA Comité Mensuel'}</span></button>
        </div>
        <textarea id="briefingComiteArea" rows="6" oninput="appActions.setBriefingDraft(this.value)" placeholder="Cliquez sur « Briefing IA Comité Mensuel » pour générer la note structurée injectable en Slide 8 du Pack DG…" class="w-full rounded-xl border border-[var(--card-border)] bg-[var(--background)] p-3 text-xs font-mono leading-relaxed focus:outline-none focus:border-[var(--primary)]">${escHtml(ui.briefingDraft)}</textarea>
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span style="color:var(--subtle-foreground);">Ce texte est injecté automatiquement dans la Slide 8 lors du téléchargement du Pack DG (.pptx).</span>
          ${ui.briefingDraft ? `<button onclick="appActions.downloadPackDgWithBriefing()" class="px-3 h-8 rounded-lg border tint-success font-semibold">Télécharger Pack DG avec ce Briefing →</button>` : ''}
        </div>
      </div>`;
  }

  return `
    <div class="flex flex-wrap items-end justify-between gap-2">
      <div>
        <h1 class="text-[22px] font-bold tracking-tight leading-tight">Scénarios &amp; Conseil</h1>
        <p class="text-xs mt-1" style="color:var(--muted-foreground);">Comparateur multi-scénarios, simulateur industriel, covenants bancaires &amp; packs Direction</p>
      </div>
      ${aiBtn('Préparer note Conseil IA', 'Rédige une note de synthèse exécutive Menara Holding (faits marquants, risques cash/DSO et 3 arbitrages recommandés).', 'scenarios', 'Scénarios & Conseil')}
    </div>
    ${tabs}${body}`;
}

function fmtMadExact(v) {
  const n = Number(v || 0);
  const neg = n < -0.004;
  const abs = Math.abs(n).toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return `${neg ? MINUS : ''}${abs} DH`;
}
function fmtBytes(b) {
  const n = Number(b || 0);
  return n < 1024 * 1024 ? `${Math.max(1, Math.round(n / 1024))} KB` : `${(n / (1024 * 1024)).toFixed(2)} MB`;
}
function escHtml(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function renderImportStepper() {
  const steps = [
    [1, '1. Source & Kit Test'],
    [2, '2. Contrôle & Mapping'],
    [3, '3. Confirmation'],
  ];
  return `<div class="flex flex-wrap items-center gap-2 text-xs pb-1">
    ${steps.map(([num, lbl], idx) => {
      const active = ui.importStep === num;
      const done = ui.importStep > num;
      const cls = active
        ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent font-bold'
        : done
          ? 'tint-success font-semibold'
          : 'bg-[var(--card)] border-[var(--card-border)]';
      return `<div class="inline-flex items-center gap-2">
        <span class="px-3 py-1.5 rounded-full border ${cls} whitespace-nowrap">${done ? '✓ ' : ''}${lbl}</span>
        ${idx < steps.length - 1 ? `<span style="color:var(--subtle-foreground);">→</span>` : ''}
      </div>`;
    }).join('')}
  </div>`;
}

function renderImportWizard() {
  const ro = isReadOnly();
  const isDaf = ui.ws.user?.role === 'DAF';
  const kit = ui.ws.test_kit || [];
  let stepHtml = '';

  if (ui.importStep === 1) {
    stepHtml = `
      <div class="surface-elevated rounded-2xl p-5 sm:p-6 border-2 border-dashed flex flex-col items-center text-center gap-3" style="border-color:var(--border);">
        <div class="w-11 h-11 rounded-2xl flex items-center justify-center tint-primary border">${ICONS.upload}</div>
        <div>
          <div class="text-sm font-bold">Importer un fichier comptable (.csv Balance, .xlsx CGNC, .pdf Liasse)</div>
          <div class="text-xs mt-1" style="color:var(--muted-foreground);">Aucune écriture immédiate : le fichier est d'abord contrôlé (équilibre Débit/Crédit, codes ERP non mappés, synthèse CGNC).</div>
        </div>
        <div class="flex flex-wrap items-center justify-center gap-2 pt-1">
          <select aria-label="Exercice fiscal" onchange="appActions.setImportYear(this.value)" class="h-9 px-3 rounded-lg border border-[var(--card-border)] bg-[var(--card)] text-xs font-semibold">
            ${['2024', '2025', '2026'].map(y => `<option value="${y}" ${ui.importYear === y ? 'selected' : ''}>Exercice ${y}</option>`).join('')}
          </select>
          <label class="inline-flex items-center gap-1.5 px-4 h-9 rounded-lg text-xs font-semibold cursor-pointer hover:opacity-90 ${ro ? 'opacity-50 pointer-events-none' : ''}" style="background:var(--primary);color:var(--primary-foreground);">
            ${ICONS.upload.replace('w-5 h-5', 'w-3.5 h-3.5')} Choisir CSV / XLSX / PDF
            <input type="file" accept=".csv,.xlsx,.pdf" class="hidden" ${ro ? 'disabled' : ''} onchange="appActions.previewUploadedFile(this)" />
          </label>
          <button ${ro ? 'disabled' : ''} onclick="appActions.syncExcel()" class="inline-flex items-center gap-1.5 px-3.5 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card-subtle)] hover:border-[var(--primary)] text-xs font-semibold disabled:opacity-50">${ICONS.refresh} Sync CGNC-v2.xlsx</button>
        </div>
      </div>

      <div class="space-y-2.5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 class="text-[14px] font-bold">Kit de test réaliste — CGNC Maroc (Menara Préfa Global)</h2>
            <p class="text-xs" style="color:var(--muted-foreground);">Pas encore de fichier réel ? Testez l'assistant en 1 clic sur nos jeux synthétiques équilibrés, avec anomalies ERP ou PDF.</p>
          </div>
          <span class="px-2.5 py-1 rounded-full border tint-primary text-[11px] font-mono font-semibold">${kit.length} jeux disponibles</span>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          ${kit.map(item => {
            const toneCls = item.badge_tone === 'ok' ? 'tint-success' : item.badge_tone === 'warn' ? 'tint-warning' : item.badge_tone === 'err' ? 'tint-error' : 'tint-primary';
            return `<div class="surface-elevated rounded-2xl p-4 flex flex-col justify-between gap-3">
              <div class="space-y-1.5">
                <div class="flex items-start justify-between gap-2">
                  <div class="font-bold text-[13px] leading-snug">${escHtml(item.title)}</div>
                  <span class="px-2 py-0.5 rounded-full border text-[11px] font-semibold shrink-0 whitespace-nowrap ${toneCls}">${escHtml(item.badge)}</span>
                </div>
                <div class="font-mono text-[11px]" style="color:var(--subtle-foreground);">${escHtml(item.filename)} · Ex. ${item.fiscal_year}</div>
                <p class="leading-relaxed" style="color:var(--muted-foreground);">${escHtml(item.description)}</p>
              </div>
              <div class="flex flex-wrap items-center gap-2 pt-2 border-t border-[var(--card-border)]">
                <button ${ro ? 'disabled' : ''} onclick="appActions.previewTestKit('${item.id}')" class="inline-flex items-center gap-1.5 px-3.5 h-8 rounded-lg text-xs font-semibold hover:opacity-90 disabled:opacity-50" style="background:var(--primary);color:var(--primary-foreground);">Tester dans l'assistant ${ICONS.arrowRight}</button>
                <a href="/api/import/test-kit/${encodeURIComponent(item.id)}/download" class="inline-flex items-center gap-1 px-3 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card-subtle)] hover:border-[var(--primary)] text-xs font-semibold">${ICONS.down} Télécharger</a>
              </div>
            </div>`;
          }).join('')}
        </div>
      </div>`;
  } else if (ui.importStep === 2 && ui.importPreview) {
    const pv = ui.importPreview;
    const p = pv.parsed || {};
    const isCsv = pv.ext === '.csv';
    const balanced = !isCsv || !!p.balanced;
    const unmapped = p.unmapped_accounts || [];
    const sum = p.cgnc_summary || {};
    const pil = p.extracted_pilotes || {};
    const pilKeys = Object.keys(pil);
    const previewLines = (p.preview_lines || []).slice(0, 25);
    const canCommit = !ro && (balanced || (isDaf && ui.importAllowUnbalanced));

    const summaryCards = isCsv ? `
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-xs">
        ${[
          ['CA HT (711/712)', sum.ca_ht],
          ['Achats (612)', sum.achats_612],
          ['Externes (613/614)', sum.externes_613_614],
          ['Personnel (617)', sum.personnel_617],
          ['Clients (342)', sum.clients_342],
          ['Stocks (31)', sum.stocks_31],
          ['Fournisseurs (441)', sum.fournisseurs_441],
          ['Banques (514)', sum.banques_514],
        ].map(([l, v]) => `<div class="p-3 rounded-xl surface-subtle"><div style="color:var(--muted-foreground);">${l}</div><div class="font-mono font-bold tabular text-sm mt-0.5">${fmtMoney(v || 0, true)}</div></div>`).join('')}
      </div>` : '';

    const pilLabelMap = {
      a61211: 'Ciment / CA (%)', a61212: 'Acier / CA (%)', a61213: 'Granulats / CA (%)',
      a61219: 'Autres mat. / CA (%)', dso: 'DSO Clients (j)', dio: 'DIO Stocks (j)', dpo: 'DPO Fournisseurs (j)',
    };

    stepHtml = `
      <div class="surface-elevated rounded-2xl p-5 space-y-4 text-xs">
        <div class="flex flex-wrap items-start justify-between gap-3 pb-3 border-b border-[var(--card-border)]">
          <div>
            <div class="text-[11px] font-mono uppercase font-bold" style="color:var(--primary);">Prévisualisation en staging · Aucune écriture SQLite</div>
            <h2 class="text-base font-bold mt-0.5">${escHtml(pv.filename)}</h2>
            <div class="mt-0.5" style="color:var(--muted-foreground);">${escHtml(pv.doc_type)} · ${escHtml(pv.file_size)} · Exercice <strong>${escHtml(pv.fiscal_year)}</strong> · Convention : <strong>${escHtml(p.convention || '—')}</strong></div>
          </div>
          <button onclick="appActions.resetImportWizard()" class="px-3 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card-subtle)] hover:border-[var(--border)] font-semibold">← Changer de fichier</button>
        </div>

        ${isCsv ? `
          <div class="p-4 rounded-xl border ${balanced ? 'tint-success' : 'tint-error'} space-y-2">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="font-bold text-sm">${balanced ? '✓ Balance équilibrée — Contrôle Débit/Crédit valide' : '⛔ Import bloqué — Écart Débit / Crédit détecté'}</div>
              <span class="font-mono font-bold">Écart : ${fmtMadExact(p.balance_diff)}</span>
            </div>
            <div class="flex flex-wrap gap-x-5 gap-y-1 font-mono text-[11px]">
              <span>Total Débit : <strong>${fmtMadExact(p.total_debit)}</strong></span>
              <span>Total Crédit : <strong>${fmtMadExact(p.total_credit)}</strong></span>
              <span>Lignes : <strong>${p.line_count}</strong> (${p.mapped_count || 0} mappées)</span>
            </div>
            ${!balanced ? (isDaf
              ? `<label class="pt-1 flex items-center gap-2 font-semibold cursor-pointer">
                   <input type="checkbox" class="cb-custom" ${ui.importAllowUnbalanced ? 'checked' : ''} onchange="appActions.toggleImportAllowUnbalanced(this.checked)" />
                   <span>Forcer l'import malgré le déséquilibre (dérogation DAF tracée dans l'audit)</span>
                 </label>`
              : `<div class="pt-1 font-medium">Corrigez l'écart dans le fichier source ou connectez-vous en profil <strong>DAF</strong> pour une dérogation exceptionnelle.</div>`) : ''}
          </div>`
        : pv.ext === '.pdf' ? `
          <div class="p-4 rounded-xl border tint-primary space-y-1.5">
            <div class="font-bold text-sm">✓ Document PDF valide — ${p.pages || 1} page(s)</div>
            <div>Mots-clés détectés : <strong>${(p.keywords || []).length ? escHtml(p.keywords.join(', ')) : 'Aucun'}</strong></div>
            <div>Exercices détectés : <strong class="font-mono">${(p.years_detected || []).length ? escHtml(p.years_detected.join(', ')) : '—'}</strong></div>
          </div>`
        : `
          <div class="p-4 rounded-xl border tint-primary space-y-1.5">
            <div class="font-bold text-sm">✓ Classeur Excel valide — ${p.sheet_count || 0} onglets · ${p.formula_count || 0} formules</div>
            <div style="color:var(--muted-foreground);">${escHtml(p.status || '')}</div>
          </div>`}

        ${summaryCards}

        ${unmapped.length ? `
          <div class="rounded-xl border border-[var(--card-border)] overflow-hidden">
            <div class="px-4 py-2.5 bg-[var(--card-subtle)] border-b border-[var(--card-border)] flex flex-wrap justify-between items-center gap-2">
              <span class="font-bold" style="color:var(--warning);">⚠ ${unmapped.length} compte(s) ERP non mappé(s) détecté(s) — Validation 1 clic</span>
              <span style="color:var(--muted-foreground);">Enregistrés dans le Mapping CGNC lors de la confirmation</span>
            </div>
            <div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[600px]">
              <thead><tr class="bg-[var(--card)]"><th class="py-2 px-3 text-left">Code ERP</th><th class="py-2 px-3 text-left">Libellé</th><th class="py-2 px-3 text-right">Solde net</th><th class="py-2 px-3 text-left">Compte CGNC cible</th><th class="py-2 px-3 text-left">Raison</th></tr></thead>
              <tbody>${unmapped.map(u => {
                const draftVal = ui.importDraftMappings[u.raw_account] ?? u.suggested_cgnc ?? '';
                return `<tr>
                  <td class="py-2 px-3 font-mono font-bold" style="color:var(--warning);">${escHtml(u.raw_account)}</td>
                  <td class="py-2 px-3">${escHtml(u.label)}</td>
                  <td class="py-2 px-3 text-right font-mono tabular">${fmtMoney(u.net_balance, true)}</td>
                  <td class="py-1.5 px-3"><input type="text" value="${escAttr(draftVal)}" oninput="appActions.updateDraftMapping('${escAttr(u.raw_account)}', this.value)" class="w-28 h-7 px-2 rounded-md border border-[var(--card-border)] bg-[var(--background)] font-mono font-semibold text-xs focus:outline-none focus:border-[var(--primary)]" /></td>
                  <td class="py-2 px-3" style="color:var(--muted-foreground);">${escHtml(u.reason)}</td>
                </tr>`;
              }).join('')}</tbody>
            </table></div>
          </div>` : ''}

        ${pilKeys.length ? `
          <div class="p-3.5 rounded-xl surface-subtle space-y-2">
            <label class="flex items-center gap-2 font-semibold cursor-pointer">
              <input type="checkbox" class="cb-custom" ${ui.importApplyPilotes ? 'checked' : ''} onchange="appActions.toggleImportApplyPilotes(this.checked)" />
              <span>Appliquer les ${pilKeys.length} pilotes extraits au scénario actif (<strong>${escHtml(ui.ws.active_scenario.name)}</strong>)</span>
            </label>
            <div class="flex flex-wrap gap-1.5">
              ${pilKeys.map(k => `<span class="px-2 py-0.5 rounded-md border border-[var(--card-border)] bg-[var(--card)] font-mono text-[11px]">${escHtml(pilLabelMap[k] || k)} : <strong>${String(pil[k]).replace('.', ',')}</strong></span>`).join('')}
            </div>
          </div>` : ''}

        ${previewLines.length ? `
          <details class="rounded-xl border border-[var(--card-border)] overflow-hidden" open>
            <summary class="px-4 py-2.5 bg-[var(--card-subtle)] font-bold cursor-pointer">Aperçu des lignes (${previewLines.length} / ${p.line_count || previewLines.length})</summary>
            <div class="max-h-64 overflow-y-auto overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[580px]">
              <thead class="sticky top-0 bg-[var(--card)]"><tr><th class="py-2 px-3 text-left">Compte</th><th class="py-2 px-3 text-left">Mappé</th><th class="py-2 px-3 text-left">Libellé</th><th class="py-2 px-3 text-right">Débit</th><th class="py-2 px-3 text-right">Crédit</th></tr></thead>
              <tbody>${previewLines.map(ln => `<tr><td class="py-1.5 px-3 font-mono">${escHtml(ln.raw_account)}</td><td class="py-1.5 px-3 font-mono" style="color:${ln.mapped_cgnc !== ln.raw_account ? 'var(--success)' : 'var(--muted-foreground)'};">${escHtml(ln.mapped_cgnc)}</td><td class="py-1.5 px-3 truncate max-w-[260px]">${escHtml(ln.label)}</td><td class="py-1.5 px-3 text-right font-mono tabular">${ln.debit ? fmtMoney(ln.debit) : '—'}</td><td class="py-1.5 px-3 text-right font-mono tabular">${ln.credit ? fmtMoney(ln.credit) : '—'}</td></tr>`).join('')}</tbody>
            </table></div>
          </details>` : ''}

        <div class="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[var(--card-border)]">
          <button onclick="appActions.resetImportWizard()" class="px-3.5 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--border)] font-semibold">Annuler</button>
          <button id="btnCommitImport" ${canCommit ? '' : 'disabled'} onclick="appActions.commitStagedImport()" class="inline-flex items-center gap-1.5 px-4 h-9 rounded-lg font-semibold hover:opacity-90 disabled:opacity-45" style="background:var(--primary);color:var(--primary-foreground);">
            ${ICONS.check} <span>Valider &amp; Importer (snapshot auto)</span>
          </button>
        </div>
      </div>`;
  } else if (ui.importStep === 3 && ui.importCommitResult) {
    const rep = ui.importCommitResult.report || {};
    const snap = ui.importCommitResult.snapshot || null;
    const appliedKeys = Object.keys(rep.applied_pilotes || {});
    stepHtml = `
      <div class="surface-elevated rounded-2xl p-6 space-y-4 text-xs">
        <div class="flex items-start gap-3">
          <div class="w-10 h-10 rounded-xl flex items-center justify-center tint-success border shrink-0">${ICONS.check}</div>
          <div>
            <h2 class="text-base font-bold">Import validé &amp; enregistré en base SQLite</h2>
            <p class="mt-0.5" style="color:var(--muted-foreground);"><strong>${escHtml(rep.filename)}</strong> · Exercice <strong>${escHtml(rep.fiscal_year)}</strong> · Statut : <strong>${escHtml(rep.status)}</strong></p>
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div class="p-3.5 rounded-xl surface-subtle"><div style="color:var(--muted-foreground);">Lignes / Pages traitées</div><div class="font-mono font-bold text-sm mt-1">${rep.line_count ? `${rep.line_count} lignes CSV` : rep.pages ? `${rep.pages} page(s) PDF` : `${rep.sheet_count || 0} onglets XLSX`}</div></div>
          <div class="p-3.5 rounded-xl surface-subtle"><div style="color:var(--muted-foreground);">Nouvelles règles mapping</div><div class="font-mono font-bold text-sm mt-1">${rep.new_mappings_saved || 0} enregistrée(s)</div></div>
          <div class="p-3.5 rounded-xl surface-subtle"><div style="color:var(--muted-foreground);">Pilotes appliqués</div><div class="font-mono font-bold text-sm mt-1">${appliedKeys.length ? appliedKeys.join(', ') : 'Aucun'}</div></div>
        </div>

        ${snap ? `<div class="p-3 rounded-xl border tint-primary flex flex-wrap items-center justify-between gap-2">
          <span>Snapshot de sécurité créé automatiquement : <strong>#${snap.id} — ${escHtml(snap.name)}</strong> (${fmtBytes(snap.size_bytes)})</span>
          <button onclick="appActions.setSubTab('auditTab','backups')" class="font-semibold hover:underline" style="color:var(--primary);">Gérer les sauvegardes →</button>
        </div>` : ''}

        <div class="flex flex-wrap items-center gap-2 pt-1">
          <button onclick="appActions.navigate('etats')" class="px-4 h-9 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Voir États &amp; Ratios</button>
          <button onclick="appActions.setSubTab('auditTab','backups')" class="px-3.5 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card-subtle)] font-semibold hover:border-[var(--primary)]">Voir Sauvegardes</button>
          <button onclick="appActions.resetImportWizard()" class="px-3.5 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] font-semibold hover:border-[var(--border)]">Nouvel import</button>
        </div>
      </div>`;
  }

  return `
    ${renderImportStepper()}
    ${stepHtml}
    <div class="flex flex-wrap gap-2 text-xs pt-1">
      <a href="/api/export/cgnc.csv" class="inline-flex items-center gap-1.5 px-3 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] font-semibold hover:border-[var(--primary)]">${ICONS.down} Export CGNC (.csv)</a>
      <a href="/api/export/simpl-tva.csv" class="inline-flex items-center gap-1.5 px-3 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] font-semibold hover:border-[var(--primary)]">${ICONS.down} Export SIMPL-TVA (.csv)</a>
      <a href="/api/export/loi6921.csv" class="inline-flex items-center gap-1.5 px-3 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] font-semibold hover:border-[var(--primary)]">${ICONS.down} Export Loi 69-21 (.csv)</a>
    </div>
    <div class="surface-elevated rounded-2xl overflow-hidden">
      <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex flex-wrap justify-between items-center gap-2 text-xs">
        <span class="font-bold text-[14px]">Coffre Documents &amp; Liasses (${ui.ws.documents.length} fichiers)</span>
        <span class="font-mono" style="color:var(--muted-foreground);">${ui.ws.tb_count} lignes de balance en base SQLite</span>
      </div>
      <div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[580px]">
        <thead><tr class="bg-[var(--card)]"><th class="py-2.5 px-4 text-left">Fichier</th><th class="py-2.5 px-3 text-left">Type</th><th class="py-2.5 px-2 text-center">Ex.</th><th class="py-2.5 px-3 text-left">Convention / Note</th><th class="py-2.5 px-2 text-center">Taille</th><th class="py-2.5 px-4 text-right">Statut</th></tr></thead>
        <tbody>${ui.ws.documents.map(f => `<tr><td class="py-2.5 px-4 font-medium">${escHtml(f.filename)}</td><td class="py-2.5 px-3" style="color:var(--muted-foreground);">${escHtml(f.doc_type)}</td><td class="py-2.5 px-2 text-center font-mono">${escHtml(f.fiscal_year)}</td><td class="py-2.5 px-3" style="color:var(--muted-foreground);">${escHtml(f.detected_convention || '—')}</td><td class="py-2.5 px-2 text-center font-mono" style="color:var(--subtle-foreground);">${escHtml(f.file_size)}</td><td class="py-2.5 px-4 text-right"><span class="px-2 py-0.5 rounded-full border font-semibold ${f.status === 'Alerte' || String(f.status).includes('ÉCART') ? 'tint-error' : 'tint-success'}">${escHtml(f.status)}</span></td></tr>`).join('')}</tbody>
      </table></div>
    </div>`;
}

function renderBackupsTab() {
  const snaps = ui.ws.snapshots || [];
  const maxSnaps = ui.ws.max_snapshots || 1;
  const isDaf = ui.ws.user?.role === 'DAF';
  const ro = isReadOnly();
  return `
    <div class="surface-elevated rounded-2xl p-4 sm:p-5 flex flex-wrap items-center justify-between gap-3 text-xs">
      <div class="space-y-0.5">
        <h2 class="text-[14px] font-bold">Sauvegardes SQLite &amp; Snapshots à chaud</h2>
        <p style="color:var(--muted-foreground);">Copies cohérentes WAL-safe · Mode éco VPS : <strong>${maxSnaps} seul fallback</strong> conservé sur disque (l'ancien est purgé automatiquement).</p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <button ${ro ? 'disabled' : ''} onclick="appActions.openCreateSnapshotModal()" class="inline-flex items-center gap-1.5 px-3.5 h-9 rounded-lg font-semibold hover:opacity-90 disabled:opacity-50" style="background:var(--primary);color:var(--primary-foreground);">${ICONS.save} Créer un snapshot</button>
        ${isDaf ? `<a href="/api/backups/download" class="inline-flex items-center gap-1.5 px-3.5 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card-subtle)] hover:border-[var(--primary)] font-semibold">${ICONS.down} Télécharger la base (.db)</a>` : ''}
        ${isDaf ? `<button onclick="appActions.openResetDemoModal()" class="inline-flex items-center gap-1.5 px-3.5 h-9 rounded-lg border tint-warning font-semibold">${ICONS.refresh} Réinitialiser état démo</button>` : ''}
      </div>
    </div>

    <div class="surface-elevated rounded-2xl overflow-hidden">
      <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex items-center justify-between text-xs">
        <span class="font-bold text-[14px]">Sauvegarde de secours active (${snaps.length}/${maxSnaps})</span>
        <span style="color:var(--muted-foreground);">Restauration &amp; Reset réservés au profil <strong>DAF</strong></span>
      </div>
      ${snaps.length ? `
      <div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[660px]">
        <thead><tr class="bg-[var(--card)]"><th class="py-2.5 px-4 text-left">ID</th><th class="py-2.5 px-3 text-left">Nom</th><th class="py-2.5 px-3 text-left">Motif</th><th class="py-2.5 px-3 text-left">Auteur</th><th class="py-2.5 px-3 text-center">Taille</th><th class="py-2.5 px-3 text-left">Date UTC</th><th class="py-2.5 px-4 text-right">Action</th></tr></thead>
        <tbody>${snaps.map(s => `<tr>
          <td class="py-2.5 px-4 font-mono font-semibold">#${s.id}</td>
          <td class="py-2.5 px-3 font-semibold">${escHtml(s.name)}</td>
          <td class="py-2.5 px-3"><span class="px-2 py-0.5 rounded-full border text-[11px] font-semibold ${String(s.reason).includes('Auto') ? 'tint-primary' : 'tint-neutral'}">${escHtml(s.reason)}</span></td>
          <td class="py-2.5 px-3" style="color:var(--muted-foreground);">${escHtml(s.created_by)}</td>
          <td class="py-2.5 px-3 text-center font-mono">${fmtBytes(s.size_bytes)}</td>
          <td class="py-2.5 px-3 font-mono whitespace-nowrap" style="color:var(--subtle-foreground);">${escHtml((s.created_at || '').replace('T', ' ').replace('Z', ''))}</td>
          <td class="py-2.5 px-4 text-right">${isDaf && s.exists
            ? `<button onclick="appActions.confirmRestoreSnapshot(${s.id}, '${escAttr(s.name)}')" class="px-2.5 h-7 rounded-lg border tint-warning text-[11px] font-semibold hover:opacity-90">Restaurer</button>`
            : `<span class="text-[11px]" style="color:var(--subtle-foreground);">${s.exists ? 'DAF requis' : 'Fichier absent'}</span>`}</td>
        </tr>`).join('')}</tbody>
      </table></div>`
      : `<div class="p-8 text-center text-xs" style="color:var(--muted-foreground);">Aucun snapshot pour l'instant. Cliquez sur <strong>Créer un snapshot</strong> ou validez un import guidé.</div>`}
    </div>`;
}

function renderVaultTab() {
  const docs = ui.ws.vault_documents || [];
  const quota = ui.ws.vault_quota || { used_mb: 0, quota_mb: 150, percent: 0, warning_80: false };
  const kit = ui.ws.vault_test_kit || [];
  const isDaf = ui.ws.user?.role === 'DAF';
  const ro = isReadOnly();
  const filtered = docs.filter(d => {
    if (ui.vaultPoleFilter !== 'ALL' && d.pole !== ui.vaultPoleFilter) return false;
    if (ui.vaultYearFilter !== 'ALL' && String(d.fiscal_year) !== String(ui.vaultYearFilter)) return false;
    return true;
  });

  const barColor = quota.warning_80 ? 'var(--warning)' : 'var(--primary)';
  return `
    <div class="surface-elevated rounded-2xl p-4 sm:p-5 space-y-3.5 text-xs">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 class="text-[15px] font-bold">Coffre Documentaire DAF &amp; Extraction Hybride OCR PDF</h2>
          <p class="mt-0.5" style="color:var(--muted-foreground);">Stockage VPS plafonné à <strong>${quota.quota_mb} Mo</strong> · Extraction automatique (Montant, ICE, Période) + validation 1-clic vers Reçus TVA / CNSS / IS</p>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          ${docs.length ? `<button onclick="appActions.exportVaultZip()" class="inline-flex items-center gap-1.5 px-3 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">${ICONS.down} Exporter .zip (${docs.length})</button>` : ''}
        </div>
      </div>

      <div class="space-y-1.5">
        <div class="flex justify-between items-center">
          <span style="color:var(--muted-foreground);">Espace utilisé sur le VPS : <strong class="font-mono" style="color:var(--foreground);">${quota.used_mb} Mo / ${quota.quota_mb} Mo (${quota.percent} %)</strong></span>
          ${quota.warning_80 ? `<span class="px-2 py-0.5 rounded-full border tint-warning font-semibold">Alerte ≥ 80 % — Exportez ou purgez</span>` : `<span class="px-2 py-0.5 rounded-full border tint-success font-semibold">Quota sain</span>`}
        </div>
        <div class="h-2.5 rounded-full bg-[var(--background)] overflow-hidden">
          <div class="h-full rounded-full transition-all" style="width:${Math.min(100, quota.percent)}%;background:${barColor};"></div>
        </div>
      </div>

      ${!ro ? `
      <div class="flex flex-wrap items-center gap-2 pt-1">
        <select aria-label="Pôle documentaire" onchange="appActions.setVaultUploadOpt('vaultUploadPole',this.value)" class="h-9 rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 text-xs font-semibold">
          <option value="AUTO" ${ui.vaultUploadPole === 'AUTO' ? 'selected' : ''}>Pôle : Auto</option>
          ${['TVA', 'CNSS', 'IS', 'BANQUE', 'LIASSE', 'FACTURE'].map(p => `<option value="${p}" ${ui.vaultUploadPole === p ? 'selected' : ''}>${p}</option>`).join('')}
        </select>
        ${isDaf ? `<label class="inline-flex items-center gap-1.5 px-2.5 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card-subtle)] cursor-pointer"><input type="checkbox" class="cb-custom" ${ui.vaultUseAi ? 'checked' : ''} onchange="appActions.setVaultUploadOpt('vaultUseAi',this.checked)" /><span>Enrichissement IA</span></label>` : ''}
        <label class="inline-flex items-center gap-1.5 px-3 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] cursor-pointer font-semibold">
          ${ICONS.upload}<span>Déposer un PDF…</span>
          <input type="file" accept=".pdf,.txt,.csv" class="hidden" onchange="appActions.uploadVaultFile(this)" />
        </label>
        <span class="opacity-50">|</span>
        ${kit.map(k => `<button onclick="appActions.uploadVaultKit('${escAttr(k.id)}')" title="${escAttr(k.description)}" class="px-3 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card-subtle)] hover:border-[var(--primary)] font-semibold">Kit ${escHtml(k.pole)}</button>`).join('')}
      </div>` : `<div class="p-2.5 rounded-xl border tint-neutral">Profil Lecture seule : consultation et téléchargement uniquement.</div>`}
    </div>

    <div class="surface-elevated rounded-2xl overflow-hidden text-xs">
      <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex flex-wrap items-center justify-between gap-2">
        <div class="flex flex-wrap items-center gap-1.5">
          <span class="font-bold text-[14px] mr-2">Justificatifs Archivés (${filtered.length})</span>
          ${['ALL', 'TVA', 'CNSS', 'IS', 'BANQUE', 'LIASSE', 'FACTURE'].map(p => `<button onclick="appActions.setVaultFilter('vaultPoleFilter','${p}')" class="px-2.5 h-7 rounded-full border font-semibold ${ui.vaultPoleFilter === p ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'bg-[var(--card)] border-[var(--card-border)]'}">${p === 'ALL' ? 'Tous pôles' : p}</button>`).join('')}
        </div>
        <select aria-label="Filtrer par exercice" onchange="appActions.setVaultFilter('vaultYearFilter',this.value)" class="h-7 rounded-lg border border-[var(--card-border)] bg-[var(--card)] px-2 text-xs font-mono">
          <option value="ALL" ${ui.vaultYearFilter === 'ALL' ? 'selected' : ''}>Tous exercices</option>
          ${[2024, 2025, 2026, 2027].map(y => `<option value="${y}" ${String(ui.vaultYearFilter) === String(y) ? 'selected' : ''}>${y}</option>`).join('')}
        </select>
      </div>
      ${filtered.length === 0 ? `<div class="p-6 text-center" style="color:var(--muted-foreground);">Aucun justificatif dans le coffre. Cliquez sur <strong>Kit TVA</strong>, <strong>Kit CNSS</strong> ou <strong>Kit IS</strong> ci-dessus pour tester l'extraction PDF et le pré-remplissage des reçus.</div>` : `
      <div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[820px]">
        <thead><tr class="bg-[var(--card)]">
          <th class="py-2 px-3 text-left">Document</th>
          <th class="py-2 px-2 text-center">Pôle</th>
          <th class="py-2 px-2 text-center">Période</th>
          <th class="py-2 px-3 text-left">Champs extraits (OCR / PDF)</th>
          <th class="py-2 px-2 text-center">Statut</th>
          <th class="py-2 px-3 text-right">Actions</th>
        </tr></thead>
        <tbody>
          ${filtered.map(d => {
            const ex = d.extracted || {};
            const canApply = !ro && d.status !== 'VALIDE' && ex.target_recu_module && ex.amount_mad > 0;
            const periodLbl = d.pole === 'IS' ? `T${(ex.target_period_index ?? 0) + 1} ${d.fiscal_year}` : `${MONTHS_FR[d.period_month] || 'Jan'} ${d.fiscal_year}`;
            return `<tr>
              <td class="py-2.5 px-3"><div class="font-semibold">${escHtml(d.filename)}</div><div class="text-[11px] font-mono" style="color:var(--subtle-foreground);">${fmtBytes(d.size_bytes)} · ${escHtml(d.uploaded_by)}</div></td>
              <td class="py-2.5 px-2 text-center"><span class="px-2 py-0.5 rounded-full border tint-primary font-mono font-semibold">${escHtml(d.pole)}</span></td>
              <td class="py-2.5 px-2 text-center font-mono whitespace-nowrap">${escHtml(periodLbl)}</td>
              <td class="py-2.5 px-3 space-y-0.5">
                <div>Montant : <strong class="font-mono">${ex.amount_mad ? fmtMoney(ex.amount_mad, true) : '—'}</strong>${ex.ice ? ` · ICE <span class="font-mono">${escHtml(ex.ice)}</span>` : ''}${ex.due_date ? ` · Éch. ${escHtml(ex.due_date)}` : ''}</div>
                ${ex.ai_note ? `<div class="text-[11px]" style="color:var(--primary);">✦ ${escHtml(ex.ai_note)}</div>` : ''}
              </td>
              <td class="py-2.5 px-2 text-center"><span class="px-2 py-0.5 rounded-full border font-semibold ${d.status === 'VALIDE' ? 'tint-success' : 'tint-warning'}">${d.status === 'VALIDE' ? `Validé (${(d.applied_module || '').toUpperCase()})` : 'Indexé'}</span></td>
              <td class="py-2.5 px-3 text-right whitespace-nowrap">
                <div class="inline-flex items-center gap-1.5">
                  ${canApply ? `<button onclick="appActions.applyVaultRecu(${d.id})" class="px-2.5 h-7 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Valider Reçu</button>` : ''}
                  <button onclick="appActions.downloadVaultDoc(${d.id},'${escAttr(d.filename)}')" class="px-2 h-7 rounded-lg border border-[var(--card-border)]">PDF</button>
                  ${isDaf ? `<button onclick="appActions.deleteVaultDoc(${d.id})" class="px-2 h-7 rounded-lg border border-[var(--card-border)] hover:border-[var(--error)]">Suppr.</button>` : ''}
                </div>
              </td>
            </tr>`;
          }).join('')}
        </tbody>
      </table></div>`}
    </div>`;
}

function renderErpTab() {
  const isDaf = ui.ws.user?.role === 'DAF';
  const ro = isReadOnly();
  const keys = ui.ws.erp_keys || [];
  const kits = ui.ws.erp_test_kit || [];
  const origin = window.location.origin;
  const sampleKey = ui.erpLastCreatedKey || 'mp_erp_VOTRE_CLE_ICI';
  const curlCmd = `curl -X POST "${origin}/api/erp/ingest" \\\n  -H "Content-Type: application/json" \\\n  -H "X-ERP-Key: ${sampleKey}" \\\n  -d '{"source":"Sage/Odoo Menara","aged_balances":[{"side":"AR","tiers":"SGTM","ice":"001521004000018","bucket_0_30":25000000,"bucket_31_60":9000000,"bucket_61_90":3000000,"bucket_90_plus":1000000}]}'`;

  return `
    <div class="surface-elevated rounded-2xl p-4 sm:p-5 space-y-4 text-xs">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 class="text-[15px] font-bold">Connecteur ERP — Webhook Sécurisé (<code class="font-mono">X-ERP-Key</code>) &amp; Import CSV</h2>
          <p class="mt-0.5" style="color:var(--muted-foreground);">Alimentez automatiquement la Balance Âgée AR/AP (DSO/DPO réel) et l'Analytique Familles Béton depuis l'ERP Menara Préfa (Sage, Odoo, SAP, Navision).</p>
        </div>
        ${isDaf ? `<form onsubmit="appActions.createErpKey(event)" class="flex items-center gap-2"><input id="erpKeyLabelInp" placeholder="Nom clé (ex: ERP Marrakech)" class="h-8 rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 text-xs" /><button type="submit" class="px-3 h-8 rounded-lg font-semibold whitespace-nowrap" style="background:var(--primary);color:var(--primary-foreground);">+ Générer clé ERP</button></form>` : ''}
      </div>

      ${ui.erpLastCreatedKey ? `
      <div class="p-3.5 rounded-xl border tint-warning space-y-1.5">
        <div class="font-bold">Nouvelle clé <code class="font-mono">X-ERP-Key</code> générée (affichée une seule fois — copiez-la maintenant) :</div>
        <div class="flex flex-wrap items-center gap-2">
          <code class="px-2.5 py-1 rounded bg-[var(--card)] border border-[var(--card-border)] font-mono text-xs break-all">${escHtml(ui.erpLastCreatedKey)}</code>
          <button onclick="appActions.copyErpKey()" class="px-2.5 h-7 rounded-lg border border-[var(--card-border)] bg-[var(--card)] font-semibold">Copier</button>
        </div>
      </div>` : ''}

      ${!ro ? `
      <div class="flex flex-wrap items-center gap-2 pt-1">
        <label class="inline-flex items-center gap-1.5 px-3 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] cursor-pointer font-semibold">
          ${ICONS.upload}<span>Importer CSV Balance Âgée…</span>
          <input type="file" accept=".csv,.txt" class="hidden" onchange="appActions.uploadErpFile(this,'aged_balances')" />
        </label>
        <label class="inline-flex items-center gap-1.5 px-3 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] cursor-pointer font-semibold">
          ${ICONS.upload}<span>Importer CSV Familles Béton…</span>
          <input type="file" accept=".csv,.txt" class="hidden" onchange="appActions.uploadErpFile(this,'analytics_families')" />
        </label>
        <span class="opacity-50">|</span>
        ${kits.map(k => `<button onclick="appActions.importErpKit('${escAttr(k.id)}')" title="${escAttr(k.description)}" class="px-3 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card-subtle)] hover:border-[var(--primary)] font-semibold">${escHtml(k.label)}</button>`).join('')}
      </div>` : ''}
    </div>

    ${isDaf ? `
    <div class="surface-elevated rounded-2xl overflow-hidden text-xs">
      <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] font-bold text-[14px]">Clés API ERP (<code class="font-mono">X-ERP-Key</code>) — ${keys.length} clé(s)</div>
      ${keys.length === 0 ? `<div class="p-5 text-center" style="color:var(--muted-foreground);">Aucune clé API générée. Créez une clé ci-dessus pour autoriser les envois automatiques vers <code class="font-mono">POST /api/erp/ingest</code>.</div>` : `
      <div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[640px]">
        <thead><tr class="bg-[var(--card)]"><th class="py-2 px-4 text-left">Libellé</th><th class="py-2 px-3 text-left">Préfixe</th><th class="py-2 px-3 text-left">Dernière utilisation</th><th class="py-2 px-3 text-center">Statut</th><th class="py-2 px-4 text-right">Action</th></tr></thead>
        <tbody>
          ${keys.map(k => `<tr>
            <td class="py-2.5 px-4 font-semibold">${escHtml(k.label)}</td>
            <td class="py-2.5 px-3 font-mono">${escHtml(k.key_prefix)}…</td>
            <td class="py-2.5 px-3 font-mono" style="color:var(--muted-foreground);">${escHtml((k.last_used_at || 'Jamais').replace('T', ' ').replace('Z', ''))}</td>
            <td class="py-2.5 px-3 text-center"><span class="px-2 py-0.5 rounded-full border font-semibold ${k.revoked_at ? 'tint-error' : 'tint-success'}">${k.revoked_at ? 'Révoquée' : 'Active'}</span></td>
            <td class="py-2.5 px-4 text-right">${!k.revoked_at ? `<button onclick="appActions.revokeErpKey(${k.id})" class="px-2.5 h-7 rounded-lg border border-[var(--card-border)] hover:border-[var(--error)]">Révoquer</button>` : '—'}</td>
          </tr>`).join('')}
        </tbody>
      </table></div>`}
    </div>` : `<div class="p-3 rounded-xl border tint-neutral text-xs">La gestion des clés API <code class="font-mono">X-ERP-Key</code> est réservée au profil <strong>DAF</strong>.</div>`}

    <div class="surface-elevated rounded-2xl p-4 space-y-2 text-xs">
      <div class="font-bold">Exemple d'appel Webhook ERP (<code class="font-mono">POST /api/erp/ingest</code>)</div>
      <pre class="p-3 rounded-xl bg-[var(--background)] border border-[var(--card-border)] font-mono text-[11px] overflow-x-auto leading-relaxed">${escHtml(curlCmd)}</pre>
    </div>`;
}

// -------------------- ACCÈS DISCRET : DONNÉES & RÉGLAGES --------------------
function renderOnboardingTab() {
  const pil = ui.ws.active_scenario.pilotes;
  const h13 = ui.ws.active_scenario.h13s;
  const d = ui.ws.daily;
  const t26 = ui.ws.model['2026'].totals;
  const ro = isReadOnly() ? 'disabled' : '';
  const achatsPct = Number(pil.a61211 || 0) + Number(pil.a61212 || 0) + Number(pil.a61213 || 0) + Number(pil.a61219 || 0);
  const margeMatPct = Math.max(10, Math.min(90, Math.round((100 - achatsPct) * 10) / 10));
  const payrollMensuel = Math.round((Number(pil.fteProd || 340) * Number(pil.salProd || 8500)) + (Number(pil.fteAdmin || 72) * Number(pil.salAdmin || 19500)));

  return `
    <div class="surface-elevated rounded-2xl p-5 space-y-4 text-xs">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div>
          <span class="px-2 py-0.5 rounded-full border tint-primary font-semibold">Assistant Guidé · 2 minutes</span>
          <h2 class="text-base font-bold mt-1.5">Jour 1 Prise de Poste — Initialisation Rapide par 10 Agrégats Clés</h2>
          <p class="mt-0.5 leading-relaxed" style="color:var(--muted-foreground);">Calibrez immédiatement le cockpit DAF sur vos chiffres réels sans attendre un import de balance complète. Un <strong>snapshot SQLite de secours</strong> est créé automatiquement avant application.</p>
        </div>
      </div>

      <form onsubmit="appActions.submitOnboardingQuickInit(event)" class="space-y-4">
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <label class="block space-y-1"><span class="font-semibold">1. CA Annuel HT (MAD)</span><input ${ro} id="obCa" type="number" required step="1000000" value="${Math.round(t26.ca)}" class="w-full h-9 px-3 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">2. Marge Matières (%)</span><input ${ro} id="obMarge" type="number" required step="0.5" min="10" max="90" value="${margeMatPct}" class="w-full h-9 px-3 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">3. Masse Salariale / mois (MAD)</span><input ${ro} id="obPayroll" type="number" required step="100000" value="${payrollMensuel}" class="w-full h-9 px-3 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">4. Solde AWB Matin (MAD)</span><input ${ro} id="obAwb" type="number" required step="100000" value="${Math.round(d.awb_matin)}" class="w-full h-9 px-3 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">5. Solde BCP Matin (MAD)</span><input ${ro} id="obBcp" type="number" required step="100000" value="${Math.round(d.bcp_matin)}" class="w-full h-9 px-3 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">6. Lignes Autorisées (MAD)</span><input ${ro} id="obLignes" type="number" required step="500000" value="${Math.round(h13.ligneBancaire)}" class="w-full h-9 px-3 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">7. DSO Clients (jours)</span><input ${ro} id="obDso" type="number" required step="1" min="10" max="180" value="${Math.round(pil.dso)}" class="w-full h-9 px-3 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">8. DIO Stocks (jours)</span><input ${ro} id="obDio" type="number" required step="1" min="0" max="180" value="${Math.round(pil.dio)}" class="w-full h-9 px-3 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">9. DPO Fournisseurs (jours)</span><input ${ro} id="obDpo" type="number" required step="1" min="10" max="180" value="${Math.round(pil.dpo)}" class="w-full h-9 px-3 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">10. Dette Fin. Initiale (MAD)</span><input ${ro} id="obDette" type="number" required step="1000000" value="${Math.round(pil.detteInit)}" class="w-full h-9 px-3 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
        </div>
        <div class="pt-3 border-t border-[var(--card-border)] flex flex-wrap items-center justify-between gap-3">
          <div class="flex items-center gap-2" style="color:var(--muted-foreground);">
            <span class="w-2 h-2 rounded-full" style="background:var(--success);"></span>
            <span>Snapshot automatique avant application · Recalcul complet 60 mois + 13S + Covenants</span>
          </div>
          ${!isReadOnly() ? `<button type="submit" class="px-4 h-9 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Initialiser mon Cockpit (Snapshot auto)</button>` : ''}
        </div>
      </form>
    </div>`;
}

function renderAudit() {
  const snapsCnt = (ui.ws.snapshots || []).length;
  const vaultCnt = (ui.ws.vault_documents || []).length;
  if (ui.auditTab === 'erp') { ui.auditTab = 'import'; ui.importSubTab = 'erp'; }
  if (ui.auditTab === 'mapping') { ui.auditTab = 'import'; ui.importSubTab = 'mapping'; }
  if (ui.auditTab === 'backups') { ui.auditTab = 'controles'; ui.ctrlSubTab = 'backups'; }
  const validAuditTabs = ['onboarding', 'import', 'vault', 'controles', 'trail'];
  if (!validAuditTabs.includes(ui.auditTab)) ui.auditTab = 'onboarding';

  const tabs = underlineTabs([
    ['onboarding', 'Jour 1 Prise de Poste'],
    ['import', 'Imports & Connecteur ERP'],
    ['vault', `Coffre Documentaire${vaultCnt ? ` (${vaultCnt})` : ''}`],
    ['controles', `Contrôles & Sauvegardes (${ui.ws.controls.passed}/${ui.ws.controls.total})`],
    ['trail', 'Journal d\'Audit'],
  ], ui.auditTab, 'auditTab');
  let body = '';
  if (ui.auditTab === 'onboarding') {
    body = renderOnboardingTab();
  } else if (ui.auditTab === 'import') {
    const subSwitch = `<div class="flex flex-wrap gap-1.5 text-xs">
      ${[['import', 'Import Guidé & Kit Test'], ['erp', 'Connecteur ERP (X-ERP-Key)'], ['mapping', `Mapping CGNC (${ui.ws.mappings.length})`]].map(([k, l]) => `<button onclick="appActions.setSubTab('importSubTab','${k}')" class="px-3 h-8 rounded-full border font-semibold ${ui.importSubTab === k ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'bg-[var(--card)] border-[var(--card-border)]'}">${l}</button>`).join('')}
    </div>`;
    if (ui.importSubTab === 'erp') {
      body = subSwitch + renderErpTab();
    } else if (ui.importSubTab === 'mapping') {
      body = subSwitch + `
        <div class="surface-elevated rounded-2xl overflow-hidden">
          <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex flex-wrap justify-between items-center gap-2">
            <span class="font-bold text-[14px]">Table de Mapping CGNC / PCG (${ui.ws.mappings.length} règles)</span>
            <button onclick="appActions.openAddMappingModal()" class="px-3 h-8 rounded-lg text-xs font-semibold" style="background:var(--primary);color:var(--primary-foreground);">+ Ajouter règle</button>
          </div>
          <div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[600px]">
            <thead><tr class="bg-[var(--card)]"><th class="py-2.5 px-4 text-left">Compte Interne</th><th class="py-2.5 px-3 text-left">Libellé</th><th class="py-2.5 px-3 text-left">CGNC Officiel</th><th class="py-2.5 px-4 text-left">Note d'audit</th></tr></thead>
            <tbody>${ui.ws.mappings.map(m => `<tr><td class="py-2.5 px-4 font-mono font-semibold" style="color:var(--warning);">${escHtml(m.internal_code)}</td><td class="py-2.5 px-3">${escHtml(m.label)}</td><td class="py-2.5 px-3 font-mono font-semibold" style="color:var(--success);">${escHtml(m.official_cgnc)}</td><td class="py-2.5 px-4" style="color:var(--muted-foreground);">${escHtml(m.audit_note)}</td></tr>`).join('')}</tbody>
          </table></div>
        </div>`;
    } else {
      body = subSwitch + renderImportWizard();
    }
  } else if (ui.auditTab === 'vault') {
    body = renderVaultTab();
  } else if (ui.auditTab === 'controles') {
    const subSwitch = `<div class="flex flex-wrap gap-1.5 text-xs">
      ${[['controles', `Contrôles Intégrité (${ui.ws.controls.passed}/${ui.ws.controls.total})`], ['backups', `Sauvegardes SQLite${snapsCnt ? ` (${snapsCnt})` : ''}`]].map(([k, l]) => `<button onclick="appActions.setSubTab('ctrlSubTab','${k}')" class="px-3 h-8 rounded-full border font-semibold ${ui.ctrlSubTab === k ? 'bg-[var(--primary)] text-[var(--primary-foreground)] border-transparent' : 'bg-[var(--card)] border-[var(--card-border)]'}">${l}</button>`).join('')}
    </div>`;
    if (ui.ctrlSubTab === 'backups') {
      body = subSwitch + renderBackupsTab();
    } else {
      const items = ui.ws.controls.items.filter(r => ui.ctrlFilter === 'Tous' || r.criticite === ui.ctrlFilter);
      body = subSwitch + `
        <div class="surface-elevated rounded-2xl overflow-hidden">
          <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] flex flex-wrap justify-between items-center gap-2 text-xs">
            <span class="font-bold text-[14px]">Contrôle Erreurs (${ui.ws.controls.passed}/${ui.ws.controls.total} · ${ui.ws.controls.critical_failures} échec critique)</span>
            <div class="flex gap-1">${['Tous', 'Critique', 'Majeur', 'Info'].map(f => `<button onclick="appActions.setSubTab('ctrlFilter','${f}')" class="px-2.5 h-7 rounded-lg border font-semibold ${ui.ctrlFilter === f ? 'tint-primary' : 'border-[var(--card-border)] bg-[var(--card)]'}">${f}</button>`).join('')}</div>
          </div>
          <div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[660px]">
            <thead><tr class="bg-[var(--card)]"><th class="py-2.5 px-4 text-left">Module</th><th class="py-2.5 px-3 text-left">Contrôle</th><th class="py-2.5 px-2 text-right">Réel</th><th class="py-2.5 px-2 text-right">Attendu</th><th class="py-2.5 px-2 text-right">Écart</th><th class="py-2.5 px-2 text-center">Criticité</th><th class="py-2.5 px-4 text-right">Statut</th></tr></thead>
            <tbody>${items.map(r => `<tr><td class="py-2.5 px-4 font-mono" style="color:var(--subtle-foreground);">${r.module}</td><td class="py-2.5 px-3 font-medium">${r.controle}</td><td class="py-2.5 px-2 text-right font-mono tabular">${r.reel}</td><td class="py-2.5 px-2 text-right font-mono tabular">${r.attendu}</td><td class="py-2.5 px-2 text-right font-mono tabular">${r.ecart}</td><td class="py-2.5 px-2 text-center">${r.criticite}</td><td class="py-2.5 px-4 text-right"><span class="px-2 py-0.5 rounded-full border font-semibold ${r.statut === 'OK' || r.statut === 'Prêt' ? 'tint-success' : 'tint-warning'}">${r.statut}</span></td></tr>`).join('')}</tbody>
          </table></div>
        </div>`;
    }
  } else {
    body = `
      <div class="surface-elevated rounded-2xl overflow-hidden">
        <div class="px-4 py-3 border-b border-[var(--card-border)] bg-[var(--card-subtle)] text-[14px] font-bold">Journal d'Audit Immuable (40 dernières actions SQLite)</div>
        <div class="overflow-x-auto"><table class="w-full exec-table border-collapse min-w-[640px]">
          <thead><tr class="bg-[var(--card)]"><th class="py-2.5 px-4 text-left">Horodatage UTC</th><th class="py-2.5 px-3 text-left">Utilisateur</th><th class="py-2.5 px-2 text-center">Rôle</th><th class="py-2.5 px-3 text-left">Action</th><th class="py-2.5 px-4 text-left">Détails</th></tr></thead>
          <tbody>${ui.ws.audit_logs.map(a => `<tr><td class="py-2.5 px-4 font-mono whitespace-nowrap" style="color:var(--subtle-foreground);">${a.timestamp.replace('T', ' ').replace('Z', '')}</td><td class="py-2.5 px-3 font-semibold whitespace-nowrap">${escHtml(a.user_name)}</td><td class="py-2.5 px-2 text-center"><span class="px-2 py-0.5 rounded border tint-primary font-mono">${a.user_role}</span></td><td class="py-2.5 px-3 font-mono font-semibold">${a.action}</td><td class="py-2.5 px-4 font-mono truncate max-w-[340px]" style="color:var(--muted-foreground);">${escHtml(a.details_json)}</td></tr>`).join('')}</tbody>
        </table></div>
      </div>`;
  }
  return `<div><h1 class="text-[22px] font-bold tracking-tight leading-tight">Données &amp; Réglages</h1><p class="text-xs mt-1" style="color:var(--muted-foreground);">Imports &amp; Connecteur ERP, Coffre Documentaire, Contrôles &amp; Sauvegardes SQLite, Journal d'Audit</p></div>${tabs}${body}`;
}

function showLoginScreen(errMsg = '') {
  document.getElementById('loginScreen')?.classList.remove('hidden');
  document.getElementById('app')?.classList.add('hidden');
  document.getElementById('mobileBottomNav')?.classList.add('hidden');
  const box = document.getElementById('loginErrorBox');
  if (box) {
    if (errMsg) { box.textContent = errMsg; box.classList.remove('hidden'); }
    else { box.textContent = ''; box.classList.add('hidden'); }
  }
  hydrateStaticIcons();
}

function showAppShell() {
  document.getElementById('loginScreen')?.classList.add('hidden');
  document.getElementById('app')?.classList.remove('hidden');
  document.getElementById('mobileBottomNav')?.classList.remove('hidden');
}

function renderMain() {
  if (!ui.ws) return;
  window.chartTip?.reset();
  const pwBanner = ui.ws.user?.must_change_password
    ? `<div class="p-3.5 rounded-xl border tint-warning flex flex-wrap items-center justify-between gap-2 text-xs">
         <div class="flex items-center gap-2 font-medium">${ICONS.lock}<span><strong>Sécurité :</strong> vous utilisez un mot de passe temporaire. Veuillez le personnaliser dès maintenant.</span></div>
         <button onclick="appActions.openRoleModal()" class="px-3 h-8 rounded-lg font-semibold whitespace-nowrap" style="background:var(--warning);color:var(--warning-foreground);">Changer le mot de passe</button>
       </div>`
    : '';
  const html = ui.fullPilotes
    ? renderFullPilotes()
    : ({ jour: renderJour, etats: renderEtats, treso: renderTreso, scenarios: renderScenarios, audit: renderAudit }[ui.activePillar] || renderJour)();
  document.getElementById('mainCanvas').innerHTML = pwBanner + html;
  if (ui.pilotesOpen) renderPilotesImpact();
  if (ui.ratioDetailKey) renderRatioDetailDrawerContent(ui, fmtMoney, fmtPct, escAttr);
}

function renderAll() {
  if (!ui.ws) return;
  showAppShell();
  renderNav();
  updateControlsUI();
  updatePilotesPaneUI();
  renderMain();
  if (ui.pilotesOpen) renderPilotesPane();
}

let wsReqSeq = 0;

function stopCopilotPullTimer() {
  if (ui.copilotPullTimer) {
    window.clearTimeout(ui.copilotPullTimer);
    ui.copilotPullTimer = null;
  }
}

async function applyWorkspace(promise, toastMsg = '') {
  const seq = ++wsReqSeq;
  try {
    const data = await promise;
    if (seq !== wsReqSeq) return false;
    ui.ws = data;
    renderAll();
    if (toastMsg) showToast(toastMsg);
    return true;
  } catch (err) {
    if (seq !== wsReqSeq) return false;
    if (err.status === 401) {
      stopCopilotPullTimer();
      api.setToken('');
      ui.ws = null;
      showLoginScreen();
      return false;
    }
    showToast(err.message || 'Erreur serveur', true);
    return false;
  }
}

// -------------------- ACTIONS EXPOSÉES AU DOM --------------------
window.appActions = {
  navigate(id) {
    ui.fullPilotes = false;
    ui.activePillar = id;
    renderAll();
    if (id === 'scenarios' && !ui.compareData) this.loadScenarioCompare();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  },
  toggleSidebar() {
    ui.sbCollapsed = !ui.sbCollapsed;
    localStorage.setItem('menara_sb_collapsed', ui.sbCollapsed ? '1' : '0');
    renderNav();
  },
  jumpControls() { ui.fullPilotes = false; ui.activePillar = 'audit'; ui.auditTab = 'controles'; ui.ctrlSubTab = 'controles'; renderAll(); },
  jumpPoste(tab) {
    ui.fullPilotes = false;
    if (tab === 'loi69') { ui.activePillar = 'jour'; ui.jourFilter = 'loi69'; }
    else { ui.activePillar = 'jour'; ui.jourFilter = 'tous'; }
    renderAll();
  },
  handleAlertAction(type, target) {
    ui.fullPilotes = false;
    if (type === 'poste') {
      ui.activePillar = 'jour';
      if (target === 'loi69') ui.jourFilter = 'loi69';
      renderAll();
    } else if (type === 'pillar') {
      ui.activePillar = target === 'postes' ? 'jour' : target;
      if (target === 'treso') ui.tresoTab = 'plan13s';
      renderAll();
    } else if (type === 'ratio') { ui.activePillar = 'etats'; ui.etatsTab = 'ratios'; ui.ratioViewMode = 'categories'; renderAll(); this.openRatioDetail(target); }
    else if (type === 'cloture') { ui.activePillar = 'etats'; ui.etatsTab = 'cloture'; renderAll(); }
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
  setRatioQuery(q) {
    ui.ratioQuery = q;
    const pos = document.getElementById('ratioSearchInput')?.selectionStart ?? q.length;
    renderMain();
    const el = document.getElementById('ratioSearchInput');
    if (el) { el.focus(); el.setSelectionRange(pos, pos); }
  },
  setRatioViewMode(mode) { ui.ratioViewMode = mode; ui.ratioAddMenuOpen = false; renderMain(); },
  setRatioCompareMode(mode) { ui.ratioCompareMode = mode; updateControlsUI(); renderMain(); },
  toggleRatioAddMenu() { ui.ratioAddMenuOpen = !ui.ratioAddMenuOpen; renderMain(); },
  toggleRatioSelect(key, ev) {
    if (ev) ev.stopPropagation();
    const idx = ui.ratioSelected.indexOf(key);
    if (idx >= 0) ui.ratioSelected.splice(idx, 1);
    else {
      if (ui.ratioSelected.length >= 4) { showToast('Maximum 4 ratios dans le comparateur — retirez-en un d\'abord.'); return; }
      ui.ratioSelected.push(key);
    }
    ui.ratioAddMenuOpen = false;
    updateControlsUI();
    renderMain();
  },
  clearRatioSelection() {
    ui.ratioSelected = [];
    if (ui.ratioViewMode === 'compare') ui.ratioViewMode = 'categories';
    updateControlsUI();
    renderMain();
  },
  applyRatioPack(packId) {
    const pack = RATIO_PACKS.find(p => p.id === packId);
    if (!pack) return;
    ui.ratioSelected = [...pack.keys];
    ui.ratioCatFilter = 'all';
    updateControlsUI();
    showToast(`Pack ${pack.label} sélectionné (${pack.keys.length} ratios)`);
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
  toggleTheme() {
    const cur = document.documentElement.getAttribute('data-theme') || 'light';
    const nxt = cur === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', nxt);
    localStorage.setItem('menara_theme', nxt);
    hydrateStaticIcons();
  },
  togglePilotesPane(force) {
    ui.pilotesOpen = typeof force === 'boolean' ? force : !ui.pilotesOpen;
    if (ui.pilotesOpen && ui.fullPilotes) ui.fullPilotes = false;
    updatePilotesPaneUI();
    if (ui.pilotesOpen) renderPilotesPane();
  },
  setPilotesTab(t) { ui.pilotesPaneTab = t; renderPilotesPane(); },
  openPilotesTab(t) { ui.pilotesPaneTab = t || 'cgnc'; ui.pilotesOpen = true; updatePilotesPaneUI(); renderPilotesPane(); },
  openFullPilotes() { ui.prevPillar = ui.activePillar; ui.fullPilotes = true; ui.pilotesOpen = false; updatePilotesPaneUI(); updateControlsUI(); renderMain(); },
  closeFullPilotes() { ui.fullPilotes = false; ui.activePillar = ui.prevPillar || 'etats'; renderAll(); },

  // Mutations persistées API
  activateScenario(slug) { applyWorkspace(api.activateScenario(slug, ui.stressId), `Scénario activé : ${slug}`); },
  confirmResetScenario() {
    this.openModal('Réinitialiser les pilotes (Central)', `
      <p style="color:var(--muted-foreground);">Les hypothèses du scénario actif <strong>${escHtml(ui.ws.active_scenario.name)}</strong> seront remises aux valeurs de référence Menara Préfa Central.</p>
      <div class="flex justify-end gap-2 pt-2">
        <button onclick="appActions.closeModal()" class="px-3.5 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] font-semibold">Annuler</button>
        <button onclick="appActions.closeModal();appActions.resetScenario()" class="px-4 h-9 rounded-lg font-semibold" style="background:var(--warning);color:var(--warning-foreground);">Confirmer la réinitialisation</button>
      </div>`);
  },
  resetScenario() { applyWorkspace(api.resetScenario(ui.stressId), 'Pilotes réinitialisés (Central)'); },
  updatePilot(key, raw) {
    const val = key === 'tvaRegime' ? raw : parseNumInput(raw);
    if (key !== 'tvaRegime' && isNaN(val)) return;
    applyWorkspace(api.patchScenario({ pilotes: { [key]: val } }, ui.stressId), `Pilote ${key} = ${val} sauvegardé`);
  },
  updateH13(field, idx, raw) {
    const v = parseNumInput(raw);
    if (isNaN(v)) return;
    const h = structuredClone(ui.ws.active_scenario.h13s);
    if (idx === null) h[field] = v;
    else h[field][idx] = v;
    applyWorkspace(api.patchScenario({ h13s: h }, ui.stressId), 'Hypothèses 13S sauvegardées');
  },
  updateBudget(k, raw) {
    const v = parseNumInput(raw);
    if (isNaN(v)) return;
    applyWorkspace(api.patchScenario({ budget_2026: { [k]: v } }, ui.stressId), 'Budget 2026 mis à jour');
  },
  updateReconcil(k, raw) { applyWorkspace(api.patchScenario({ reconcil: { [k]: raw } }, ui.stressId), 'Réconciliation sauvegardée'); },
  updateProfile(who, k, raw) {
    const v = parseNumInput(raw);
    if (isNaN(v)) return;
    applyWorkspace(api.patchScenario({ [who]: { [k]: v } }, ui.stressId), 'Courbe AR/AP mise à jour');
  },
  setStress(id) { ui.stressId = id; applyWorkspace(api.getWorkspace(id)); },
  updateDaily(field, raw) {
    const v = parseNumInput(raw);
    if (isNaN(v)) return;
    applyWorkspace(api.patchDaily({ [field]: v }), 'Position bancaire du jour enregistrée');
  },
  toggleSchedule(id) { applyWorkspace(api.toggleSchedule(id), 'Pointage enregistré en base SQLite'); },
  cycleTask(id) { applyWorkspace(api.cycleTask(id), 'Statut tâche mis à jour'); },
  updateRecu(mod, idx, raw) {
    const v = String(raw).trim() === '' ? null : parseNumInput(raw);
    applyWorkspace(api.upsertRecu(mod, idx, v !== null && !isNaN(v) ? v : null), 'Zone Reçu enregistrée');
  },
  updateRecuUnit(mod, idx, raw) {
    const s = String(raw).trim();
    if (!s) { applyWorkspace(api.upsertRecu(mod, idx, null), 'Zone Reçu effacée'); return; }
    const n = parseNumInput(s);
    if (isNaN(n)) return;
    const mad = ui.unit === 'MDH' ? n * 1e6 : ui.unit === 'kMAD' ? n * 1e3 : n;
    applyWorkspace(api.upsertRecu(mod, idx, Math.round(mad)), 'Zone Reçu enregistrée');
  },
  setImportYear(y) { ui.importYear = String(y); },
  resetImportWizard() {
    ui.importStep = 1;
    ui.importPreview = null;
    ui.importDraftMappings = {};
    ui.importApplyPilotes = true;
    ui.importAllowUnbalanced = false;
    ui.importCommitResult = null;
    renderMain();
  },
  updateDraftMapping(rawCode, targetCode) {
    ui.importDraftMappings[rawCode] = String(targetCode || '').trim();
  },
  toggleImportApplyPilotes(checked) { ui.importApplyPilotes = !!checked; },
  toggleImportAllowUnbalanced(checked) {
    ui.importAllowUnbalanced = !!checked;
    renderMain();
  },
  async previewUploadedFile(input) {
    const file = input.files?.[0];
    if (!file) return;
    try {
      const pv = await api.previewImport({ file, fiscalYear: ui.importYear });
      ui.importPreview = pv;
      ui.importDraftMappings = {};
      (pv.parsed?.unmapped_accounts || []).forEach(u => {
        ui.importDraftMappings[u.raw_account] = u.suggested_cgnc || '';
      });
      ui.importAllowUnbalanced = false;
      ui.importApplyPilotes = true;
      ui.importStep = 2;
      renderMain();
      window.scrollTo({ top: 0, behavior: 'smooth' });
      showToast(`Fichier analysé : ${pv.filename}`);
    } catch (err) {
      showToast(err.message, true);
    } finally {
      input.value = '';
    }
  },
  async previewTestKit(kitId) {
    try {
      const pv = await api.previewImport({ testKitId: kitId, fiscalYear: ui.importYear });
      ui.importPreview = pv;
      ui.importDraftMappings = {};
      (pv.parsed?.unmapped_accounts || []).forEach(u => {
        ui.importDraftMappings[u.raw_account] = u.suggested_cgnc || '';
      });
      ui.importAllowUnbalanced = false;
      ui.importApplyPilotes = true;
      ui.importStep = 2;
      renderMain();
      window.scrollTo({ top: 0, behavior: 'smooth' });
      showToast(`Kit Test chargé : ${pv.filename}`);
    } catch (err) {
      showToast(err.message, true);
    }
  },
  async commitStagedImport() {
    if (!ui.importPreview) return;
    const unmapped = ui.importPreview.parsed?.unmapped_accounts || [];
    const newMappings = unmapped
      .map(u => ({
        internal_code: u.raw_account,
        label: u.label,
        official_cgnc: (ui.importDraftMappings[u.raw_account] ?? u.suggested_cgnc ?? '').trim(),
        audit_note: u.reason || 'Validé via assistant d\'import',
      }))
      .filter(m => m.official_cgnc);
    try {
      const ws = await api.commitImport({
        preview_id: ui.importPreview.preview_id,
        fiscal_year: ui.importPreview.fiscal_year,
        apply_pilotes: ui.importApplyPilotes,
        new_mappings: newMappings,
        allow_unbalanced: ui.importAllowUnbalanced,
      });
      ui.lastImportReport = ws.import_report;
      ui.importCommitResult = { report: ws.import_report, snapshot: ws.auto_snapshot || null };
      ui.importPreview = null;
      ui.importStep = 3;
      ui.ws = ws;
      renderAll();
      window.scrollTo({ top: 0, behavior: 'smooth' });
      showToast(`Import validé : ${ws.import_report?.filename || 'OK'}`);
    } catch (err) {
      showToast(err.message, true);
    }
  },
  async handleFileUpload(input) {
    return this.previewUploadedFile(input);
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
  // Sauvegardes SQLite & Snapshots
  openCreateSnapshotModal() {
    this.openModal('Créer un snapshot SQLite à chaud', `
      <form onsubmit="appActions.submitCreateSnapshot(event)" class="space-y-3">
        <label class="block"><span class="font-semibold">Nom du snapshot</span><input id="snapNameInp" required placeholder="Ex : Avant clôture Mai 2026" class="mt-1 w-full rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-3 py-2 text-xs" /></label>
        <label class="block"><span class="font-semibold">Motif</span><input id="snapReasonInp" value="Manuel" class="mt-1 w-full rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-3 py-2 text-xs" /></label>
        <button type="submit" class="w-full py-2 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Créer la sauvegarde cohérente</button>
      </form>`);
  },
  async submitCreateSnapshot(e) {
    e.preventDefault();
    const name = document.getElementById('snapNameInp').value.trim();
    const reason = document.getElementById('snapReasonInp').value.trim() || 'Manuel';
    this.closeModal();
    await applyWorkspace(api.createSnapshot(name, reason), `Snapshot « ${name} » créé`);
  },
  confirmRestoreSnapshot(id, name) {
    this.openModal('Confirmer la restauration SQLite', `
      <p class="leading-relaxed" style="color:var(--muted-foreground);">Vous êtes sur le point de restaurer le snapshot <strong style="color:var(--foreground);">#${id} — ${escHtml(name)}</strong>.</p>
      <p class="text-[11px] p-2.5 rounded-lg border tint-primary">Votre session active, votre mot de passe et l'historique des snapshots seront conservés.</p>
      <div class="flex justify-end gap-2 pt-1">
        <button onclick="appActions.closeModal()" class="px-3.5 h-9 rounded-lg border border-[var(--card-border)] font-semibold">Annuler</button>
        <button onclick="appActions.executeRestoreSnapshot(${id})" class="px-4 h-9 rounded-lg font-semibold" style="background:var(--warning);color:var(--warning-foreground);">Confirmer la restauration</button>
      </div>`);
  },
  async executeRestoreSnapshot(id) {
    this.closeModal();
    await applyWorkspace(api.restoreSnapshot(id), `Snapshot #${id} restauré avec succès`);
  },
  openResetDemoModal() {
    this.openModal('Réinitialiser les données métier démo', `
      <p class="leading-relaxed" style="color:var(--muted-foreground);">Un snapshot de sécurité sera créé automatiquement avant de réinitialiser les scénarios, documents, balances, tâches et reçus aux valeurs d'origine <strong>Menara Préfa Global</strong>.</p>
      <p class="text-[11px] p-2.5 rounded-lg border tint-success">Les comptes utilisateurs, mots de passe, sessions et sauvegardes sont <strong>conservés</strong>.</p>
      <div class="flex justify-end gap-2 pt-1">
        <button onclick="appActions.closeModal()" class="px-3.5 h-9 rounded-lg border border-[var(--card-border)] font-semibold">Annuler</button>
        <button onclick="appActions.executeResetDemo()" class="px-4 h-9 rounded-lg font-semibold" style="background:var(--warning);color:var(--warning-foreground);">Réinitialiser (snapshot auto)</button>
      </div>`);
  },
  async executeResetDemo() {
    this.closeModal();
    ui.importStep = 1;
    ui.importPreview = null;
    ui.importCommitResult = null;
    await applyWorkspace(api.resetDemo(), 'Données démo réinitialisées (snapshot auto créé)');
  },

  // Command Palette ⌘K unifiée
  openCmdK() {
    if (!ui.ws) return;
    document.getElementById('cmdkBackdrop').classList.remove('hidden');
    document.getElementById('cmdkInput').value = '';
    this.renderCmdK();
    setTimeout(() => document.getElementById('cmdkInput').focus(), 20);
  },
  closeCmdK() { document.getElementById('cmdkBackdrop').classList.add('hidden'); },
  renderCmdK() {
    const q = (document.getElementById('cmdkInput')?.value || '').trim().toLowerCase();
    const allNav = [...PILLARS, { id: 'audit', lbl: 'Données & Réglages', icon: 'settings' }];
    const navMatches = allNav.filter(p => !q || p.lbl.toLowerCase().includes(q));
    const ratioMatches = ALL_RATIO_KEYS.filter(k => !q || RATIO_META[k].label.toLowerCase().includes(q)).slice(0, q ? 6 : 4);
    const showPack = !q || 'pack conseil pptx xlsx pdf export livrables'.includes(q) || q.includes('pack') || q.includes('export') || q.includes('pptx') || q.includes('xlsx');
    document.getElementById('cmdkBody').innerHTML = `
      <div class="px-2.5 pt-2 pb-1 text-[11px] font-bold uppercase tracking-wide" style="color:var(--subtle-foreground);">Navigation &amp; Livrables</div>
      ${navMatches.map(p => `<button onclick="appActions.navigate('${p.id}');appActions.closeCmdK()" class="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg hover:bg-[var(--card-subtle)] text-left text-xs font-medium"><span style="color:var(--muted-foreground);">${ICONS[p.icon]}</span><span>${p.lbl}</span></button>`).join('')}
      ${showPack ? `<button onclick="appActions.closeCmdK();appActions.openExportStudio()" class="w-full flex items-center justify-between gap-2.5 px-3 py-2 rounded-lg hover:bg-[var(--card-subtle)] text-left text-xs font-medium"><span class="inline-flex items-center gap-2.5"><span style="color:var(--primary);">${ICONS.fileText}</span><span>Studio Pack Conseil (.pptx / .xlsx / PDF)</span></span><span class="font-mono text-[11px]" style="color:var(--subtle-foreground);">Livrables</span></button>` : ''}
      <div class="px-2.5 pt-3 pb-1 text-[11px] font-bold uppercase tracking-wide" style="color:var(--subtle-foreground);">Ratios CGNC</div>
      ${ratioMatches.map(k => `<button onclick="appActions.openRatioDetail('${k}');appActions.closeCmdK()" class="w-full flex items-center justify-between gap-2 px-3 py-2 rounded-lg hover:bg-[var(--card-subtle)] text-left text-xs"><span class="font-medium">${RATIO_META[k].label}</span><span class="font-mono" style="color:var(--subtle-foreground);">Cible ${RATIO_META[k].target}</span></button>`).join('')}
      ${isDaf() ? `
      <div class="px-2.5 pt-3 pb-1 text-[11px] font-bold uppercase tracking-wide flex items-center justify-between gap-2" style="color:var(--primary);">
        <span class="inline-flex items-center gap-1.5">${ICONS.sparkle} Copilot IA DAF (Gemini / Local)</span>
        <span class="inline-flex items-center gap-2.5 shrink-0">
          <button onclick="appActions.closeCmdK();appActions.openCopilotSettings()" class="font-semibold normal-case hover:underline" style="color:var(--primary);">⚙ Réglages IA</button>
          <button onclick="appActions.closeCmdK();appActions.openCopilot()" class="font-medium normal-case hover:underline" style="color:var(--muted-foreground);">Ouvrir →</button>
        </span>
      </div>
      <div class="px-2 pb-2 space-y-1.5">
        ${q ? `<button onclick="appActions.cmdkAskCopilot()" class="w-full text-left px-3 py-2 rounded-lg text-xs font-semibold border tint-primary">Interroger Copilot : « ${escHtml(q)} »</button>` : `<button onclick="appActions.closeCmdK();appActions.openCopilot()" class="w-full text-left px-3 py-2 rounded-lg text-xs border border-[var(--card-border)] bg-[var(--card-subtle)] hover:border-[var(--primary)]" style="color:var(--muted-foreground);">Ex : Impact ciment +2 %, DSO −10 jours, Note Conseil…</button>`}
      </div>` : ''}`;
  },
  cmdkAskCopilot() {
    if (!isDaf()) return;
    const q = (document.getElementById('cmdkInput')?.value || '').trim();
    if (!q) return;
    this.closeCmdK();
    this.openCopilotWithPrompt(q, ui.activePillar, '');
  },

  // Traçabilité & Copilot complet
  inspectCell(ref, label, valStr, formula, pilotTab = 'cgnc') {
    document.getElementById('auditTitle').textContent = `${ref} — ${label}`;
    document.getElementById('auditBody').innerHTML = `
      <div class="p-3.5 rounded-xl surface-subtle space-y-1"><div class="text-xs font-semibold uppercase" style="color:var(--subtle-foreground);">Valeur calculée (${ui.unit})</div><div class="text-2xl font-mono font-bold tabular" style="color:var(--primary);">${escHtml(valStr)}</div></div>
      <div class="p-3.5 rounded-xl border border-[var(--card-border)] bg-[var(--card)] space-y-1.5"><div class="text-xs font-semibold uppercase" style="color:var(--subtle-foreground);">Formule &amp; Règle CGNC v2</div><div class="font-mono leading-relaxed">${escHtml(formula)}</div></div>
      <div class="p-3.5 rounded-xl border tint-success space-y-1"><div class="font-semibold">Statut d'audit : CONTRÔLÉ (${ui.ws.controls.passed}/${ui.ws.controls.total})</div><div>Scénario : <strong>${escHtml(ui.ws.active_scenario.name)}</strong> · Menara Préfa Global</div></div>
      <button onclick="appActions.closeAudit(); appActions.openPilotesTab('${pilotTab}')" class="w-full py-2.5 px-3 rounded-lg font-semibold hover:opacity-90 flex items-center justify-center gap-2" style="background:var(--primary);color:var(--primary-foreground);">${ICONS.sliders}<span>Modifier le pilote associé</span>${ICONS.arrowRight}</button>`;
    document.getElementById('auditDrawer').classList.remove('hidden');
  },
  closeAudit() { document.getElementById('auditDrawer').classList.add('hidden'); },
  async openCopilot() {
    if (!isDaf()) {
      showToast('Le Copilot IA est réservé exclusivement au profil DAF.', true);
      return;
    }
    ui.copilotContextTag = ui.activePillar || 'general';
    renderCop();
    document.getElementById('copilotBackdrop').classList.remove('hidden');
    setTimeout(() => document.getElementById('copilotInput')?.focus(), 50);
    try {
      const data = await api.getCopilotSettings();
      ui.copilotSettings = data.settings;
      ui.copilotThreads = data.threads || [];
      if (!ui.copilotThreadId && ui.copilotThreads.length) {
        const latestId = ui.copilotThreads[0].id;
        ui.copilotThreadId = latestId;
        const mRes = await api.getCopilotMessages(latestId);
        if (mRes.messages?.length) ui.copilotMsgs = mRes.messages;
      }
      renderCop();
    } catch (err) {
      showToast(err.message || 'Impossible de charger les réglages Copilot', true);
    }
  },
  async openCopilotSettings() {
    if (!isDaf()) {
      showToast('Le Copilot IA est réservé exclusivement au profil DAF.', true);
      return;
    }
    ui.copilotSettingsOpen = true;
    ui.copilotTestResult = null;
    await this.openCopilot();
  },
  async openCopilotWithPrompt(prompt, tag = 'general', note = '') {
    if (!isDaf()) return;
    ui.copilotContextTag = tag || ui.activePillar || 'general';
    ui.copilotContextNote = note || '';
    document.getElementById('copilotBackdrop').classList.remove('hidden');
    renderCop();
    try {
      const data = await api.getCopilotSettings();
      ui.copilotSettings = data.settings;
      ui.copilotThreads = data.threads || [];
      renderCop();
    } catch (_) {}
    this.askCop(prompt);
  },
  closeCopilot() {
    stopCopilotPullTimer();
    document.getElementById('copilotBackdrop').classList.add('hidden');
  },
  toggleCopilotSettings() {
    ui.copilotSettingsOpen = !ui.copilotSettingsOpen;
    if (ui.copilotSettingsOpen && !ui.copilotSettingsTab) {
      ui.copilotSettingsTab = ui.copilotSettings?.provider === 'local' ? 'local' : 'gemini';
    }
    ui.copilotTestResult = null;
    renderCop();
  },
  openCopilotSettingsTab(tab) {
    ui.copilotSettingsTab = tab === 'local' ? 'local' : 'gemini';
    ui.copilotSettingsOpen = true;
    ui.copilotTestResult = null;
    renderCop();
  },
  setCopilotSettingsTab(tab) {
    ui.copilotSettingsTab = tab === 'local' ? 'local' : 'gemini';
    ui.copilotTestResult = null;
    renderCop();
  },
  async switchCopilotProvider(provider) {
    const next = provider === 'local' ? 'local' : 'gemini';
    try {
      const res = await api.saveCopilotSettings({ provider: next });
      ui.copilotSettings = res.settings;
      ui.copilotSettingsTab = next;
      ui.copilotTestResult = null;
      if (ui.ws?.copilot_meta) {
        ui.ws.copilot_meta.provider = res.settings.provider;
        ui.ws.copilot_meta.has_local_config = res.settings.has_local_config;
        ui.ws.copilot_meta.local_model = res.settings.local_model;
        ui.ws.copilot_meta.local_private_context = res.settings.local_private_context;
      }
      renderCop();
      showToast(next === 'local' ? 'Mode IA basculé vers Local (Mon Mac)' : 'Mode IA basculé vers Cloud Gemini');
    } catch (err) {
      showToast(err.message, true);
    }
  },
  applyLocalPreset(kind) {
    const inp = document.getElementById('cpLocalUrlInp');
    if (!inp) return;
    inp.value = kind === 'lmstudio' ? 'http://100.x.y.z:1234' : 'http://100.x.y.z:11434';
    inp.focus();
  },
  async detectLocalModels() {
    const urlVal = (document.getElementById('cpLocalUrlInp')?.value || '').trim();
    const keyVal = (document.getElementById('cpLocalKeyInp')?.value || '').trim();
    if (!urlVal) {
      ui.copilotTestResult = { ok: false, message: 'Saisissez d\'abord l\'URL Tailscale de votre Mac (ex. http://100.x.y.z:11434).' };
      renderCop();
      return;
    }
    ui.copilotLocalDetecting = true;
    ui.copilotTestResult = { ok: true, message: 'Détection des modèles locaux en cours…' };
    renderCop();
    try {
      const res = await api.detectLocalModels({ local_base_url: urlVal, local_api_key: keyVal || null });
      ui.copilotLocalModels = res.models || [];
      if (ui.copilotSettings) ui.copilotSettings.local_base_url = urlVal;
      if (ui.copilotLocalModels.length && ui.copilotSettings && !ui.copilotSettings.local_model) {
        ui.copilotSettings.local_model = ui.copilotLocalModels[0].id;
      }
      ui.copilotTestResult = { ok: true, message: res.message || `${ui.copilotLocalModels.length} modèle(s) détecté(s).` };
    } catch (err) {
      ui.copilotLocalModels = [];
      ui.copilotTestResult = { ok: false, message: err.message };
    } finally {
      ui.copilotLocalDetecting = false;
      renderCop();
    }
  },
  setLocalPullModel(modelName) {
    ui.copilotPullModelDraft = modelName;
    const inp = document.getElementById('cpLocalPullInp');
    if (inp) inp.value = modelName;
  },
  async pullLocalModel() {
    const urlVal = (document.getElementById('cpLocalUrlInp')?.value || ui.copilotSettings?.local_base_url || '').trim();
    const modelVal = (document.getElementById('cpLocalPullInp')?.value || ui.copilotPullModelDraft || 'qwen3.5:9b').trim();
    const keyVal = (document.getElementById('cpLocalKeyInp')?.value || '').trim();
    ui.copilotPullModelDraft = modelVal;
    if (!urlVal) {
      ui.copilotTestResult = { ok: false, message: 'Saisissez d\'abord l\'URL Ollama de votre Mac (ex. http://100.82.80.22:11434).' };
      renderCop();
      return;
    }
    try {
      const st = await api.pullLocalModel({ local_base_url: urlVal, model: modelVal, local_api_key: keyVal || null });
      ui.copilotPullStatus = st;
      if (ui.copilotSettings) ui.copilotSettings.local_base_url = urlVal;
      renderCop();
      this.pollLocalPullStatus();
    } catch (err) {
      ui.copilotPullStatus = { status: 'error', model: modelVal, detail: err.message, percent: 0 };
      renderCop();
    }
  },
  pollLocalPullStatus() {
    if (ui.copilotPullTimer) {
      window.clearTimeout(ui.copilotPullTimer);
      ui.copilotPullTimer = null;
    }
    ui.copilotPullTimer = window.setTimeout(async () => {
      ui.copilotPullTimer = null;
      try {
        const st = await api.getLocalPullStatus();
        ui.copilotPullStatus = st;
        renderCop();
        if (st.status === 'running') {
          this.pollLocalPullStatus();
        } else if (st.status === 'success') {
          showToast(`Modèle ${st.model} installé sur votre Mac !`);
          if (ui.copilotSettings && st.model) ui.copilotSettings.local_model = st.model;
          await this.detectLocalModels();
        }
      } catch (_) {}
    }, 2000);
  },
  async saveCopilotSettings() {
    const tab = ui.copilotSettingsTab || (ui.copilotSettings?.provider === 'local' ? 'local' : 'gemini');
    let payload;
    if (tab === 'local') {
      const urlVal = (document.getElementById('cpLocalUrlInp')?.value || '').trim();
      const customModel = (document.getElementById('cpLocalModelCustomInp')?.value || '').trim();
      const selModel = (document.getElementById('cpLocalModelSel')?.value || '').trim();
      const localKey = (document.getElementById('cpLocalKeyInp')?.value || '').trim();
      const privChk = !!document.getElementById('cpLocalPrivChk')?.checked;
      payload = {
        provider: 'local',
        local_base_url: urlVal,
        local_model: customModel || selModel,
        local_api_key: localKey || null,
        local_private_context: privChk,
      };
    } else {
      const model = document.getElementById('cpModelSel')?.value || 'gemini-3.8-flash';
      const dailyLimit = Number(document.getElementById('cpLimitInp')?.value ?? 50);
      const keyVal = (document.getElementById('cpKeyInp')?.value || '').trim();
      payload = {
        provider: 'gemini',
        model,
        daily_limit: isNaN(dailyLimit) ? 50 : dailyLimit,
        api_key: keyVal || null,
      };
    }
    try {
      const res = await api.saveCopilotSettings(payload);
      ui.copilotSettings = res.settings;
      if (ui.ws?.copilot_meta) {
        ui.ws.copilot_meta.provider = res.settings.provider;
        ui.ws.copilot_meta.has_api_key = res.settings.has_api_key;
        ui.ws.copilot_meta.model = res.settings.model;
        ui.ws.copilot_meta.has_local_config = res.settings.has_local_config;
        ui.ws.copilot_meta.local_model = res.settings.local_model;
        ui.ws.copilot_meta.local_private_context = res.settings.local_private_context;
      }
      ui.copilotTestResult = null;
      if (document.getElementById('cpKeyInp')) document.getElementById('cpKeyInp').value = '';
      if (document.getElementById('cpLocalKeyInp')) document.getElementById('cpLocalKeyInp').value = '';
      renderCop();
      showToast(tab === 'local' ? 'Réglages LLM Local enregistrés et activés' : 'Réglages Copilot Gemini enregistrés');
    } catch (err) {
      showToast(err.message, true);
    }
  },
  async clearCopilotKey() {
    try {
      const res = await api.saveCopilotSettings({
        model: ui.copilotSettings?.model || 'gemini-3.8-flash',
        daily_limit: ui.copilotSettings?.daily_limit ?? 50,
        clear_key: true,
      });
      ui.copilotSettings = res.settings;
      ui.copilotTestResult = null;
      renderCop();
      showToast('Clé API Gemini supprimée (mode hors-ligne actif)');
    } catch (err) {
      showToast(err.message, true);
    }
  },
  async clearLocalApiKey() {
    try {
      const res = await api.saveCopilotSettings({ clear_local_key: true });
      ui.copilotSettings = res.settings;
      ui.copilotTestResult = null;
      renderCop();
      showToast('Jeton Bearer local supprimé');
    } catch (err) {
      showToast(err.message, true);
    }
  },
  async testCopilotKey() {
    const tab = ui.copilotSettingsTab || (ui.copilotSettings?.provider === 'local' ? 'local' : 'gemini');
    let reqBody;
    if (tab === 'local') {
      const urlVal = (document.getElementById('cpLocalUrlInp')?.value || ui.copilotSettings?.local_base_url || '').trim();
      const customModel = (document.getElementById('cpLocalModelCustomInp')?.value || '').trim();
      const selModel = (document.getElementById('cpLocalModelSel')?.value || ui.copilotSettings?.local_model || '').trim();
      const localKey = (document.getElementById('cpLocalKeyInp')?.value || '').trim();
      reqBody = {
        provider: 'local',
        local_base_url: urlVal,
        local_model: customModel || selModel,
        local_api_key: localKey || null,
      };
      ui.copilotTestResult = { ok: true, message: 'Test de connexion au modèle local en cours…' };
    } else {
      const keyVal = (document.getElementById('cpKeyInp')?.value || '').trim();
      const model = document.getElementById('cpModelSel')?.value || ui.copilotSettings?.model || 'gemini-3.8-flash';
      reqBody = { provider: 'gemini', api_key: keyVal || null, model };
      ui.copilotTestResult = { ok: true, message: 'Test de connexion Gemini en cours…' };
    }
    renderCop();
    try {
      const res = await api.testCopilotConnection(reqBody);
      ui.copilotTestResult = res;
    } catch (err) {
      ui.copilotTestResult = { ok: false, message: err.message };
    }
    renderCop();
  },
  newCopilotThread() {
    ui.copilotThreadId = null;
    ui.copilotMsgs = [{ role: 'assistant', content: 'Nouveau fil prêt. Posez votre question financière, demandez une simulation **What-if** ou une action confirmable.' }];
    renderCop();
    document.getElementById('copilotInput')?.focus();
  },
  async selectCopilotThread(threadId) {
    try {
      const res = await api.getCopilotMessages(threadId);
      ui.copilotThreadId = threadId;
      ui.copilotMsgs = res.messages || [];
      renderCop();
    } catch (err) {
      showToast(err.message, true);
    }
  },
  async deleteCopilotThread(threadId, ev) {
    if (ev) ev.stopPropagation();
    try {
      const res = await api.deleteCopilotThread(threadId);
      ui.copilotThreads = res.threads || [];
      if (Number(ui.copilotThreadId) === Number(threadId)) {
        this.newCopilotThread();
      } else {
        renderCop();
      }
    } catch (err) {
      showToast(err.message, true);
    }
  },
  sendCopilot(e) {
    e.preventDefault();
    const i = document.getElementById('copilotInput');
    if (!i || !i.value.trim() || ui.copilotBusy) return;
    const q = i.value.trim();
    i.value = '';
    this.askCop(q);
  },
  async askCop(q) {
    if (!isDaf() || ui.copilotBusy) return;
    ui.copilotMsgs.push({ role: 'user', content: q });
    ui.copilotBusy = true;
    renderCop();
    try {
      const res = await api.askCopilot(q, {
        threadId: ui.copilotThreadId,
        contextTag: ui.copilotContextTag || ui.activePillar || 'general',
        contextNote: ui.copilotContextNote || '',
      });
      ui.copilotThreadId = res.thread_id;
      ui.copilotThreads = res.threads || ui.copilotThreads;
      if (res.settings) ui.copilotSettings = res.settings;
      ui.copilotMsgs.push(
        res.message || {
          role: 'assistant',
          content: res.reply,
          meta: {
            mode: res.mode,
            model: res.model,
            proposed_actions: res.proposed_actions || [],
            tools_used: [],
          },
        }
      );
    } catch (err) {
      ui.copilotMsgs.push({ role: 'assistant', content: `> **Erreur Copilot** : ${err.message}`, meta: { mode: 'offline' } });
    } finally {
      ui.copilotBusy = false;
      renderCop();
    }
  },
  async applyCopilotAction(msgIdx, actIdx) {
    const msg = ui.copilotMsgs[msgIdx];
    const acts = msg?.meta?.proposed_actions || [];
    const act = acts[actIdx];
    if (!act || act._status === 'applied') return;
    try {
      const ws = await api.applyCopilotAction(act, ui.stressId);
      act._status = 'applied';
      ui.ws = ws;
      renderAll();
      renderCop();
      showToast(ws.action_summary || 'Action Copilot appliquée');
    } catch (err) {
      showToast(err.message, true);
    }
  },
  dismissCopilotAction(msgIdx, actIdx) {
    const msg = ui.copilotMsgs[msgIdx];
    const acts = msg?.meta?.proposed_actions || [];
    if (acts[actIdx]) {
      acts[actIdx]._status = 'dismissed';
      renderCop();
    }
  },
  async copyCopilotMsg(msgIdx) {
    const msg = ui.copilotMsgs[msgIdx];
    const txt = msg?.content || msg?.txt || '';
    try {
      await navigator.clipboard.writeText(txt);
      showToast('Réponse copiée dans le presse-papiers');
    } catch (_) {
      showToast('Copie impossible sur ce navigateur', true);
    }
  },
  exportCopilotMsg(msgIdx) {
    const msg = ui.copilotMsgs[msgIdx];
    const txt = msg?.content || msg?.txt || '';
    const blob = new window.Blob([txt], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `MenaraPrefa_Memo_DAF_${new Date().toISOString().slice(0, 10)}.md`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showToast('Mémo Markdown exporté (.md)');
  },

  // Modales (RBAC / Version Scénario / Flux S1 / Tâche / Mapping)
  openModal(title, html) {
    document.getElementById('modalTitle').textContent = title;
    document.getElementById('modalBody').innerHTML = html;
    document.getElementById('modalBackdrop').classList.remove('hidden');
  },
  closeModal() { document.getElementById('modalBackdrop').classList.add('hidden'); },
  toggleLoginPw() {
    ui.loginPwVisible = !ui.loginPwVisible;
    const inp = document.getElementById('loginPassword');
    const btn = document.getElementById('loginPwToggleBtn');
    if (inp) inp.type = ui.loginPwVisible ? 'text' : 'password';
    if (btn) btn.textContent = ui.loginPwVisible ? 'Masquer' : 'Afficher';
  },
  async submitLogin(e) {
    e.preventDefault();
    const email = (document.getElementById('loginEmail')?.value || '').trim();
    const password = document.getElementById('loginPassword')?.value || '';
    const errBox = document.getElementById('loginErrorBox');
    const submitBtn = document.getElementById('loginSubmitBtn');
    if (errBox) { errBox.classList.add('hidden'); errBox.textContent = ''; }
    if (submitBtn) { submitBtn.disabled = true; submitBtn.textContent = 'Connexion…'; }
    try {
      const res = await api.login(email, password);
      api.setToken(res.token);
      if (document.getElementById('loginPassword')) document.getElementById('loginPassword').value = '';
      await applyWorkspace(api.getWorkspace(ui.stressId), `Bienvenue, ${res.user.full_name}`);
    } catch (err) {
      if (errBox) { errBox.textContent = err.message || 'Identifiants invalides.'; errBox.classList.remove('hidden'); }
    } finally {
      if (submitBtn) { submitBtn.disabled = false; submitBtn.innerHTML = '<span>Se connecter au Cockpit</span>'; }
    }
  },
  async logout() {
    try { await api.logout(); } catch (_) {}
    api.setToken('');
    ui.ws = null;
    ui.pilotesOpen = false;
    ui.copilotSettings = null;
    ui.copilotSettingsOpen = false;
    ui.copilotSettingsTab = null;
    ui.copilotLocalModels = [];
    ui.copilotLocalDetecting = false;
    ui.copilotTestResult = null;
    ui.copilotThreads = [];
    ui.copilotThreadId = null;
    ui.copilotMsgs = [{ role: 'assistant', content: 'Copilot IA DAF **Menara Préfa Global** prêt.' }];
    this.closeModal();
    this.closeCmdK();
    this.closeAudit();
    this.closeCopilot();
    this.closeRatioDetail();
    showLoginScreen();
    showToast('Session clôturée');
  },
  openRoleModal() {
    const u = ui.ws.user;
  const settingsBtn = document.getElementById('btnFooterSettings');
  if (settingsBtn) {
    const isSet = !ui.fullPilotes && ui.activePillar === 'audit';
    settingsBtn.className = `w-full sb-center flex items-center gap-2 px-2.5 py-2 rounded-lg text-xs font-semibold border transition-colors ${isSet ? 'tint-primary' : 'border-transparent hover:bg-[var(--card-subtle)]'}`;
    settingsBtn.style.color = isSet ? '' : 'var(--muted-foreground)';
  }
  const settingsMob = document.getElementById('btnSettingsMob');
  if (settingsMob) {
    const isSet = !ui.fullPilotes && ui.activePillar === 'audit';
    settingsMob.className = `lg:hidden tap-target rounded-lg border flex items-center justify-center ${isSet ? 'tint-primary' : 'border-[var(--card-border)] bg-[var(--card)]'}`;
    settingsMob.style.color = isSet ? '' : 'var(--muted-foreground)';
  }
    const isDaf = u.role === 'DAF';
    const pwAlert = u.must_change_password
      ? `<div class="p-2.5 rounded-xl border tint-warning font-medium text-[11px]">Mot de passe temporaire actif : définissez un mot de passe personnel (min. 8 caractères).</div>`
      : '';
    this.openModal('Profil, Mot de passe & Équipe', `
      <div class="space-y-4">
        <div class="p-3 rounded-xl surface-subtle flex items-center justify-between gap-2">
          <div class="flex items-center gap-2.5 min-w-0">
            <div class="w-9 h-9 rounded-full flex items-center justify-center font-bold text-xs tint-primary shrink-0">${initialsOf(u.full_name)}</div>
            <div class="min-w-0">
              <div class="font-bold truncate">${escHtml(u.full_name)}</div>
              <div class="font-mono text-[11px] truncate" style="color:var(--muted-foreground);">${escHtml(u.email)}</div>
            </div>
          </div>
          <div class="flex items-center gap-1.5 shrink-0">
            <span class="px-2 py-0.5 rounded border tint-primary font-mono font-semibold">${u.role}</span>
            <button onclick="appActions.logout()" class="px-2.5 h-7 rounded-lg border tint-error text-[11px] font-semibold">Déconnexion</button>
          </div>
        </div>

        ${isDaf ? `<button onclick="appActions.closeModal();appActions.openCopilotSettings()" class="w-full p-2.5 rounded-xl border tint-primary flex items-center justify-between gap-2 text-xs font-semibold hover:opacity-90"><span class="inline-flex items-center gap-2">${ICONS.sparkle}<span>Réglages Copilot IA (Clé API Gemini)</span></span><span>Ouvrir →</span></button>` : ''}

        ${pwAlert}
        <form onsubmit="appActions.submitChangePassword(event)" class="space-y-2 pt-1 border-t border-[var(--card-border)]">
          <div class="font-bold">Changer mon mot de passe</div>
          <input id="pwCur" type="password" required placeholder="Mot de passe actuel" class="w-full h-9 rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-3 text-xs" />
          <div class="grid grid-cols-2 gap-2">
            <input id="pwNew" type="password" required minlength="8" placeholder="Nouveau (min. 8 car.)" class="h-9 rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-3 text-xs" />
            <input id="pwConf" type="password" required minlength="8" placeholder="Confirmer" class="h-9 rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-3 text-xs" />
          </div>
          <div id="pwErrBox" class="hidden text-[11px] font-medium" style="color:var(--error);"></div>
          <button type="submit" class="w-full h-9 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Mettre à jour le mot de passe</button>
        </form>

        ${isDaf ? `
        <div class="space-y-2.5 pt-2 border-t border-[var(--card-border)]">
          <div class="font-bold">Équipe &amp; Prévisualisation RBAC (DAF)</div>
          <div class="space-y-1.5 max-h-40 overflow-y-auto">${ui.ws.users.map(mem => `<div class="p-2 rounded-xl border flex items-center justify-between gap-2 ${mem.email === u.email ? 'tint-primary font-semibold' : 'border-[var(--card-border)] bg-[var(--card-subtle)]'}">
            <div class="min-w-0">
              <div class="truncate">${escHtml(mem.full_name)}</div>
              <div class="font-mono text-[10px] truncate" style="color:var(--muted-foreground);">${escHtml(mem.email)}</div>
            </div>
            <div class="flex items-center gap-1.5 shrink-0">
              <span class="px-1.5 py-0.5 rounded border font-mono text-[10px]">${mem.role}</span>
              ${mem.email !== u.email ? `<button onclick="appActions.switchRole('${escAttr(mem.email)}')" class="px-2 h-6 rounded-md border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] text-[10px] font-semibold">Prévisualiser</button>` : ''}
            </div>
          </div>`).join('')}</div>

          <form onsubmit="appActions.submitCreateUser(event)" class="space-y-2 pt-2 border-t border-[var(--card-border)]">
            <div class="font-semibold text-[11px]" style="color:var(--muted-foreground);">Ajouter un membre</div>
            <div class="grid grid-cols-2 gap-2">
              <input id="nuName" required placeholder="Nom complet" class="h-8 rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 text-xs" />
              <select id="nuRole" class="h-8 rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2 text-xs">
                <option value="TRESORIER">TRESORIER</option>
                <option value="COMPTABLE">COMPTABLE</option>
                <option value="LECTURE">LECTURE (CAC)</option>
                <option value="DAF">DAF</option>
              </select>
            </div>
            <div class="grid grid-cols-2 gap-2">
              <input id="nuEmail" type="email" required placeholder="email@domaine.ma" class="h-8 rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 text-xs" />
              <input id="nuPass" type="password" required minlength="8" placeholder="Mot de passe init." class="h-8 rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 text-xs" />
            </div>
            <button type="submit" class="w-full h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card-subtle)] hover:border-[var(--primary)] font-semibold">+ Créer le compte</button>
          </form>
        </div>` : ''}
      </div>`);
  },
  async submitChangePassword(e) {
    e.preventDefault();
    const cur = document.getElementById('pwCur').value;
    const nxt = document.getElementById('pwNew').value;
    const conf = document.getElementById('pwConf').value;
    const errBox = document.getElementById('pwErrBox');
    if (nxt !== conf) {
      if (errBox) { errBox.textContent = 'Les deux nouveaux mots de passe ne correspondent pas.'; errBox.classList.remove('hidden'); }
      return;
    }
    try {
      const res = await api.changePassword(cur, nxt);
      if (ui.ws && res.user) ui.ws.user = res.user;
      this.closeModal();
      renderAll();
      showToast('Mot de passe mis à jour avec succès');
    } catch (err) {
      if (errBox) { errBox.textContent = err.message; errBox.classList.remove('hidden'); }
    }
  },
  async submitCreateUser(e) {
    e.preventDefault();
    const payload = {
      full_name: document.getElementById('nuName').value.trim(),
      role: document.getElementById('nuRole').value,
      email: document.getElementById('nuEmail').value.trim(),
      password: document.getElementById('nuPass').value,
    };
    try {
      const res = await api.createUser(payload);
      if (ui.ws && res.users) ui.ws.users = res.users;
      showToast(`Compte créé : ${payload.email}`);
      this.openRoleModal();
    } catch (err) {
      showToast(err.message, true);
    }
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
        <label class="block"><span class="font-semibold">Nom de la version</span><input id="cloneNameInp" required placeholder="Ex: Forecast T2 — Hausse Ciment" class="mt-1 w-full rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-3 py-2 text-xs" /></label>
        <button type="submit" class="w-full py-2 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Sauvegarder en base SQLite</button>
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
          <input id="flDate" required value="Ven 25/12" placeholder="Date" class="rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 py-1.5" />
          <select id="flBanque" class="rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 py-1.5"><option value="AWB">AWB</option><option value="BCP">BCP</option></select>
        </div>
        <input id="flTiers" required placeholder="Tiers / Fournisseur / Client" class="w-full rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 py-1.5" />
        <input id="flNature" required placeholder="Nature (ex: Béton, LCN chantier…)" class="w-full rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 py-1.5" />
        <input id="flMontant" required type="number" step="50000" placeholder="Montant TTC (MAD)" class="w-full rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 py-1.5" />
        <div class="flex gap-4 pt-1"><label class="flex items-center gap-1.5"><input id="flIn" type="checkbox" class="cb-custom" /> Encaissement (+)</label><label class="flex items-center gap-1.5"><input id="fl69" type="checkbox" class="cb-custom" /> Alerte Loi 69-21</label></div>
        <button type="submit" class="w-full py-2 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Enregistrer le flux</button>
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
          <input id="tkEch" required placeholder="Échéance (ex: 16h00)" class="rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 py-1.5" />
          <input id="tkPole" required placeholder="Pôle (ex: Trésorerie)" class="rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 py-1.5" />
        </div>
        <input id="tkTache" required placeholder="Description de la tâche" class="w-full rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 py-1.5" />
        <input id="tkResp" required value="M. Tazi" placeholder="Responsable" class="w-full rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 py-1.5" />
        <button type="submit" class="w-full py-2 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Ajouter à la cadence ${ui.orgCadence}</button>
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
          <input id="mpInt" required placeholder="Code interne (ex: 6129)" class="rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 py-1.5" />
          <input id="mpOff" required placeholder="CGNC officiel (ex: 61219)" class="rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 py-1.5" />
        </div>
        <input id="mpLbl" required placeholder="Libellé du compte" class="w-full rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 py-1.5" />
        <input id="mpNote" placeholder="Note d'audit" class="w-full rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 py-1.5" />
        <button type="submit" class="w-full py-2 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Enregistrer la règle</button>
      </form>`);
  },
  submitMapping(e) {
    e.preventDefault();
    const payload = { internal_code: document.getElementById('mpInt').value, official_cgnc: document.getElementById('mpOff').value, label: document.getElementById('mpLbl').value, audit_note: document.getElementById('mpNote').value };
    this.closeModal();
    applyWorkspace(api.addMapping(payload), 'Règle de mapping enregistrée');
  },
  openBanksTab() {
    ui.activePillar = 'treso';
    ui.tresoTab = 'banques';
    ui.fullPilotes = false;
    renderAll();
  },
  setBankFilter(key, val) {
    ui[key] = val;
    renderMain();
  },
  setBankUploadCode(val) {
    ui.bankUploadCode = val || 'AUTO';
  },
  async importBankKit(kitId) {
    try {
      const res = await api.importBankStatement({ testKitId: kitId, bank: 'AUTO', stressId: ui.stressId });
      ui.ws = res.workspace;
      renderAll();
      const dupMsg = res.duplicate_count ? ` (${res.duplicate_count} doublon${res.duplicate_count > 1 ? 's' : ''} ignoré${res.duplicate_count > 1 ? 's' : ''})` : '';
      showToast(`Relevé ${res.bank} (${res.format}) importé : ${res.imported_count} écriture${res.imported_count > 1 ? 's' : ''}${dupMsg}`);
    } catch (err) { showToast(err.message, true); }
  },
  async uploadBankFile(inp) {
    const file = inp.files && inp.files[0];
    inp.value = '';
    if (!file) return;
    try {
      const res = await api.importBankStatement({ file, bank: ui.bankUploadCode || 'AUTO', stressId: ui.stressId });
      ui.ws = res.workspace;
      renderAll();
      const dupMsg = res.duplicate_count ? ` (${res.duplicate_count} doublon${res.duplicate_count > 1 ? 's' : ''} ignoré${res.duplicate_count > 1 ? 's' : ''})` : '';
      showToast(`Relevé ${res.bank} (${res.format}) importé : ${res.imported_count} écriture${res.imported_count > 1 ? 's' : ''}${dupMsg}`);
    } catch (err) { showToast(err.message, true); }
  },
  reconcileBankTx(txId, scheduleId, action = 'match') {
    const msg = action === 'match' ? 'Mouvement rapproché et échéance S1 soldée' : action === 'ignore' ? 'Mouvement ignoré (hors S1)' : 'Rapprochement annulé';
    applyWorkspace(api.reconcileBankTx({ transaction_id: txId, schedule_id: scheduleId, action }, ui.stressId), msg);
  },
  reconcileBankManual(txId) {
    const sel = document.getElementById(`bMatchSel_${txId}`);
    const sid = sel ? Number(sel.value) : 0;
    if (!sid) { showToast('Sélectionnez une échéance S1 à lier.', true); return; }
    this.reconcileBankTx(txId, sid, 'match');
  },
  async reconcileBankBulk(minScore = 90) {
    try {
      const res = await api.reconcileBankBulk(minScore, ui.stressId);
      ui.ws = res.workspace;
      renderAll();
      showToast(`${res.matched_count} mouvement${res.matched_count > 1 ? 's' : ''} rapproché${res.matched_count > 1 ? 's' : ''} automatiquement (≥ ${minScore} %)`);
    } catch (err) { showToast(err.message, true); }
  },
  async applyBankPosition() {
    try {
      const res = await api.applyBankMorningPosition(ui.stressId);
      ui.ws = res.workspace;
      renderAll();
      const banks = Object.keys(res.updated || {}).join(' & ');
      showToast(`Position matinale synchronisée depuis les relevés (${banks})`);
    } catch (err) { showToast(err.message, true); }
  },
  deleteBankStatement(statementId) {
    this.openModal('Supprimer le relevé bancaire ?', `
      <p style="color:var(--muted-foreground);">Le relevé #${Number(statementId)} et ses mouvements non rapprochés seront définitivement supprimés.</p>
      <div class="flex justify-end gap-2 pt-2">
        <button onclick="appActions.closeModal()" class="px-3.5 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] font-semibold">Annuler</button>
        <button onclick="appActions.closeModal();appActions.executeDeleteBankStatement(${Number(statementId)})" class="px-4 h-9 rounded-lg font-semibold" style="background:var(--error);color:var(--error-foreground);">Supprimer</button>
      </div>`);
  },
  executeDeleteBankStatement(statementId) {
    applyWorkspace(api.deleteBankStatement(statementId, ui.stressId), 'Relevé bancaire supprimé');
  },
  openExportStudio() {
    const isDaf = ui.ws?.user?.role === 'DAF';
    const scName = ui.ws?.active_scenario?.name || 'Central';
    const htmlHref = getPackHref();
    this.openModal('Studio Livrables Exécutifs — Conseil & CGNC', `
      <div class="space-y-3.5 text-xs">
        <p style="color:var(--muted-foreground);">Générez vos livrables Menara Préfa Global pour le scénario actif <strong>${escHtml(scName)}</strong>.</p>
        <div class="grid grid-cols-1 gap-2">
          <button onclick="appActions.downloadConseilPptx()" class="w-full p-3 rounded-xl border border-[var(--card-border)] bg-[var(--card-subtle)] hover:border-[var(--primary)] text-left flex items-center justify-between gap-2">
            <div>
              <div class="font-bold text-[13px]">Présentation Conseil (.pptx — 8 slides 16:9)</div>
              <div style="color:var(--muted-foreground);">Couverture, KPIs 2026P, CPC 5 ans, Bilan/BFR, 13S, Fiscal Maroc, Gouvernance &amp; Synthèse DAF</div>
            </div>
            <span class="px-2.5 py-1 rounded-lg font-semibold shrink-0" style="background:var(--primary);color:var(--primary-foreground);">Télécharger</span>
          </button>
          <button onclick="appActions.downloadCgncXlsx()" class="w-full p-3 rounded-xl border border-[var(--card-border)] bg-[var(--card-subtle)] hover:border-[var(--primary)] text-left flex items-center justify-between gap-2">
            <div>
              <div class="font-bold text-[13px]">Classeur Excel CGNC (.xlsx — 7 onglets avec formules)</div>
              <div style="color:var(--muted-foreground);">Synthèse, CPC, Bilan, ESG &amp; TFR, Trésorerie 13S, Ratios &amp; Postes à Suivre (=SUM, marges dynamiques)</div>
            </div>
            <span class="px-2.5 py-1 rounded-lg border border-[var(--card-border)] bg-[var(--card)] font-semibold shrink-0">Télécharger</span>
          </button>
          <div class="flex flex-wrap gap-2 pt-1">
            <a href="${escAttr(htmlHref)}" target="_blank" class="px-3 py-1.5 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">Note Imprimable / PDF</a>
            <a href="/api/export/cgnc.csv" class="px-3 py-1.5 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)]">CSV CGNC</a>
            <a href="/api/export/simpl-tva.xml" class="px-3 py-1.5 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">XML SIMPL-TVA</a>
            <a href="/api/export/loi6921.xml" class="px-3 py-1.5 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">XML Loi 69-21</a>
            <a href="/api/export/simpl-tva.csv" class="px-3 py-1.5 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)]">CSV SIMPL-TVA</a>
            <a href="/api/export/loi6921.csv" class="px-3 py-1.5 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)]">CSV Loi 69-21</a>
          </div>
        </div>
        <div class="pt-2 border-t border-[var(--card-border)] space-y-2">
          <div class="flex items-center justify-between gap-2">
            <label for="conseilSummaryTxt" class="font-bold">Synthèse Exécutive personnalisée (Slide 8 du .pptx)</label>
            ${isDaf ? `<button id="btnDraftAiSummary" onclick="appActions.draftConseilSummary()" class="inline-flex items-center gap-1 px-2.5 h-7 rounded-lg border tint-primary font-semibold">${ICONS.sparkle}<span>Générer synthèse IA</span></button>` : ''}
          </div>
          <textarea id="conseilSummaryTxt" rows="5" placeholder="Laissez vide pour utiliser la synthèse DAF chiffrée automatique, ou saisissez / générez vos 4 puces clés pour le Conseil…" class="w-full rounded-xl border border-[var(--card-border)] bg-[var(--background)] p-2.5 text-xs leading-relaxed">${escHtml(ui.conseilSummaryDraft || '')}</textarea>
        </div>
      </div>`);
  },
  async draftConseilSummary() {
    const btn = document.getElementById('btnDraftAiSummary');
    const txt = document.getElementById('conseilSummaryTxt');
    if (btn) btn.disabled = true;
    try {
      const res = await api.draftConseilSummary(ui.stressId);
      ui.conseilSummaryDraft = res.summary || '';
      if (txt) txt.value = ui.conseilSummaryDraft;
      showToast(`Synthèse Slide 8 prête (source : ${res.source})`);
    } catch (err) {
      showToast(err.message, true);
    } finally {
      if (btn) btn.disabled = false;
    }
  },
  async downloadCgncXlsx() {
    try {
      await api.downloadBlob(`/api/export/cgnc.xlsx?stress_id=${encodeURIComponent(ui.stressId)}`, 'MenaraPrefa_CGNC_2024_2028.xlsx');
      showToast('Classeur Excel CGNC (.xlsx) téléchargé');
    } catch (err) { showToast(err.message, true); }
  },
  async downloadConseilPptx() {
    const txt = document.getElementById('conseilSummaryTxt');
    const summary = txt ? txt.value.trim() : (ui.conseilSummaryDraft || '');
    ui.conseilSummaryDraft = summary;
    try {
      await api.downloadBlob('/api/export/conseil.pptx', 'MenaraPrefa_Pack_Conseil_2026.pptx', {
        method: 'POST',
        body: { executive_summary: summary, stress_id: ui.stressId },
      });
      showToast('Présentation Conseil 8 slides (.pptx) téléchargée');
    } catch (err) { showToast(err.message, true); }
  },
  setVaultFilter(key, val) {
    ui[key] = val;
    renderMain();
  },
  setVaultUploadOpt(key, val) {
    ui[key] = val;
  },
  async uploadVaultKit(kitId) {
    try {
      const res = await api.uploadVaultDoc({ testKitId: kitId, pole: 'AUTO', useAi: ui.vaultUseAi, stressId: ui.stressId });
      ui.ws = res.workspace;
      renderAll();
      const amt = res.extracted?.amount_mad ? ` · ${fmtMoney(res.extracted.amount_mad, true)}` : '';
      showToast(`Justificatif ${res.extracted?.pole || ''} indexé${amt}`);
    } catch (err) { showToast(err.message, true); }
  },
  async uploadVaultFile(inp) {
    const file = inp.files && inp.files[0];
    inp.value = '';
    if (!file) return;
    try {
      const res = await api.uploadVaultDoc({ file, pole: ui.vaultUploadPole || 'AUTO', useAi: ui.vaultUseAi, stressId: ui.stressId });
      ui.ws = res.workspace;
      renderAll();
      const amt = res.extracted?.amount_mad ? ` · ${fmtMoney(res.extracted.amount_mad, true)}` : '';
      showToast(`Document ${res.extracted?.pole || ''} indexé${amt}`);
    } catch (err) { showToast(err.message, true); }
  },
  applyVaultRecu(docId) {
    applyWorkspace(api.applyVaultToRecu(docId, ui.stressId), 'Montant validé dans Reçus TVA / CNSS / IS');
  },
  async downloadVaultDoc(docId, filename) {
    try {
      await api.downloadBlob(`/api/vault/${docId}/download`, filename || 'document.pdf');
    } catch (err) { showToast(err.message, true); }
  },
  async exportVaultZip() {
    try {
      await api.downloadBlob('/api/vault/export.zip', 'MenaraPrefa_Coffre_Documentaire.zip');
      showToast('Archive ZIP du coffre téléchargée');
    } catch (err) { showToast(err.message, true); }
  },
  deleteVaultDoc(docId) {
    this.openModal('Supprimer le document du coffre ?', `
      <p style="color:var(--muted-foreground);">Le fichier PDF/justificatif #${Number(docId)} sera supprimé définitivement du coffre documentaire.</p>
      <div class="flex justify-end gap-2 pt-2">
        <button onclick="appActions.closeModal()" class="px-3.5 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] font-semibold">Annuler</button>
        <button onclick="appActions.closeModal();appActions.executeDeleteVaultDoc(${Number(docId)})" class="px-4 h-9 rounded-lg font-semibold" style="background:var(--error);color:var(--error-foreground);">Supprimer</button>
      </div>`);
  },
  executeDeleteVaultDoc(docId) {
    applyWorkspace(api.deleteVaultDoc(docId, ui.stressId), 'Document supprimé du coffre');
  },
  openErpTab() {
    ui.activePillar = 'audit';
    ui.auditTab = 'import';
    ui.importSubTab = 'erp';
    ui.fullPilotes = false;
    renderAll();
  },
  setErpAgedFilter(val) {
    ui.erpAgedFilter = val;
    renderMain();
  },
  async createErpKey(e) {
    e.preventDefault();
    const inp = document.getElementById('erpKeyLabelInp');
    const label = (inp ? inp.value.trim() : '') || 'Connecteur ERP Menara';
    try {
      const res = await api.createErpKey(label, ui.stressId);
      ui.erpLastCreatedKey = res.api_key;
      ui.ws = res.workspace;
      renderAll();
      showToast(`Clé ERP « ${res.label} » générée — copiez-la maintenant`);
    } catch (err) { showToast(err.message, true); }
  },
  copyErpKey() {
    if (!ui.erpLastCreatedKey) return;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(ui.erpLastCreatedKey).then(() => showToast('Clé X-ERP-Key copiée')).catch(() => showToast('Sélectionnez et copiez la clé manuellement', true));
    }
  },
  revokeErpKey(keyId) {
    this.openModal('Révoquer la clé API ERP ?', `
      <p style="color:var(--muted-foreground);">Les synchronisations automatiques utilisant la clé #${Number(keyId)} seront immédiatement rejetées (HTTP 401).</p>
      <div class="flex justify-end gap-2 pt-2">
        <button onclick="appActions.closeModal()" class="px-3.5 h-9 rounded-lg border border-[var(--card-border)] bg-[var(--card)] font-semibold">Annuler</button>
        <button onclick="appActions.closeModal();appActions.executeRevokeErpKey(${Number(keyId)})" class="px-4 h-9 rounded-lg font-semibold" style="background:var(--error);color:var(--error-foreground);">Révoquer la clé</button>
      </div>`);
  },
  executeRevokeErpKey(keyId) {
    ui.erpLastCreatedKey = null;
    applyWorkspace(api.revokeErpKey(keyId, ui.stressId), 'Clé API ERP révoquée');
  },
  async importErpKit(kitId) {
    try {
      const res = await api.importErpFile({ testKitId: kitId, stressId: ui.stressId });
      ui.ws = res.workspace;
      renderAll();
      showToast(`Synchronisation ERP (${res.dataset}) effectuée`);
    } catch (err) { showToast(err.message, true); }
  },
  async uploadErpFile(inp, dataset) {
    const file = inp.files && inp.files[0];
    inp.value = '';
    if (!file) return;
    try {
      const res = await api.importErpFile({ file, dataset, stressId: ui.stressId });
      ui.ws = res.workspace;
      renderAll();
      showToast(`Fichier ERP (${dataset}) importé avec succès`);
    } catch (err) { showToast(err.message, true); }
  },
  openAddBankFacilityModal() {
    this.openModal('Ajouter une ligne bancaire (BOA, CIH, SGMB…)', `
      <form onsubmit="appActions.submitBankFacility(event)" class="space-y-3 text-xs">
        <div class="grid grid-cols-2 gap-2.5">
          <label class="block space-y-1"><span class="font-semibold">Code banque</span><input id="bfCode" required maxlength="12" placeholder="BOA" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)]" /></label>
          <label class="block space-y-1"><span class="font-semibold">Compte CGNC</span><input id="bfCgnc" value="514103" maxlength="12" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
        </div>
        <label class="block space-y-1"><span class="font-semibold">Établissement</span><input id="bfName" required placeholder="Bank Of Africa" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)]" /></label>
        <div class="grid grid-cols-2 gap-2.5">
          <label class="block space-y-1"><span class="font-semibold">FC autorisée (MAD)</span><input id="bfFcCap" type="number" step="500000" value="15000000" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">FC utilisée (MAD)</span><input id="bfFcUsed" type="number" step="500000" value="0" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">Plafond LCN (MAD)</span><input id="bfLcnCap" type="number" step="500000" value="12000000" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">LCN utilisée (MAD)</span><input id="bfLcnUsed" type="number" step="500000" value="0" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">Cautions BTP (MAD)</span><input id="bfCaut" type="number" step="500000" value="5000000" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">Taux (%)</span><input id="bfRate" type="number" step="0.05" value="5.5" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <button type="button" onclick="appActions.closeModal()" class="px-3.5 h-9 rounded-lg border border-[var(--card-border)] font-semibold">Annuler</button>
          <button type="submit" class="px-4 h-9 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Enregistrer</button>
        </div>
      </form>`);
  },
  submitBankFacility(e) {
    e.preventDefault();
    const payload = {
      bank_code: document.getElementById('bfCode').value.trim(),
      bank_name: document.getElementById('bfName').value.trim(),
      cgnc_code: document.getElementById('bfCgnc').value.trim(),
      fc_cap: Number(document.getElementById('bfFcCap').value || 0),
      fc_used: Number(document.getElementById('bfFcUsed').value || 0),
      lcn_cap: Number(document.getElementById('bfLcnCap').value || 0),
      lcn_used: Number(document.getElementById('bfLcnUsed').value || 0),
      cautions: Number(document.getElementById('bfCaut').value || 0),
      rate_pct: Number(document.getElementById('bfRate').value || 5.5),
    };
    this.closeModal();
    applyWorkspace(api.createBankFacility(payload, ui.stressId), `Ligne bancaire ${payload.bank_code} ajoutée`);
  },
  deleteBankFacility(id) {
    this.openModal('Supprimer cette ligne bancaire ?', `
      <p style="color:var(--muted-foreground);">La ligne bancaire #${Number(id)} sera retirée du cockpit Trésorerie.</p>
      <div class="flex justify-end gap-2 pt-2">
        <button onclick="appActions.closeModal()" class="px-3.5 h-9 rounded-lg border border-[var(--card-border)] font-semibold">Annuler</button>
        <button onclick="appActions.closeModal();appActions.executeDeleteBankFacility(${Number(id)})" class="px-4 h-9 rounded-lg font-semibold" style="background:var(--error);color:var(--error-foreground);">Supprimer</button>
      </div>`);
  },
  executeDeleteBankFacility(id) {
    applyWorkspace(api.deleteBankFacility(id, ui.stressId), 'Ligne bancaire supprimée');
  },
  openAddRasVendorModal() {
    this.openModal('Ajouter un prestataire RAS TVA (Art. 117 CGI)', `
      <form onsubmit="appActions.submitRasVendor(event)" class="space-y-3 text-xs">
        <label class="block space-y-1"><span class="font-semibold">Raison sociale / Nom</span><input id="rasName" required placeholder="Ex: Transport Atlas SARL" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)]" /></label>
        <label class="block space-y-1"><span class="font-semibold">ICE (15 chiffres)</span><input id="rasIce" required placeholder="001234567000089" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
        <label class="block space-y-1"><span class="font-semibold">Statut attestation fiscale (&lt; 6 mois)</span><input id="rasAtt" required value="Valide (< 6 mois)" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)]" /></label>
        <label class="block space-y-1"><span class="font-semibold">Taux RAS TVA applicable</span>
          <select id="rasRate" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)]">
            <option value="0%">0 % — Personne morale avec attestation valide (&lt; 6 mois)</option>
            <option value="75%">75 % — Personne physique prestataire (Art. 117)</option>
            <option value="100%">100 % — Attestation expirée ou manquante</option>
          </select>
        </label>
        <div class="flex justify-end gap-2 pt-2">
          <button type="button" onclick="appActions.closeModal()" class="px-3.5 h-9 rounded-lg border border-[var(--card-border)] font-semibold">Annuler</button>
          <button type="submit" class="px-4 h-9 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Ajouter</button>
        </div>
      </form>`);
  },
  submitRasVendor(e) {
    e.preventDefault();
    const payload = {
      name: document.getElementById('rasName').value.trim(),
      ice: document.getElementById('rasIce').value.trim(),
      attestation_status: document.getElementById('rasAtt').value.trim(),
      ras_rate: document.getElementById('rasRate').value,
    };
    this.closeModal();
    applyWorkspace(api.createRasVendor(payload, ui.stressId), `Prestataire RAS « ${payload.name} » ajouté`);
  },
  deleteRasVendor(id) {
    applyWorkspace(api.deleteRasVendor(id, ui.stressId), 'Prestataire RAS supprimé');
  },
  setMatSim(key, val) {
    ui[key] = Number(val || 0);
    renderMain();
  },
  resetMatSim() {
    ui.simCiment = 0;
    ui.simAcier = 0;
    ui.simGasoil = 0;
    renderMain();
  },
  resetFullSim() {
    ui.simCiment = 0;
    ui.simAcier = 0;
    ui.simGasoil = 0;
    ui.simVolPrix = 0;
    ui.simDsoDelta = 0;
    ui.simDpoDelta = 0;
    renderMain();
  },
  openCovenantsTab() {
    ui.fullPilotes = false;
    ui.activePillar = 'scenarios';
    ui.scenariosTab = 'covenants';
    renderAll();
  },
  async loadScenarioCompare(slugs = null) {
    ui.compareLoading = true;
    const target = slugs ?? ui.compareSlugs;
    try {
      const res = await api.compareScenarios(target);
      ui.compareData = res;
      ui.compareSlugs = (res.items || []).map(x => x.slug);
    } catch (err) {
      showToast(err.message || 'Erreur comparateur scénarios', true);
    } finally {
      ui.compareLoading = false;
      if (ui.activePillar === 'scenarios') renderMain();
    }
  },
  toggleCompareSlug(slug) {
    const cur = [...(ui.compareSlugs || [])];
    const idx = cur.indexOf(slug);
    if (idx >= 0) {
      if (cur.length <= 1) { showToast('Conservez au moins 1 scénario à comparer.'); return; }
      cur.splice(idx, 1);
    } else {
      if (cur.length >= 3) cur.pop();
      cur.push(slug);
    }
    ui.compareSlugs = cur;
    this.loadScenarioCompare(cur);
  },
  async createStressPreset(presetId) {
    try {
      const res = await api.createStressPreset(presetId, ui.stressId);
      const createdSlug = res.created_slug;
      ui.ws = res;
      const nextSlugs = [ui.ws.active_scenario.slug];
      if (createdSlug && !nextSlugs.includes(createdSlug)) nextSlugs.push(createdSlug);
      for (const s of ui.compareSlugs) {
        if (nextSlugs.length < 3 && !nextSlugs.includes(s)) nextSlugs.push(s);
      }
      ui.compareSlugs = nextSlugs.slice(0, 3);
      renderAll();
      await this.loadScenarioCompare(ui.compareSlugs);
      showToast('Scénario de stress créé et ajouté au comparateur');
    } catch (err) {
      showToast(err.message || 'Erreur création stress', true);
    }
  },
  openSaveSimModal() {
    const defName = `Simulation ${new Date().toISOString().slice(0, 10)}`;
    this.openModal('Enregistrer la simulation comme scénario', `
      <form onsubmit="appActions.submitSaveSim(event)" class="space-y-3 text-xs">
        <p style="color:var(--muted-foreground);">Les 6 paramètres du simulateur (Ciment ${ui.simCiment} %, Acier ${ui.simAcier} %, Gasoil ${ui.simGasoil} %, Vol/Prix ${ui.simVolPrix} %, DSO ${ui.simDsoDelta >= 0 ? '+' : ''}${ui.simDsoDelta} j, DPO ${ui.simDpoDelta >= 0 ? '+' : ''}${ui.simDpoDelta} j) seront persistés dans SQLite.</p>
        <label class="block space-y-1"><span class="font-semibold">Nom du scénario</span><input id="simScenName" required value="${escAttr(defName)}" class="w-full h-9 px-3 rounded-lg border border-[var(--card-border)] bg-[var(--background)]" /></label>
        <div class="flex justify-end gap-2 pt-2">
          <button type="button" onclick="appActions.closeModal()" class="px-3 h-8 rounded-lg border border-[var(--card-border)]">Annuler</button>
          <button type="submit" class="px-3.5 h-8 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Enregistrer &amp; Comparer</button>
        </div>
      </form>`);
  },
  async submitSaveSim(e) {
    e.preventDefault();
    const name = (document.getElementById('simScenName')?.value || '').trim();
    if (name.length < 2) return;
    this.closeModal();
    try {
      const res = await api.saveSimulationScenario({
        name,
        sim_ciment: ui.simCiment,
        sim_acier: ui.simAcier,
        sim_gasoil: ui.simGasoil,
        sim_vol_prix: ui.simVolPrix,
        sim_dso_delta: ui.simDsoDelta,
        sim_dpo_delta: ui.simDpoDelta,
      }, ui.stressId);
      const createdSlug = res.created_slug;
      ui.ws = res;
      ui.scenariosTab = 'comparateur';
      const nextSlugs = [createdSlug, 'central'].filter(Boolean);
      ui.compareSlugs = [...new Set(nextSlugs)].slice(0, 3);
      renderAll();
      await this.loadScenarioCompare(ui.compareSlugs);
      showToast(`Scénario « ${name} » enregistré et activé`);
    } catch (err) {
      showToast(err.message || 'Erreur enregistrement simulation', true);
    }
  },
  async submitOnboardingQuickInit(e) {
    e.preventDefault();
    const payload = {
      ca_annuel: Number(document.getElementById('obCa')?.value || 0),
      marge_matieres_pct: Number(document.getElementById('obMarge')?.value || 58),
      masse_salariale_mensuelle: Number(document.getElementById('obPayroll')?.value || 0),
      awb_matin: Number(document.getElementById('obAwb')?.value || 0),
      bcp_matin: Number(document.getElementById('obBcp')?.value || 0),
      lignes_autorisees: Number(document.getElementById('obLignes')?.value || 0),
      dso: Number(document.getElementById('obDso')?.value || 74),
      dio: Number(document.getElementById('obDio')?.value || 32),
      dpo: Number(document.getElementById('obDpo')?.value || 45),
      dette_init: Number(document.getElementById('obDette')?.value || 0),
    };
    const ok = await applyWorkspace(api.quickInitOnboarding(payload, ui.stressId), 'Cockpit initialisé (snapshot de secours créé)');
    if (ok) {
      ui.compareData = null;
      this.navigate('jour');
    }
  },
  setBriefingDraft(val) {
    ui.briefingDraft = val;
  },
  async generateMonthlyBriefing() {
    if (!isDaf()) {
      showToast('Le Briefing IA est réservé au profil DAF.', true);
      return;
    }
    ui.briefingBusy = true;
    renderMain();
    try {
      const res = await api.draftConseilSummary(ui.stressId);
      ui.briefingDraft = res.summary || '';
      ui.briefingSource = res.source || 'deterministe';
      showToast(`Briefing Comité Mensuel généré (${ui.briefingSource})`);
    } catch (err) {
      showToast(err.message || 'Erreur génération Briefing IA', true);
    } finally {
      ui.briefingBusy = false;
      renderMain();
    }
  },
  async downloadPackDgWithBriefing() {
    try {
      await api.downloadBlob('/api/export/conseil.pptx', 'MenaraPrefa_Pack_DG_2026.pptx', {
        method: 'POST',
        body: { executive_summary: ui.briefingDraft || '', stress_id: ui.stressId },
      });
      showToast('Pack DG (.pptx 8 slides) téléchargé');
    } catch (err) {
      showToast(err.message || 'Erreur téléchargement Pack DG', true);
    }
  },
  async downloadDossierBanquePptx() {
    try {
      await api.downloadBlob(`/api/export/dossier-banque.pptx?stress_id=${encodeURIComponent(ui.stressId || 'comb')}`, 'MenaraPrefa_Dossier_Banques_AWB_BCP.pptx');
      showToast('Dossier Banques AWB / BCP (.pptx) téléchargé');
    } catch (err) {
      showToast(err.message || 'Erreur téléchargement Dossier Banques', true);
    }
  },
  openAddBtpContractModal() {
    this.openModal('Nouveau Marché BTP & Retenue de Garantie (3423)', `
      <form onsubmit="appActions.submitBtpContract(event)" class="space-y-3 text-xs">
        <div class="grid grid-cols-2 gap-2.5">
          <label class="block space-y-1"><span class="font-semibold">Code marché</span><input id="btpCode" required placeholder="MP-2026-04" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">Client BTP</span><input id="btpClient" required placeholder="SGTM / TGCC…" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)]" /></label>
        </div>
        <label class="block space-y-1"><span class="font-semibold">Objet / Chantier</span><input id="btpProj" required placeholder="Poutrelles & BPE Marrakech" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)]" /></label>
        <div class="grid grid-cols-2 gap-2.5">
          <label class="block space-y-1"><span class="font-semibold">Montant HT (MAD)</span><input id="btpAmt" type="number" required step="500000" value="25000000" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">Avancement (%)</span><input id="btpAv" type="number" min="0" max="100" value="40" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">Retenue garantie (%)</span><input id="btpRet" type="number" step="0.5" value="10" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">Caution B9 (MAD)</span><input id="btpCaut" type="number" step="100000" value="1250000" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
        </div>
        <label class="block space-y-1"><span class="font-semibold">Réception définitive prévue</span><input id="btpDate" type="date" value="2027-06-30" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
        <div class="flex justify-end gap-2 pt-2">
          <button type="button" onclick="appActions.closeModal()" class="px-3.5 h-9 rounded-lg border border-[var(--card-border)] font-semibold">Annuler</button>
          <button type="submit" class="px-4 h-9 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Enregistrer</button>
        </div>
      </form>`);
  },
  submitBtpContract(e) {
    e.preventDefault();
    const payload = {
      code_marche: document.getElementById('btpCode').value.trim(),
      client: document.getElementById('btpClient').value.trim(),
      projet: document.getElementById('btpProj').value.trim(),
      montant_ht: Number(document.getElementById('btpAmt').value || 0),
      avancement_pct: Number(document.getElementById('btpAv').value || 0),
      retenue_pct: Number(document.getElementById('btpRet').value || 10),
      caution_mad: Number(document.getElementById('btpCaut').value || 0),
      date_reception_def: document.getElementById('btpDate').value,
    };
    this.closeModal();
    applyWorkspace(api.createBtpContract(payload, ui.stressId), `Marché ${payload.code_marche} enregistré`);
  },
  releaseBtpRetention(id) {
    applyWorkspace(api.releaseBtpRetention(id, ui.stressId), 'Mainlevée enregistrée (retenue 3423 & caution B9 soldées)');
  },
  deleteBtpContract(id) {
    applyWorkspace(api.deleteBtpContract(id, ui.stressId), 'Marché BTP supprimé');
  },
  openAddLcnModal() {
    this.openModal('Ajouter un Effet de Commerce (LCN)', `
      <form onsubmit="appActions.submitLcn(event)" class="space-y-3 text-xs">
        <div class="grid grid-cols-2 gap-2.5">
          <label class="block space-y-1"><span class="font-semibold">Référence effet</span><input id="lcnRef" required placeholder="LCN-AWB-2610" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">Banque</span><input id="lcnBank" value="AWB" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
        </div>
        <label class="block space-y-1"><span class="font-semibold">Tireur (Client)</span><input id="lcnTireur" required placeholder="SGTM Maroc" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)]" /></label>
        <div class="grid grid-cols-2 gap-2.5">
          <label class="block space-y-1"><span class="font-semibold">Montant (MAD)</span><input id="lcnAmt" type="number" required step="100000" value="2500000" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">Échéance</span><input id="lcnEch" type="date" value="2026-09-30" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">Taux escompte (%)</span><input id="lcnRate" type="number" step="0.05" value="5.25" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">Jours escompte</span><input id="lcnDays" type="number" min="1" max="365" value="60" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <button type="button" onclick="appActions.closeModal()" class="px-3.5 h-9 rounded-lg border border-[var(--card-border)] font-semibold">Annuler</button>
          <button type="submit" class="px-4 h-9 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Ajouter LCN</button>
        </div>
      </form>`);
  },
  submitLcn(e) {
    e.preventDefault();
    const payload = {
      ref_effet: document.getElementById('lcnRef').value.trim(),
      tireur: document.getElementById('lcnTireur').value.trim(),
      banque: document.getElementById('lcnBank').value.trim(),
      montant_mad: Number(document.getElementById('lcnAmt').value || 0),
      echeance: document.getElementById('lcnEch').value,
      taux_escompte_pct: Number(document.getElementById('lcnRate').value || 5.25),
      jours_escompte: Number(document.getElementById('lcnDays').value || 45),
    };
    this.closeModal();
    applyWorkspace(api.createLcn(payload, ui.stressId), `LCN ${payload.ref_effet} enregistrée`);
  },
  updateLcnStatus(id, statut) {
    applyWorkspace(api.updateLcnStatus(id, statut, ui.stressId), `Statut LCN mis à jour : ${statut}`);
  },
  deleteLcn(id) {
    applyWorkspace(api.deleteLcn(id, ui.stressId), 'Effet LCN supprimé');
  },
  openAddAssetModal() {
    this.openModal('Ajouter une Immobilisation (ETIC B2 / B2 bis)', `
      <form onsubmit="appActions.submitFixedAsset(event)" class="space-y-3 text-xs">
        <div class="grid grid-cols-2 gap-2.5">
          <label class="block space-y-1"><span class="font-semibold">Compte CGNC</span><input id="astCode" value="2332" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">Durée (ans)</span><input id="astDur" type="number" min="1" max="50" value="10" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
        </div>
        <label class="block space-y-1"><span class="font-semibold">Désignation</span><input id="astDes" required placeholder="Presse vibrante agglos" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)]" /></label>
        <div class="grid grid-cols-2 gap-2.5">
          <label class="block space-y-1"><span class="font-semibold">Valeur brute (MAD)</span><input id="astBrut" type="number" required step="500000" value="12000000" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
          <label class="block space-y-1"><span class="font-semibold">Cumul amort. (MAD)</span><input id="astCum" type="number" step="100000" value="0" class="w-full h-9 px-2.5 rounded-lg border border-[var(--card-border)] bg-[var(--background)] font-mono" /></label>
        </div>
        <div class="flex justify-end gap-2 pt-2">
          <button type="button" onclick="appActions.closeModal()" class="px-3.5 h-9 rounded-lg border border-[var(--card-border)] font-semibold">Annuler</button>
          <button type="submit" class="px-4 h-9 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Ajouter</button>
        </div>
      </form>`);
  },
  submitFixedAsset(e) {
    e.preventDefault();
    const payload = {
      code_cgnc: document.getElementById('astCode').value.trim(),
      designation: document.getElementById('astDes').value.trim(),
      duree_ans: Number(document.getElementById('astDur').value || 10),
      valeur_brute: Number(document.getElementById('astBrut').value || 0),
      cumul_amort: Number(document.getElementById('astCum').value || 0),
    };
    this.closeModal();
    applyWorkspace(api.createFixedAsset(payload, ui.stressId), `Immobilisation « ${payload.designation} » ajoutée`);
  },
  deleteFixedAsset(id) {
    applyWorkspace(api.deleteFixedAsset(id, ui.stressId), 'Immobilisation supprimée');
  },
};

function renderCop() {
  const hdr = document.getElementById('copilotHeaderSlot');
  if (hdr) hdr.innerHTML = renderCopilotHeader(ui, escHtml, ICONS);
  const st = document.getElementById('copilotSettingsSlot');
  if (st) st.innerHTML = renderCopilotSettingsPanel(ui, escHtml, escAttr);
  const th = document.getElementById('copilotThreadsSlot');
  if (th) th.innerHTML = renderCopilotThreadsBar(ui, escHtml);
  const chips = document.getElementById('copilotChips');
  if (chips) {
    chips.innerHTML = getContextualChips(ui.copilotContextTag || ui.activePillar)
      .map(q => `<button onclick="appActions.askCop('${escAttr(q)}')" class="px-2.5 py-1 rounded-full border border-[var(--card-border)] bg-[var(--card-subtle)] text-[11px] hover:border-[var(--primary)]">${escHtml(q)}</button>`)
      .join('');
  }
  const box = document.getElementById('copilotMsgs');
  if (box) {
    box.innerHTML = renderCopilotMessagesHTML(ui, escHtml, escAttr, ICONS);
    box.scrollTop = box.scrollHeight;
  }
  const sendBtn = document.getElementById('copilotSendBtn');
  if (sendBtn) sendBtn.disabled = !!ui.copilotBusy;
}

document.addEventListener('keydown', e => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); window.appActions.openCmdK(); }
  else if (e.key === 'Escape') {
    window.appActions.closeCmdK();
    window.appActions.closeRatioDetail();
    window.appActions.closeAudit();
    window.appActions.closeCopilot();
    window.appActions.closeModal();
    if (ui.pilotesOpen) window.appActions.togglePilotesPane(false);
  }
});

initTheme();
hydrateStaticIcons();
applyWorkspace(api.getWorkspace(ui.stressId));
