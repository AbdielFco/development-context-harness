/* Estado compartido mínimo: vista activa, errores, tema y cola HITL pendiente. */
document.addEventListener('alpine:init', () => {
  Alpine.store('ui', {
    views: [
      { id: 'inspector', label: 'Context Inspector' },
      { id: 'memory', label: 'Memoria' },
      { id: 'timeline', label: 'Run Timeline' },
      { id: 'specs', label: 'Specs & Work' },
      { id: 'policy', label: 'Gates & Policy' },
      { id: 'evals', label: 'Evals' },
      { id: 'knowledge', label: 'Knowledge' },
    ],
    view: 'inspector',
    error: '',
    pending: 0,
    rootName: '',

    async init() {
      try { this.theme(localStorage.getItem('theme')); } catch (_) { /* sin storage */ }
      const hash = location.hash.replace('#', '');
      if (this.views.some((v) => v.id === hash)) this.view = hash;
      try { this.rootName = (await api.health()).root; } catch (e) { this.fail(e); }
      this.refreshPending();
    },
    go(id) { this.view = id; this.error = ''; location.hash = id; },
    fail(e) { this.error = e.message || String(e); },
    async refreshPending() {
      try { this.pending = (await api.hitl()).filter((r) => r.status === 'pending').length; } catch (_) { /* opcional */ }
    },
    theme(value) {
      if (value === 'light' || value === 'dark') document.documentElement.dataset.theme = value;
    },
    toggleTheme() {
      const dark = getComputedStyle(document.documentElement).getPropertyValue('--bg').trim() === '#151514';
      const next = dark ? 'light' : 'dark';
      this.theme(next);
      try { localStorage.setItem('theme', next); } catch (_) { /* sin storage */ }
    },
  });
});

window.fmt = (n) => (n === undefined || n === null ? '—' : Number(n).toLocaleString('es'));
