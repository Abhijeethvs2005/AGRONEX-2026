import { apiClient } from "./apiClient";

export async function fetchSoilReference() {
  const response = await apiClient.get("/soil/reference");
  return response.data;
}

export async function listSoilRecords(params = {}) {
  const response = await apiClient.get("/soil", { params });
  return response.data;
}

export async function createSoilRecord(payload) {
  const response = await apiClient.post("/soil", payload);
  return response.data;
}

export async function deleteSoilRecord(recordId) {
  await apiClient.delete(`/soil/${recordId}`);
}
