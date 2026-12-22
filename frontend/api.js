// Client REST API avec jeton d'authentification RBAC
export const api = {
  getToken() {
    return localStorage.getItem('menara_auth_token') || '';
  },
  setToken(t) {
    if (t) localStorage.setItem('menara_auth_token', t);
    else localStorage.removeItem('menara_auth_token');
  },
  async request(path, opts = {}) {
    const headers = { ...(opts.headers || {}) };
    const token = this.getToken();
    if (token) headers['X-Auth-Token'] = token;
    if (opts.body && !(opts.body instanceof FormData) && !headers['Content-Type']) {
      headers['Content-Type'] = 'application/json';
    }
    const res = await fetch(path, {
      ...opts,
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
  syncBundledExcel() {
    return this.request('/api/import/sync-excel-model', { method: 'POST' });
  },
  askCopilot(question) {
    return this.request('/api/copilot', { method: 'POST', body: { question } });
  },
};
