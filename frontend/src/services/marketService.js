import { apiClient } from "./apiClient";

export async function fetchMarketPrices(params = {}) {
  const response = await apiClient.get("/market/prices", { params });
  return response.data;
}

export async function fetchMarketHistory(params = {}) {
  const response = await apiClient.get("/market/history", { params });
  return response.data;
}

export async function compareMarkets(payload) {
  const response = await apiClient.post("/market/compare", payload);
  return response.data;
}
