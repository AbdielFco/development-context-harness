document.addEventListener('alpine:init', () => {
  Alpine.data('policyView', () => ({
    policy: null, queue: [],

    async init() {
      try {
        this.policy = await api.policy();
        this.queue = await api.hitl();
      } catch (e) { Alpine.store('ui').fail(e); }
    },
    async resolve(id, approved) {
      try {
        await api.resolveHitl(id, approved);
        this.queue = await api.hitl();
        Alpine.store('ui').refreshPending();
      } catch (e) { Alpine.store('ui').fail(e); }
    },
  }));
});
