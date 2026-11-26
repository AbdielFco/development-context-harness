document.addEventListener('alpine:init', () => {
  Alpine.data('memoryView', () => ({
    mem: null, proposals: [],

    async init() {
      try {
        this.mem = await api.memory();
        const ids = await api.proposals();
        this.proposals = await Promise.all(ids.map((id) => api.proposal(id)));
      } catch (e) { Alpine.store('ui').fail(e); }
    },
    async approve(id) {
      try { await api.approveProposal(id); await this.init(); } catch (e) { Alpine.store('ui').fail(e); }
    },
  }));
});
