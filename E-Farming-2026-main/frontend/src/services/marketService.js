import { apiClient } from "./apiClient";

export async function fetchMarketPrices(params = {}) {
  const response = await apiClient.get("/market/prices", {
    params,
    timeout: 30000,
  });
  return response.data;
}

export async function fetchMarketHistory(params = {}) {
  const response = await apiClient.get("/market/history", {
    params,
    timeout: 30000,
  });
  return response.data;
}

export async function compareMarkets(payload, params = {}) {
  const response = await apiClient.post("/market/compare", payload, {
    params,
    timeout: 30000,
  });
  return response.data;
}
