/* Único módulo que habla HTTP con el backend. Los componentes no conocen URLs. */
(function () {
  async function request(path, options) {
    const res = await fetch(path, options);
    if (!res.ok) {
      let detail = res.statusText;
      try { detail = (await res.json()).detail || detail; } catch (_) { /* cuerpo no JSON */ }
      throw new Error(`${res.status} ${detail}`);
    }
    return res.json();
  }
  const get = (path) => request(path);
  const post = (path, body) =>
    request(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
  const q = (params) => new URLSearchParams(params).toString();

  window.api = {
    health: () => get('/api/health'),
    audit: () => get('/api/audit'),
    liveAssembly: (task, paths) => get('/api/assembly?' + q({ task, paths })),
    runs: () => get('/api/runs'),
    trace: (id) => get(`/api/runs/${encodeURIComponent(id)}/trace`),
    runAssembly: (id) => get(`/api/runs/${encodeURIComponent(id)}/assembly`),
    memory: () => get('/api/memory'),
    proposals: () => get('/api/memory/proposals'),
    proposal: (id) => get(`/api/memory/proposals/${encodeURIComponent(id)}`),
    approveProposal: (id) => post(`/api/dream/${encodeURIComponent(id)}/approve`),
    specs: () => get('/api/specs'),
    work: () => get('/api/work'),
    policy: () => get('/api/policy'),
    hitl: () => get('/api/hitl'),
    resolveHitl: (id, approved) => post(`/api/hitl/${encodeURIComponent(id)}`, { approved }),
    evals: () => get('/api/evals/latest'),
    search: (text) => get('/api/knowledge/search?' + q({ q: text })),
  };
})();
