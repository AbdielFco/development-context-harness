document.addEventListener('alpine:init', () => {
  Alpine.data('evalsView', () => ({
    latest: null, baseline: null,

    async init() {
      try {
        const r = await api.evals();
        this.latest = r.latest || r.baseline;
        this.baseline = r.baseline;
      } catch (e) { Alpine.store('ui').fail(e); }
    },
    failing() { return (this.latest?.cases || []).filter((c) => !c.passed); },
    delta(key) {
      if (!this.baseline || !this.latest) return '';
      const d = +(this.latest[key] - this.baseline[key]).toFixed(6);
      return d === 0 ? 'igual al baseline' : `${d > 0 ? '+' : ''}${d} vs baseline`;
    },
    changed(c) {
      const prev = (this.baseline?.cases || []).find((b) => b.id === c.id);
      return !!prev && prev.passed !== c.passed;
    },
  }));
});
