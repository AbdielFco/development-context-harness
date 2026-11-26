document.addEventListener('alpine:init', () => {
  Alpine.data('inspector', () => ({
    task: 'inspección', paths: '', runId: '', runs: [], data: null, audit: null, fmt,

    async init() {
      try {
        this.runs = await api.runs();
        this.audit = await api.audit();
        await this.load();
      } catch (e) { Alpine.store('ui').fail(e); }
    },
    async load() {
      try {
        this.data = this.runId ? await api.runAssembly(this.runId) : await api.liveAssembly(this.task, this.paths);
      } catch (e) { Alpine.store('ui').fail(e); }
    },
    loadRun() { return this.load(); },
    pct() {
      return this.data && this.data.budget_tokens ? Math.round((this.data.total_tokens / this.data.budget_tokens) * 100) : 0;
    },
    barWidth(s) {
      const max = Math.max(...(this.data?.segments || []).map((x) => x.tokens), 1);
      return Math.round((s.tokens / max) * 100);
    },
  }));
});
