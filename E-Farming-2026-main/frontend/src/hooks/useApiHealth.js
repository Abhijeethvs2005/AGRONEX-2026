import { useCallback, useEffect, useState } from "react";
import { fetchHealthStatus } from "../services/healthService";

export function useApiHealth() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const checkHealth = useCallback((signal) => {
    setLoading(true);
    setError(null);

    return fetchHealthStatus(signal)
      .then((result) => {
        setData(result);
        setError(null);
      })
      .catch((err) => {
        if (err?.code === "ERR_CANCELED" || err?.name === "CanceledError") {
          return;
        }
        setData(null);
        setError(err?.message || "Backend unavailable");
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    checkHealth(controller.signal);
    return () => controller.abort();
  }, [checkHealth]);

  return { data, loading, error, refetch: () => checkHealth() };
}
