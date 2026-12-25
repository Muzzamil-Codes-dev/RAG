import { useEffect, useState } from "react";

interface Request<T> {
  /** The last reply. Kept while the next one loads, so the page does not jump. */
  data: T | null;
  error: string;
  loading: boolean;
  retry: () => void;
}

/** Load something, and load it again when `url` changes. A late reply to an old one is ignored. */
export function useRequest<T>(url: string, load: (url: string) => Promise<T>): Request<T> {
  const [state, setState] = useState({ data: null as T | null, error: "", loading: true });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let stale = false;
    setState((s) => ({ ...s, loading: true }));
    load(url).then(
      (data) => !stale && setState({ data, error: "", loading: false }),
      (e: Error) => !stale && setState({ data: null, error: e.message, loading: false }),
    );
    return () => {
      stale = true;
    };
  }, [url, load, attempt]);
  return { ...state, retry: () => setAttempt((n) => n + 1) };
}
