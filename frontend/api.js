// Client REST API — authentification par cookie HttpOnly (aucun token stocké dans localStorage)
export const api = {
  getToken() {
    try { localStorage.removeItem('menara_auth_token'); } catch (_) {}
    return '';
  },
  setToken() {
    try { localStorage.removeItem('menara_auth_token'); } catch (_) {}
  },
  async request(path, opts = {}) {
    const headers = { ...(opts.headers || {}) };
    if (opts.body && !(opts.body instanceof FormData) && !headers['Content-Type']) {
      headers['Content-Type'] = 'application/json';
    }
    const res = await fetch(path, {
      ...opts,
      credentials: 'same-origin',
      headers,
      body: opts.body && !(opts.body instanceof FormData) && typeof opts.body !== 'string'
        ? JSON.stringify(opts.body)
        : opts.body,
    });
    if (!res.ok) {
      let detail = `Erreur HTTP ${res.status}`;
      try {
        const j = await res.json();
        if (j.detail) detail = j.detail;
      } catch (_) {}
      const err = new Error(detail);
      err.status = res.status;
      throw err;
    }
    return res.json();
  },
  getWorkspace(stressId = 'ref') {
    return this.request(`/api/workspace?stress_id=${encodeURIComponent(stressId)}`);
  },
  login(email, password) {
    return this.request('/api/auth/login', { method: 'POST', body: { email, password } });
  },
  logout() {
    return this.request('/api/auth/logout', { method: 'POST' });
  },
  changePassword(currentPassword, newPassword) {
    return this.request('/api/auth/change-password', {
      method: 'POST',
      body: { current_password: currentPassword, new_password: newPassword },
    });
  },
  createUser(payload) {
    return this.request('/api/auth/users', { method: 'POST', body: payload });
  },
  switchRole(email) {
    return this.request('/api/auth/switch-role', { method: 'POST', body: { email } });
  },
  activateScenario(slug, stressId = 'ref') {
    return this.request(`/api/scenarios/${encodeURIComponent(slug)}/activate?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST' });
  },
  patchScenario(payload, stressId = 'ref') {
    return this.request(`/api/scenarios/active?stress_id=${encodeURIComponent(stressId)}`, { method: 'PATCH', body: payload });
  },
  resetScenario(stressId = 'ref') {
    return this.request(`/api/scenarios/reset?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST' });
  },
  cloneScenario(name, stressId = 'ref') {
    return this.request(`/api/scenarios/clone?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: { name } });
  },
  compareScenarios(slugs = []) {
    const q = slugs.length ? `?slugs=${encodeURIComponent(slugs.join(','))}` : '';
    return this.request(`/api/scenarios/compare${q}`);
  },
  createStressPreset(presetId, stressId = 'ref') {
    return this.request(`/api/scenarios/preset?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: { preset_id: presetId } });
  },
  saveSimulationScenario(payload, stressId = 'ref') {
    return this.request(`/api/scenarios/save-simulation?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: payload });
  },
  quickInitOnboarding(payload, stressId = 'ref') {
    return this.request(`/api/onboarding/quick-init?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: payload });
  },
  patchDaily(payload) {
    return this.request('/api/daily', { method: 'PATCH', body: payload });
  },
  addSchedule(payload) {
    return this.request('/api/schedule', { method: 'POST', body: payload });
  },
  toggleSchedule(id) {
    return this.request(`/api/schedule/${id}/toggle`, { method: 'POST' });
  },
  addTask(payload) {
    return this.request('/api/tasks', { method: 'POST', body: payload });
  },
  cycleTask(id) {
    return this.request(`/api/tasks/${id}/cycle`, { method: 'POST' });
  },
  upsertRecu(module, periodIndex, amountMad) {
    return this.request('/api/recu', {
      method: 'POST',
      body: { module, year: 2026, period_index: periodIndex, amount_mad: amountMad },
    });
  },
  lockMonth(year, monthIndex, comment) {
    return this.request(`/api/closes/${year}/${monthIndex}/lock`, {
      method: 'POST',
      body: { comment },
    });
  },
  unlockMonth(year, monthIndex) {
    return this.request(`/api/closes/${year}/${monthIndex}/unlock`, {
      method: 'POST',
    });
  },
  addMapping(payload) {
    return this.request('/api/mappings', { method: 'POST', body: payload });
  },
  uploadFile(file, fiscalYear = '2026', applyPilotes = true) {
    const fd = new FormData();
    fd.append('file', file);
    fd.append('fiscal_year', fiscalYear);
    fd.append('apply_pilotes', String(applyPilotes));
    return this.request('/api/import/upload', { method: 'POST', body: fd });
  },
  previewImport({ file = null, testKitId = null, fiscalYear = '2026' } = {}) {
    const fd = new FormData();
    if (file) fd.append('file', file);
    if (testKitId) fd.append('test_kit_id', testKitId);
    fd.append('fiscal_year', fiscalYear);
    return this.request('/api/import/preview', { method: 'POST', body: fd });
  },
  commitImport(payload) {
    return this.request('/api/import/commit', { method: 'POST', body: payload });
  },
  syncBundledExcel() {
    return this.request('/api/import/sync-excel-model', { method: 'POST' });
  },
  createSnapshot(name, reason = 'Manuel') {
    return this.request('/api/backups/snapshot', { method: 'POST', body: { name, reason } });
  },
  restoreSnapshot(snapshotId) {
    return this.request(`/api/backups/${snapshotId}/restore`, { method: 'POST' });
  },
  resetDemo() {
    return this.request('/api/backups/reset-demo', { method: 'POST' });
  },
  getCopilotSettings() {
    return this.request('/api/copilot/settings');
  },
  saveCopilotSettings(payload) {
    return this.request('/api/copilot/settings', { method: 'PUT', body: payload });
  },
  testCopilotConnection(payload = {}) {
    return this.request('/api/copilot/settings/test', { method: 'POST', body: payload });
  },
  detectLocalModels(payload = {}) {
    return this.request('/api/copilot/local/models', { method: 'POST', body: payload });
  },
  pullLocalModel(payload = {}) {
    return this.request('/api/copilot/local/pull', { method: 'POST', body: payload });
  },
  getLocalPullStatus() {
    return this.request('/api/copilot/local/pull/status');
  },
  getCopilotThreads() {
    return this.request('/api/copilot/threads');
  },
  createCopilotThread(title, contextTag = 'general') {
    return this.request('/api/copilot/threads', { method: 'POST', body: { title, context_tag: contextTag } });
  },
  getCopilotMessages(threadId) {
    return this.request(`/api/copilot/threads/${threadId}/messages`);
  },
  deleteCopilotThread(threadId) {
    return this.request(`/api/copilot/threads/${threadId}`, { method: 'DELETE' });
  },
  askCopilot(question, opts = {}) {
    return this.request('/api/copilot', {
      method: 'POST',
      body: {
        question,
        thread_id: opts.threadId ?? null,
        context_tag: opts.contextTag || 'general',
        context_note: opts.contextNote || '',
      },
    });
  },
  applyCopilotAction(action, stressId = 'ref') {
    return this.request(`/api/copilot/actions/apply?stress_id=${encodeURIComponent(stressId)}`, {
      method: 'POST',
      body: {
        action_type: action.action_type,
        title: action.title || '',
        payload: action.payload || {},
      },
    });
  },
  importBankStatement({ file = null, testKitId = null, bank = 'AUTO', stressId = 'ref' } = {}) {
    const fd = new FormData();
    if (file) fd.append('file', file);
    if (testKitId) fd.append('test_kit_id', testKitId);
    fd.append('bank', bank || 'AUTO');
    return this.request(`/api/banks/import?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: fd });
  },
  reconcileBankTx(payload, stressId = 'ref') {
    return this.request(`/api/banks/reconcile?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: payload });
  },
  reconcileBankBulk(minScore = 90, stressId = 'ref') {
    return this.request(`/api/banks/reconcile/bulk?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: { min_score: minScore } });
  },
  applyBankMorningPosition(stressId = 'ref') {
    return this.request(`/api/banks/apply-morning-position?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST' });
  },
  deleteBankStatement(statementId, stressId = 'ref') {
    return this.request(`/api/banks/statements/${statementId}?stress_id=${encodeURIComponent(stressId)}`, { method: 'DELETE' });
  },
  draftConseilSummary(stressId = 'ref') {
    return this.request(`/api/export/conseil/draft-summary?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST' });
  },
  async downloadBlob(path, filename, { method = 'GET', body = null } = {}) {
    const headers = {};
    const token = this.getToken();
    if (token) headers['X-Auth-Token'] = token;
    if (body) headers['Content-Type'] = 'application/json';
    const res = await fetch(path, {
      method,
      credentials: 'same-origin',
      headers,
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!res.ok) {
      let detail = `Erreur HTTP ${res.status}`;
      try { const j = await res.json(); if (j.detail) detail = j.detail; } catch (_) {}
      throw new Error(detail);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  },
  uploadVaultDoc({ file = null, testKitId = null, pole = 'AUTO', useAi = false, stressId = 'ref' } = {}) {
    const fd = new FormData();
    if (file) fd.append('file', file);
    if (testKitId) fd.append('test_kit_id', testKitId);
    fd.append('pole', pole || 'AUTO');
    fd.append('use_ai', String(Boolean(useAi)));
    return this.request(`/api/vault/upload?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: fd });
  },
  applyVaultToRecu(docId, stressId = 'ref') {
    return this.request(`/api/vault/${docId}/apply-recu?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST' });
  },
  deleteVaultDoc(docId, stressId = 'ref') {
    return this.request(`/api/vault/${docId}?stress_id=${encodeURIComponent(stressId)}`, { method: 'DELETE' });
  },
  createErpKey(label, stressId = 'ref') {
    return this.request(`/api/erp/keys?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: { label } });
  },
  revokeErpKey(keyId, stressId = 'ref') {
    return this.request(`/api/erp/keys/${keyId}?stress_id=${encodeURIComponent(stressId)}`, { method: 'DELETE' });
  },
  importErpFile({ file = null, testKitId = null, dataset = 'aged_balances', stressId = 'ref' } = {}) {
    const fd = new FormData();
    if (file) fd.append('file', file);
    if (testKitId) fd.append('test_kit_id', testKitId);
    fd.append('dataset', dataset || 'aged_balances');
    return this.request(`/api/erp/import-file?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: fd });
  },
  createBankFacility(payload, stressId = 'ref') {
    return this.request(`/api/banks/facilities?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: payload });
  },
  updateBankFacility(id, payload, stressId = 'ref') {
    return this.request(`/api/banks/facilities/${id}?stress_id=${encodeURIComponent(stressId)}`, { method: 'PATCH', body: payload });
  },
  deleteBankFacility(id, stressId = 'ref') {
    return this.request(`/api/banks/facilities/${id}?stress_id=${encodeURIComponent(stressId)}`, { method: 'DELETE' });
  },
  createRasVendor(payload, stressId = 'ref') {
    return this.request(`/api/ras-vendors?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: payload });
  },
  deleteRasVendor(id, stressId = 'ref') {
    return this.request(`/api/ras-vendors/${id}?stress_id=${encodeURIComponent(stressId)}`, { method: 'DELETE' });
  },
  createBtpContract(payload, stressId = 'ref') {
    return this.request(`/api/btp/contracts?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: payload });
  },
  releaseBtpRetention(id, stressId = 'ref') {
    return this.request(`/api/btp/contracts/${id}/release-retention?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST' });
  },
  deleteBtpContract(id, stressId = 'ref') {
    return this.request(`/api/btp/contracts/${id}?stress_id=${encodeURIComponent(stressId)}`, { method: 'DELETE' });
  },
  createLcn(payload, stressId = 'ref') {
    return this.request(`/api/lcn?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: payload });
  },
  updateLcnStatus(id, statut, stressId = 'ref') {
    return this.request(`/api/lcn/${id}/status?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: { statut } });
  },
  deleteLcn(id, stressId = 'ref') {
    return this.request(`/api/lcn/${id}?stress_id=${encodeURIComponent(stressId)}`, { method: 'DELETE' });
  },
  createFixedAsset(payload, stressId = 'ref') {
    return this.request(`/api/assets?stress_id=${encodeURIComponent(stressId)}`, { method: 'POST', body: payload });
  },
  deleteFixedAsset(id, stressId = 'ref') {
    return this.request(`/api/assets/${id}?stress_id=${encodeURIComponent(stressId)}`, { method: 'DELETE' });
  },
};
