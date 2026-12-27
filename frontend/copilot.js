/**
 * Module Frontend — Copilot IA DAF (Gemini 3.8 Flash / 3.5 Flash-Lite + Markdown XSS-safe + Cartes d'action + Réglages)
 * Menara Préfa Global — Réservé au profil DAF
 */

function fmtInline(escaped) {
  return escaped
    .replace(/`([^`]+)`/g, '<code class="px-1 py-0.5 rounded bg-[var(--background)] border border-[var(--card-border)] font-mono text-[11px]">$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong class="font-semibold" style="color:var(--foreground);">$1</strong>')
    .replace(/\*([^*\n]+)\*/g, '<em>$1</em>');
}

export function renderMarkdown(rawText, escHtml) {
  const safe = escHtml(rawText || '');
  const lines = safe.split('\n');
  const out = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];
    const trim = line.trim();

    if (!trim) {
      i += 1;
      continue;
    }

    // Code block ```
    if (trim.startsWith('```')) {
      const codeLines = [];
      i += 1;
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        codeLines.push(lines[i]);
        i += 1;
      }
      i += 1;
      out.push(`<pre class="p-2.5 rounded-lg bg-[var(--background)] border border-[var(--card-border)] overflow-x-auto font-mono text-[11px] leading-relaxed">${codeLines.join('\n')}</pre>`);
      continue;
    }

    // Blockquote
    if (trim.startsWith('&gt;')) {
      const qLines = [];
      while (i < lines.length && lines[i].trim().startsWith('&gt;')) {
        qLines.push(fmtInline(lines[i].trim().replace(/^&gt;\s?/, '')));
        i += 1;
      }
      out.push(`<div class="p-2.5 rounded-lg border tint-warning text-[11px] leading-relaxed">${qLines.join('<br/>')}</div>`);
      continue;
    }

    // Markdown table
    if (trim.startsWith('|') && i + 1 < lines.length && lines[i + 1].trim().match(/^\|?[\s:\-|]+\|?$/)) {
      const parseRow = r => r.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map(c => c.trim());
      const headers = parseRow(trim);
      i += 2; // skip header + separator
      const rows = [];
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        rows.push(parseRow(lines[i]));
        i += 1;
      }
      out.push(
        `<div class="overflow-x-auto rounded-lg border border-[var(--card-border)] my-1">` +
        `<table class="w-full text-[11px] border-collapse">` +
        `<thead><tr class="bg-[var(--background)] border-b border-[var(--card-border)]">${headers.map(h => `<th class="py-1.5 px-2 text-left font-semibold whitespace-nowrap">${fmtInline(h)}</th>`).join('')}</tr></thead>` +
        `<tbody>${rows.map(r => `<tr class="border-t border-[var(--card-border)]">${r.map(c => `<td class="py-1.5 px-2 font-mono tabular whitespace-nowrap">${fmtInline(c)}</td>`).join('')}</tr>`).join('')}</tbody>` +
        `</table></div>`
      );
      continue;
    }

    // Headings
    const hm = trim.match(/^(#{1,4})\s+(.+)$/);
    if (hm) {
      out.push(`<div class="font-bold text-[12px] pt-1.5 pb-0.5" style="color:var(--foreground);">${fmtInline(hm[2])}</div>`);
      i += 1;
      continue;
    }

    // Bullet list
    if (/^[-*]\s+/.test(trim)) {
      const items = [];
      while (i < lines.length && /^[-*]\s+/.test(lines[i].trim())) {
        items.push(`<li>${fmtInline(lines[i].trim().replace(/^[-*]\s+/, ''))}</li>`);
        i += 1;
      }
      out.push(`<ul class="list-disc pl-4 space-y-1 leading-relaxed">${items.join('')}</ul>`);
      continue;
    }

    // Ordered list
    if (/^\d+\.\s+/.test(trim)) {
      const items = [];
      while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
        items.push(`<li>${fmtInline(lines[i].trim().replace(/^\d+\.\s+/, ''))}</li>`);
        i += 1;
      }
      out.push(`<ol class="list-decimal pl-4 space-y-1 leading-relaxed">${items.join('')}</ol>`);
      continue;
    }

    // Regular paragraph
    const pLines = [];
    while (i < lines.length && lines[i].trim() && !lines[i].trim().startsWith('|') && !lines[i].trim().startsWith('#') && !/^[-*]\s+/.test(lines[i].trim()) && !/^\d+\.\s+/.test(lines[i].trim()) && !lines[i].trim().startsWith('&gt;') && !lines[i].trim().startsWith('```')) {
      pLines.push(fmtInline(lines[i].trim()));
      i += 1;
    }
    out.push(`<p class="leading-relaxed">${pLines.join('<br/>')}</p>`);
  }
  return out.join('');
}

