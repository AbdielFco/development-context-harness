document.addEventListener('alpine:init', () => {
  Alpine.data('specsView', () => ({
    work: null, specs: [],

    async init() {
      try {
        this.work = (await api.work()).progress;
        this.specs = await api.specs();
      } catch (e) { Alpine.store('ui').fail(e); }
    },
  }));
});
