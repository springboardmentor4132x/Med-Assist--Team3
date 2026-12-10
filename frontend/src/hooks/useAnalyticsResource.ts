import { useEffect, useState } from "react";
import type { AnalyticsFilters } from "../types/analytics";

export function useAnalyticsResource<T, Input = AnalyticsFilters>(
  filters: Input,
  revision: number,
  loader: (filters: Input) => Promise<T>,
) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    setData(null);
    setError("");
    setLoading(true);
    void loader(filters)
      .then(
        (value) => {
          if (active) setData(value);
        },
        (reason) => {
          if (active)
            setError(
              reason instanceof Error
                ? reason.message
                : "Unable to load analytics. Please retry.",
            );
        },
      )
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [filters, revision, loader, retry]);
  return { data, error, loading, retry: () => setRetry((old) => old + 1) };
}