function fmtDeltaBadge(label, valMad, suffix = 'MDH') {
  const n = Number(valMad || 0);
  if (suffix === 'j') {
    const cls = Math.abs(n) < 0.05 ? 'tint-neutral' : n < 0 ? 'tint-success' : 'tint-warning';
    return `<span class="px-2 py-0.5 rounded-full border font-mono text-[10px] font-semibold ${cls}">${label} ${n > 0 ? '+' : ''}${n.toFixed(1).replace('.', ',')} j</span>`;
  }
  const mdh = n / 1e6;
  const cls = Math.abs(mdh) < 0.05 ? 'tint-neutral' : mdh > 0 ? 'tint-success' : 'tint-error';
  return `<span class="px-2 py-0.5 rounded-full border font-mono text-[10px] font-semibold ${cls}">${label} ${mdh >= 0 ? '+' : '−'}${Math.abs(mdh).toFixed(1).replace('.', ',')} MDH</span>`;
}

function renderActionCard(act, msgIdx, actIdx, escHtml, escAttr, ICONS) {
  const status = act._status || 'pending'; // pending | applied | dismissed
  const typeLabels = {
    update_pilotes: 'Modifier Pilotes',
    clone_scenario: 'Créer Scénario',
    activate_scenario: 'Activer Scénario',
    add_task: 'Ajouter Tâche',
    add_schedule_flow: 'Ajouter Flux S1',
  };
  const imp = act.impact_preview || null;
  const impactHtml = imp ? `
    <div class="flex flex-wrap gap-1.5 pt-1">
      ${imp.delta_ebe_mad !== undefined ? fmtDeltaBadge('Δ EBE', imp.delta_ebe_mad) : ''}
      ${imp.delta_rn_mad !== undefined ? fmtDeltaBadge('Δ RN', imp.delta_rn_mad) : ''}
      ${imp.delta_cash_13s_mad !== undefined ? fmtDeltaBadge('Δ Cash 13S', imp.delta_cash_13s_mad) : ''}
      ${imp.delta_ccc_jours !== undefined ? fmtDeltaBadge('Δ CCC', imp.delta_ccc_jours, 'j') : ''}
    </div>` : '';

  let summary = '';
  const p = act.payload || {};
  if (act.action_type === 'update_pilotes' && p.pilotes) {
    summary = Object.entries(p.pilotes).map(([k, v]) => `${k} → ${v}`).join(' · ');
  } else if (act.action_type === 'clone_scenario') {
    summary = `Scénario : « ${p.name || ''} »`;
  } else if (act.action_type === 'activate_scenario') {
    summary = `Activer slug : ${p.slug || ''}`;
  } else if (act.action_type === 'add_task') {
    summary = `${p.cadence || ''} · ${p.echeance || ''} · ${p.tache || ''}`;
  } else if (act.action_type === 'add_schedule_flow') {
    summary = `${p.due_date || ''} · ${p.tiers || ''} · ${Number(p.montant || 0).toLocaleString('fr-FR')} MAD (${p.banque || 'AWB'})`;
  }

  return `
    <div class="mt-2 p-3 rounded-xl border border-[var(--border)] bg-[var(--card)] space-y-1.5 text-[11px]">
      <div class="flex items-start justify-between gap-2">
        <div class="font-bold text-xs leading-snug">${escHtml(act.title || 'Action proposée')}</div>
        <span class="px-1.5 py-0.5 rounded border tint-primary font-mono text-[10px] shrink-0">${escHtml(typeLabels[act.action_type] || act.action_type)}</span>
      </div>
      ${act.rationale ? `<div style="color:var(--muted-foreground);">${escHtml(act.rationale)}</div>` : ''}
      ${summary ? `<div class="font-mono text-[10px] px-2 py-1 rounded bg-[var(--card-subtle)] border border-[var(--card-border)]">${escHtml(summary)}</div>` : ''}
      ${impactHtml}
      <div class="flex items-center justify-end gap-2 pt-1.5">
        ${status === 'applied'
          ? `<span class="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border tint-success font-semibold">${ICONS.check} Appliquée</span>`
          : status === 'dismissed'
            ? `<span class="px-2.5 py-1 rounded-lg border tint-neutral font-medium">Annulée</span>`
            : `<button onclick="appActions.dismissCopilotAction(${msgIdx}, ${actIdx})" class="px-2.5 h-7 rounded-lg border border-[var(--card-border)] hover:border-[var(--border)] font-semibold">Annuler</button>
               <button onclick="appActions.applyCopilotAction(${msgIdx}, ${actIdx})" class="px-3 h-7 rounded-lg font-semibold hover:opacity-92" style="background:var(--primary);color:var(--primary-foreground);">Appliquer</button>`}
      </div>
    </div>`;
}

