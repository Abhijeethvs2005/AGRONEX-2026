import { apiClient } from "./apiClient";

/**
 * Real backend API call against GET /api/v1/health.
 */
export async function fetchHealthStatus(signal) {
  const response = await apiClient.get("/health", {
    signal,
    timeout: 45000,
  });
  return response.data;
}
