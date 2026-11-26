document.addEventListener('alpine:init', () => {
  Alpine.data('knowledgeView', () => ({
    q: '', hits: [], searched: false,

    async search() {
      if (!this.q.trim()) return;
      try {
        this.hits = await api.search(this.q);
        this.searched = true;
      } catch (e) { Alpine.store('ui').fail(e); }
    },
  }));
});