export function getContextualChips(activePillar) {
  const map = {
    jour: ['Brief matinal exécutif', 'Impact si on règle les factures Loi 69-21', 'Rédiger relance client type'],
    etats: ['Analyser mes marges 2026P', 'Impact ciment +2% sur EBE & IS', 'Rédiger note flash Menara Holding'],
    treso: ['Diagnostiquer mon point bas 13S', 'Simulation DSO −10 jours', 'Créer scénario plan de cash'],
    postes: ['Risque seuil IS 100 MDH', 'Synthèse fiscale TVA & CNSS', 'Ajouter tâche déclaration 69-21'],
    audit: ['Vérifier l\'état des contrôles CGNC', 'Synthèse piste d\'audit récente', 'Comment optimiser le BFR'],
  };
  return map[activePillar] || ['Impact ciment +2%', 'DSO +10 jours', 'Point bas stress combiné', 'Note flash Menara Holding'];
}

export function renderCopilotHeader(ui, escHtml, ICONS) {
  const s = ui.copilotSettings || ui.ws?.copilot_meta || {};
  const provider = s.provider === 'local' ? 'local' : 'gemini';
  const isLocal = provider === 'local';
  const isReady = isLocal ? !!s.has_local_config : !!s.has_api_key;
  const activeModelLbl = isLocal
    ? (s.local_model || 'non configuré')
    : (s.model || 'gemini-3.8-flash');
  const badge = isReady
    ? `<span class="px-2 py-0.5 rounded-full border tint-success font-mono text-[10px] font-semibold whitespace-nowrap">● ${isLocal ? '💻 ' : ''}${escHtml(activeModelLbl)}</span>`
    : `<span class="px-2 py-0.5 rounded-full border tint-warning font-mono text-[10px] font-semibold whitespace-nowrap">● Mode hors-ligne</span>`;
  const privacySubtitle = isLocal
    ? (s.local_private_context
      ? 'Exclusif DAF · Mode Privé Local (Tailscale — tiers & banques inclus)'
      : 'Exclusif DAF · Local Tailscale (anonymisé) · Outils Python CGNC')
    : 'Exclusif DAF · Agrégats anonymisés (zéro fuite) · Outils Python CGNC';
  const settingsBtnCls = (ui.copilotSettingsOpen || !isReady)
    ? 'tint-primary font-bold'
    : 'border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold';
  const missingBanner = (!isReady && !ui.copilotSettingsOpen)
    ? `<div class="px-3.5 sm:px-4 py-2 border-b border-[var(--card-border)] tint-warning flex items-center justify-between gap-2 text-[11px]">
         <span class="font-medium leading-snug">${isLocal ? 'Serveur local Mac non configuré (mode hors-ligne actif).' : 'Clé API Gemini non configurée (mode hors-ligne actif).'}</span>
         <button onclick="appActions.openCopilotSettingsTab('${provider}')" class="px-2.5 h-7 rounded-lg font-bold shrink-0 whitespace-nowrap" style="background:var(--primary);color:var(--primary-foreground);">Configurer →</button>
       </div>`
    : '';

  return `
    <div class="p-3.5 sm:p-4 border-b border-[var(--card-border)] space-y-2.5 bg-[var(--card-subtle)]">
      <div class="flex items-start justify-between gap-2">
        <div class="min-w-0">
          <div class="flex flex-wrap items-center gap-2">
            <span class="text-xs font-bold uppercase inline-flex items-center gap-1.5" style="color:var(--primary);">${ICONS.sparkle} Copilot IA DAF</span>
            ${badge}
          </div>
          <div class="text-[11px] mt-1 truncate" style="color:var(--muted-foreground);">${privacySubtitle}</div>
        </div>
        <button id="btnCloseCopilot" onclick="appActions.closeCopilot()" class="w-8 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] flex items-center justify-center shrink-0" aria-label="Fermer">${ICONS.close}</button>
      </div>
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div class="inline-flex rounded-lg border border-[var(--card-border)] bg-[var(--card)] p-0.5 text-[11px] font-semibold">
          <button onclick="appActions.switchCopilotProvider('gemini')" class="px-2.5 h-7 rounded-md whitespace-nowrap transition-colors ${!isLocal ? 'tint-primary font-bold' : ''}" style="${!isLocal ? '' : 'color:var(--muted-foreground);'}">☁ Gemini</button>
          <button onclick="appActions.switchCopilotProvider('local')" class="px-2.5 h-7 rounded-md whitespace-nowrap transition-colors ${isLocal ? 'tint-primary font-bold' : ''}" style="${isLocal ? '' : 'color:var(--muted-foreground);'}">💻 Local</button>
        </div>
        <div class="flex items-center gap-1.5">
          <button onclick="appActions.newCopilotThread()" title="Nouveau fil" class="px-2.5 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] text-[11px] font-semibold whitespace-nowrap">+ Fil</button>
          <button onclick="appActions.toggleCopilotSettings()" title="Réglages IA" class="px-2.5 h-8 rounded-lg border ${settingsBtnCls} text-[11px] whitespace-nowrap">⚙ Réglages</button>
        </div>
      </div>
    </div>${missingBanner}`;
}

