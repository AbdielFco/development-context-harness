document.addEventListener('alpine:init', () => {
  Alpine.data('timeline', () => ({
    runs: [], runId: '', events: [], summary: null, fmt,

    async init() {
      try {
        this.runs = await api.runs();
        if (this.runs.length) { this.runId = this.runs[0]; await this.load(); }
      } catch (e) { Alpine.store('ui').fail(e); }
    },
    async load() {
      if (!this.runId) { this.events = []; this.summary = null; return; }
      try {
        const t = await api.trace(this.runId);
        this.events = t.events;
        this.summary = t.summary;
      } catch (e) { Alpine.store('ui').fail(e); }
    },
    describe(e) {
      switch (e.type) {
        case 'assembly': return `${e.segments.length} segmentos · ${fmt(e.total_tokens)} tokens`;
        case 'model_call': return `turno ${e.turn} · in ${fmt(e.tokens_in)} (caché ${fmt(e.tokens_cached)}) · out ${fmt(e.tokens_out)}`;
        case 'tool_call': return `${e.tool} · exit ${e.exit_code}${e.truncated ? ' · truncado' : ''}`;
        case 'gate': return `${e.tool} → ${e.decision}${e.rule ? ' (' + e.rule + ')' : ''}: ${e.subject}`;
        default: return JSON.stringify(e);
      }
    },
  }));
});
