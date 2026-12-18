import { useCallback, useEffect, useRef, useState } from "react";

import { get, messageOf, type Query } from "./api";

/** GET request: data, loading, error aur reload. Purana data reload ke dauraan dikhta rehta hai. */
export function useFetch<T>(path: string | null, query?: Query) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(Boolean(path));
  const key = path ? `${path}?${JSON.stringify(query ?? {})}` : null;
  const latest = useRef(0);

  const load = useCallback(async () => {
    if (!path) return;
    const ticket = ++latest.current;
    setLoading(true);
    try {
      const result = await get<T>(path, query);
      if (ticket === latest.current) {
        setData(result);
        setError(null);
      }
    } catch (err) {
      if (ticket === latest.current) setError(messageOf(err));
    } finally {
      if (ticket === latest.current) setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  useEffect(() => {
    void load();
  }, [load]);

  return { data, setData, error, loading, reload: load };
}

const COUNTS_EVENT = "roleup:counts";

/** Sidebar ki ginti (moderation, programs) turant taaza karo, jaise report par action ke baad. */
export function refreshCounts(): void {
  window.dispatchEvent(new Event(COUNTS_EVENT));
}

export function useCountsRefresh(callback: () => void): void {
  useEffect(() => {
    window.addEventListener(COUNTS_EVENT, callback);
    return () => window.removeEventListener(COUNTS_EVENT, callback);
  }, [callback]);
}