export function renderCopilotSettingsPanel(ui, escHtml, escAttr) {
  if (!ui.copilotSettingsOpen) return '';
  const s = ui.copilotSettings || {};
  const tab = ui.copilotSettingsTab || (s.provider === 'local' ? 'local' : 'gemini');
  const usage = s.usage_today || { requests: 0, input_tokens: 0, output_tokens: 0 };
  const limitLbl = s.daily_limit > 0 ? `${usage.requests} / ${s.daily_limit} req` : `${usage.requests} req (illimité)`;
  const tokTotal = (usage.input_tokens || 0) + (usage.output_tokens || 0);
  const models = s.allowed_models || ['gemini-3.8-flash', 'gemini-3.5-flash-lite', 'gemini-3.6-flash'];
  const modelLabels = {
    'gemini-3.8-flash': 'gemini-3.8-flash — Recommandé (DAF & outils)',
    'gemini-3.5-flash-lite': 'gemini-3.5-flash-lite — Rapide & économique',
    'gemini-3.6-flash': 'gemini-3.6-flash — Équilibré',
  };
  const srcLbl = s.key_source === 'ui' ? 'clé chiffrée en SQLite' : s.key_source === 'env' ? 'variable GEMINI_API_KEY' : 'aucune clé';
  const detected = ui.copilotLocalModels || [];
  const savedLocalModel = s.local_model || '';
  const localOptionIds = new Set(detected.map(m => m.id));
  const localOptionsHtml = [
    ...detected.map(m => {
      const prefix = m.is_cloud ? '☁ ' : '💻 ';
      const extra = m.is_cloud
        ? ' (Ollama Cloud · abo)'
        : (m.size_gb ? ` (${m.size_gb} Go)` : (m.family ? ` (${m.family})` : ' (100% local)'));
      return `<option value="${escAttr(m.id)}" ${savedLocalModel === m.id ? 'selected' : ''}>${escHtml(prefix + m.id + extra)}</option>`;
    }),
    ...(savedLocalModel && !localOptionIds.has(savedLocalModel)
      ? [`<option value="${escAttr(savedLocalModel)}" selected>${escHtml(savedLocalModel)} (enregistré)</option>`]
      : []),
  ].join('');
  const pull = ui.copilotPullStatus;
  const pullRunning = pull && pull.status === 'running';
  const pullBarHtml = pull && pull.status && pull.status !== 'idle'
    ? `<div class="p-2 rounded-lg border text-[11px] space-y-1.5 break-words ${pull.status === 'error' ? 'tint-error' : pull.status === 'success' ? 'tint-success' : 'tint-primary'}">
         <div class="flex items-center justify-between gap-2 font-semibold">
           <span class="truncate">${escHtml(pull.model || '')} · ${escHtml(pull.detail || '')}</span>
           <span class="font-mono shrink-0">${Number(pull.percent || 0)}%</span>
         </div>
         ${pull.status === 'running' ? `<div class="w-full h-1.5 rounded-full overflow-hidden bg-[var(--card)]"><div class="h-full transition-all" style="width:${Number(pull.percent || 0)}%;background:var(--primary);"></div></div>` : ''}
         ${pull.total_gb > 0 ? `<div class="font-mono text-[10px]" style="color:var(--muted-foreground);">${pull.completed_gb} / ${pull.total_gb} Go</div>` : ''}
       </div>`
    : '';

  const tabBar = `
    <div class="flex flex-wrap items-center gap-1.5 border-b border-[var(--card-border)] pb-2">
      <button onclick="appActions.setCopilotSettingsTab('gemini')" class="px-2.5 h-7 rounded-md border text-[11px] font-semibold whitespace-nowrap ${tab === 'gemini' ? 'tint-primary' : 'border-[var(--card-border)] bg-[var(--card)]'}">☁ Cloud Gemini</button>
      <button onclick="appActions.setCopilotSettingsTab('local')" class="px-2.5 h-7 rounded-md border text-[11px] font-semibold whitespace-nowrap ${tab === 'local' ? 'tint-primary' : 'border-[var(--card-border)] bg-[var(--card)]'}">💻 Local (Mon Mac)</button>
      <span class="ml-auto font-mono text-[10px] px-2 py-0.5 rounded-full border border-[var(--card-border)] bg-[var(--card)] whitespace-nowrap">${tab === 'gemini' ? `${limitLbl} · ${tokTotal.toLocaleString('fr-FR')} tok` : 'Tailscale'}</span>
    </div>`;

  const bodyHtml = tab === 'gemini'
    ? `
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
        <label class="block space-y-1 min-w-0">
          <span class="text-[11px] font-semibold" style="color:var(--muted-foreground);">Modèle Gemini</span>
          <select id="cpModelSel" class="w-full h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] px-2 text-xs">
            ${models.map(m => `<option value="${escAttr(m)}" ${s.model === m ? 'selected' : ''}>${escHtml(modelLabels[m] || m)}</option>`).join('')}
          </select>
        </label>
        <label class="block space-y-1 min-w-0">
          <span class="text-[11px] font-semibold" style="color:var(--muted-foreground);">Plafond req/jour (0 = illimité)</span>
          <input id="cpLimitInp" type="number" min="0" max="5000" value="${Number(s.daily_limit ?? 50)}" class="w-full h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] px-2.5 font-mono text-xs" />
        </label>
      </div>
      <label class="block space-y-1">
        <span class="text-[11px] font-semibold" style="color:var(--muted-foreground);">Clé API Gemini ${s.has_api_key ? `(<strong style="color:var(--success);">${escHtml(s.key_masked)}</strong> · ${srcLbl})` : `(${srcLbl})`}</span>
        <input id="cpKeyInp" type="password" autocomplete="off" placeholder="${s.has_api_key ? 'Laisser vide pour conserver la clé actuelle' : 'AIza… (depuis aistudio.google.com/apikey)'}" class="w-full h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] px-2.5 font-mono text-xs" />
      </label>
      <div class="flex flex-wrap items-center justify-between gap-2 pt-0.5">
        <div class="flex items-center gap-1.5">
          <button onclick="appActions.testCopilotKey()" class="px-2.5 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">Tester</button>
          ${s.key_source === 'ui' ? `<button onclick="appActions.clearCopilotKey()" class="px-2.5 h-8 rounded-lg border tint-error font-semibold">Supprimer clé</button>` : ''}
        </div>
        <button onclick="appActions.saveCopilotSettings()" class="px-3.5 h-8 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Enregistrer</button>
      </div>
      ${ui.copilotTestResult ? `<div class="p-2 rounded-lg border text-[11px] break-words ${ui.copilotTestResult.ok ? 'tint-success' : 'tint-error'}">${escHtml(ui.copilotTestResult.message)}</div>` : ''}
      <div class="text-[10px] leading-snug" style="color:var(--subtle-foreground);">Zéro fuite : seuls les agrégats financiers et ratios sont envoyés à Gemini (aucun nom de tiers, ICE ou compte bancaire). Clé chiffrée localement en SQLite. Repli auto actif sur 503/429 (3.8 → 3.6 → 3.5-flash-lite).</div>`
    : `
      <div class="flex flex-wrap items-center gap-1.5 text-[11px]">
        <span style="color:var(--muted-foreground);">Presets :</span>
        <button onclick="appActions.applyLocalPreset('ollama')" class="px-2 h-7 rounded-md border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">Ollama (:11434)</button>
        <button onclick="appActions.applyLocalPreset('lmstudio')" class="px-2 h-7 rounded-md border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">LM Studio (:1234)</button>
      </div>
      <div class="space-y-1 min-w-0">
        <span class="text-[11px] font-semibold" style="color:var(--muted-foreground);">URL serveur local Tailscale / LAN</span>
        <div class="flex items-center gap-1.5 min-w-0">
          <input id="cpLocalUrlInp" type="url" value="${escAttr(s.local_base_url || '')}" placeholder="http://100.x.y.z:11434" class="flex-1 min-w-0 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] px-2.5 font-mono text-xs" />
          <button onclick="appActions.detectLocalModels()" ${ui.copilotLocalDetecting ? 'disabled' : ''} class="px-2.5 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold whitespace-nowrap shrink-0">${ui.copilotLocalDetecting ? '…' : '↻ Détecter'}</button>
        </div>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
        <label class="block space-y-1 min-w-0">
          <span class="text-[11px] font-semibold" style="color:var(--muted-foreground);">Modèle détecté (💻 local en tête)</span>
          <select id="cpLocalModelSel" onchange="const c=document.getElementById('cpLocalModelCustomInp'); if(c && this.value) c.value='';" class="w-full h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] px-2 text-xs font-mono">
            <option value="">${detected.length || savedLocalModel ? '— Choisir —' : 'Cliquez sur ↻ Détecter'}</option>
            ${localOptionsHtml}
          </select>
        </label>
        <label class="block space-y-1 min-w-0">
          <span class="text-[11px] font-semibold" style="color:var(--muted-foreground);">Ou saisie libre du modèle</span>
          <input id="cpLocalModelCustomInp" type="text" placeholder="ex. qwen3.5:9b" class="w-full h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] px-2.5 font-mono text-xs" />
        </label>
      </div>
      <div class="p-2.5 rounded-xl border border-[var(--card-border)] bg-[var(--card)] space-y-2">
        <div class="flex flex-wrap items-center justify-between gap-1">
          <span class="text-[11px] font-bold">Installer un modèle 100 % local (gratuit) sur votre Mac</span>
        </div>
        <div class="flex flex-wrap gap-1 text-[10px] font-mono">
          <button type="button" onclick="appActions.setLocalPullModel('qwen3.5:9b')" class="px-2 py-0.5 rounded border tint-primary font-semibold">qwen3.5:9b (~6,5 Go)</button>
          <button type="button" onclick="appActions.setLocalPullModel('ministral-3:14b')" class="px-2 py-0.5 rounded border border-[var(--card-border)] bg-[var(--card-subtle)]">ministral-3:14b</button>
          <button type="button" onclick="appActions.setLocalPullModel('gemma4:12b')" class="px-2 py-0.5 rounded border border-[var(--card-border)] bg-[var(--card-subtle)]">gemma4:12b</button>
          <button type="button" onclick="appActions.setLocalPullModel('qwen3.5:4b')" class="px-2 py-0.5 rounded border border-[var(--card-border)] bg-[var(--card-subtle)]">qwen3.5:4b</button>
        </div>
        <div class="flex items-center gap-1.5 min-w-0">
          <input id="cpLocalPullInp" type="text" value="${escAttr(ui.copilotPullModelDraft || 'qwen3.5:9b')}" placeholder="qwen3.5:9b" class="flex-1 min-w-0 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--background)] px-2.5 font-mono text-xs" />
          <button type="button" onclick="appActions.pullLocalModel()" ${pullRunning ? 'disabled' : ''} class="px-2.5 h-8 rounded-lg font-semibold whitespace-nowrap shrink-0" style="background:var(--primary);color:var(--primary-foreground);">${pullRunning ? 'En cours…' : '⬇ Installer'}</button>
        </div>
        ${pullBarHtml}
      </div>
      <label class="block space-y-1">
        <span class="text-[11px] font-semibold" style="color:var(--muted-foreground);">Jeton Bearer optionnel ${s.has_local_api_key ? `(<strong style="color:var(--success);">${escHtml(s.local_key_masked)}</strong> · chiffré)` : '(facultatif)'}</span>
        <input id="cpLocalKeyInp" type="password" autocomplete="off" placeholder="${s.has_local_api_key ? 'Laisser vide pour conserver le jeton actuel' : 'Optionnel (LM Studio / proxy protégé)'}" class="w-full h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] px-2.5 font-mono text-xs" />
      </label>
      <label class="flex items-start gap-2 p-2 rounded-lg border border-[var(--card-border)] bg-[var(--card)] cursor-pointer">
        <input id="cpLocalPrivChk" type="checkbox" ${s.local_private_context ? 'checked' : ''} class="mt-0.5 accent-[var(--primary)] shrink-0" />
        <span class="text-[11px] leading-snug"><strong>Mode Privé Local</strong> : inclure les noms de tiers (Loi 69-21 / S1) et soldes par banque (AWB/BCP). <em>À activer uniquement avec un modèle 💻 100 % local (pas « :cloud »).</em></span>
      </label>
      <div class="flex flex-wrap items-center justify-between gap-2 pt-0.5">
        <div class="flex items-center gap-1.5">
          <button onclick="appActions.testCopilotKey()" class="px-2.5 h-8 rounded-lg border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)] font-semibold">Tester</button>
          ${s.has_local_api_key ? `<button onclick="appActions.clearLocalApiKey()" class="px-2.5 h-8 rounded-lg border tint-error font-semibold">Supprimer jeton</button>` : ''}
        </div>
        <button onclick="appActions.saveCopilotSettings()" class="px-3.5 h-8 rounded-lg font-semibold" style="background:var(--primary);color:var(--primary-foreground);">Enregistrer &amp; Activer</button>
      </div>
      ${ui.copilotTestResult ? `<div class="p-2 rounded-lg border text-[11px] break-words ${ui.copilotTestResult.ok ? 'tint-success' : 'tint-error'}">${escHtml(ui.copilotTestResult.message)}</div>` : ''}
      <details class="rounded-lg border border-[var(--card-border)] bg-[var(--card)] p-2 text-[10px] leading-relaxed">
        <summary class="font-semibold cursor-pointer" style="color:var(--muted-foreground);">Aide-mémoire Mac 16 Go &amp; Tailscale (Ollama / LM Studio)</summary>
        <div class="mt-1.5 space-y-1 font-mono break-all" style="color:var(--subtle-foreground);">
          <div>1) tailscale ip -4</div>
          <div>2) ollama pull qwen3.5:9b (#1 16 Go)</div>
          <div>3) OLLAMA_HOST=0.0.0.0:11434 ollama serve</div>
          <div>LM Studio : Developer → Serve on Local Network (:1234)</div>
        </div>
      </details>
      <div class="text-[10px] leading-snug" style="color:var(--subtle-foreground);">Sécurité : IP/hôtes Tailscale et privés LAN uniquement (anti-SSRF). Si le Mac est éteint, bascule hors-ligne locale uniquement.</div>`;

  return `
    <div class="px-3 sm:px-4 py-3 border-b border-[var(--card-border)] bg-[var(--background)] space-y-2.5 text-xs min-w-0">
      ${tabBar}
      ${bodyHtml}
    </div>`;
}

