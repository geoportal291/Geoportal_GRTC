export function createProgresivasPageLoader(fetchPage, capacity = 12, ttl = 60000) {
  const cache = new Map();
  let controller;
  let sequence = 0;
  const cancel = () => { sequence += 1; controller?.abort(); };
  return {
    cancel,
    invalidate() { cancel(); cache.clear(); },
    async load(key, params) {
      cancel();
      const request = sequence;
      if (cache.has(key) && Date.now() - cache.get(key).savedAt < ttl) {
        const entry = cache.get(key);
        cache.delete(key);
        cache.set(key, entry);
        return { data: entry.data, cached: true };
      }
      cache.delete(key);
      controller = new AbortController();
      const signal = controller.signal;
      try {
        const data = await fetchPage(params, signal);
        if (signal.aborted || request !== sequence) return { cancelled: true };
        cache.set(key, { data, savedAt: Date.now() });
        if (cache.size > capacity) cache.delete(cache.keys().next().value);
        return { data, cached: false };
      } catch (error) {
        if (signal.aborted || request !== sequence) return { cancelled: true };
        throw error;
      }
    }
  };
}
