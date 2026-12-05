import { apiClient } from "./apiClient";

export async function listFarms(params = {}) {
  const response = await apiClient.get("/farms", { params });
  return response.data;
}

export async function getFarmById(farmId) {
  const response = await apiClient.get(`/farms/${farmId}`);
  return response.data;
}

export async function createFarm(payload) {
  const response = await apiClient.post("/farms", payload);
  return response.data;
}

export async function updateFarm(farmId, payload) {
  const response = await apiClient.put(`/farms/${farmId}`, payload);
  return response.data;
}

export async function deleteFarm(farmId) {
  await apiClient.delete(`/farms/${farmId}`);
}