export function renderCopilotThreadsBar(ui, escHtml) {
  const threads = ui.copilotThreads || [];
  if (!threads.length) return '';
  return `
    <div class="px-3 py-2 border-b border-[var(--card-border)] flex items-center gap-1.5 overflow-x-auto no-scrollbar bg-[var(--card)]">
      ${threads.map(t => {
        const active = Number(t.id) === Number(ui.copilotThreadId);
        return `<div class="inline-flex items-center rounded-full border shrink-0 text-[11px] ${active ? 'tint-primary font-semibold' : 'border-[var(--card-border)] bg-[var(--card-subtle)]'}">
          <button onclick="appActions.selectCopilotThread(${t.id})" class="pl-2.5 pr-1.5 py-1 max-w-[140px] truncate" title="${escHtml(t.title)}">${escHtml(t.title)}</button>
          <button onclick="appActions.deleteCopilotThread(${t.id}, event)" class="pr-2 pl-0.5 py-1 opacity-60 hover:opacity-100" title="Supprimer ce fil" aria-label="Supprimer">×</button>
        </div>`;
      }).join('')}
    </div>`;
}

export function renderCopilotMessagesHTML(ui, escHtml, escAttr, ICONS) {
  const msgs = ui.copilotMsgs || [];
  const items = msgs.map((m, idx) => {
    const isUser = m.role === 'user';
    if (isUser) {
      return `<div class="flex justify-end"><div class="max-w-[88%] rounded-2xl rounded-tr-sm px-3.5 py-2 text-xs leading-relaxed" style="background:var(--primary);color:var(--primary-foreground);">${escHtml(m.content ?? m.txt ?? '')}</div></div>`;
    }
    const text = m.content ?? m.txt ?? '';
    const actions = m.meta?.proposed_actions || m.proposed_actions || [];
    const failoverNote = (m.meta?.mode === 'gemini' && m.meta?.failover_used)
      ? `<span class="font-mono text-[10px]" style="color:var(--warning);"> (repli auto · ${escHtml(m.meta.requested_model || '')} saturé)</span>`
      : '';
    const localBadges = m.meta?.mode === 'local'
      ? `${m.meta.privacy_mode === 'private_local' ? `<span class="font-mono text-[10px]" style="color:var(--primary);">· privé local</span>` : ''}${m.meta.tools_unsupported ? `<span class="font-mono text-[10px]" style="color:var(--warning);">· sans outils</span>` : ''}`
      : '';
    const modeTag = m.meta?.mode === 'gemini'
      ? `<span class="font-mono text-[10px]" style="color:var(--success);">${escHtml(m.meta.model || 'gemini')}</span>${failoverNote}`
      : m.meta?.mode === 'local'
        ? `<span class="font-mono text-[10px]" style="color:var(--success);">💻 ${escHtml(m.meta.model || 'local')}</span>`
        : m.meta?.mode === 'offline'
          ? `<span class="font-mono text-[10px]" style="color:var(--warning);">hors-ligne</span>`
          : '';
    const toolsUsed = (m.meta?.tools_used || []).length
      ? `<span class="font-mono text-[10px]" style="color:var(--subtle-foreground);">· outils : ${escHtml(m.meta.tools_used.join(', '))}</span>`
      : '';

    return `
      <div class="flex justify-start">
        <div class="max-w-[96%] w-full rounded-2xl rounded-tl-sm px-3.5 py-2.5 border border-[var(--card-border)] bg-[var(--card-subtle)] space-y-2 text-xs">
          <div class="space-y-1.5">${renderMarkdown(text, escHtml)}</div>
          ${actions.map((act, ai) => renderActionCard(act, idx, ai, escHtml, escAttr, ICONS)).join('')}
          <div class="flex flex-wrap items-center justify-between gap-2 pt-1.5 border-t border-[var(--card-border)]">
            <div class="flex flex-wrap items-center gap-1.5">${modeTag}${localBadges}${toolsUsed}</div>
            <div class="flex items-center gap-1.5 text-[10px] font-semibold">
              <button onclick="appActions.copyCopilotMsg(${idx})" class="px-2 py-0.5 rounded border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)]">Copier</button>
              <button onclick="appActions.exportCopilotMsg(${idx})" class="px-2 py-0.5 rounded border border-[var(--card-border)] bg-[var(--card)] hover:border-[var(--primary)]">Export .md</button>
            </div>
          </div>
        </div>
      </div>`;
  });

  if (ui.copilotBusy) {
    items.push(
      `<div class="flex justify-start"><div class="rounded-2xl px-3.5 py-2.5 border border-[var(--card-border)] bg-[var(--card-subtle)] text-xs inline-flex items-center gap-2" style="color:var(--muted-foreground);">` +
      `<span class="w-2 h-2 rounded-full animate-pulse" style="background:var(--primary);"></span><span>Calcul moteur CGNC &amp; analyse IA…</span></div></div>`
    );
  }
  return items.join('');
}
