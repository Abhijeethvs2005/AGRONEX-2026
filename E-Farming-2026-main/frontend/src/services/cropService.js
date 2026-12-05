import { apiClient } from "./apiClient";

export async function fetchCropCatalog(params = {}) {
  const response = await apiClient.get("/crops/catalog", { params });
  return response.data;
}

export async function listCrops(params = {}) {
  const response = await apiClient.get("/crops", { params });
  return response.data;
}

export async function getCropById(cropId) {
  const response = await apiClient.get(`/crops/${cropId}`);
  return response.data;
}

export async function createCrop(payload) {
  const response = await apiClient.post("/crops", payload);
  return response.data;
}

export async function updateCrop(cropId, payload) {
  const response = await apiClient.put(`/crops/${cropId}`, payload);
  return response.data;
}

export async function deleteCrop(cropId) {
  await apiClient.delete(`/crops/${cropId}`);
}

export async function listCropActivities(params = {}) {
  const response = await apiClient.get("/crops/activities", { params });
  return response.data;
}

export async function createCropActivity(payload) {
  const response = await apiClient.post("/crops/activities", payload);
  return response.data;
}

export async function updateCropActivity(activityId, payload) {
  const response = await apiClient.put(`/crops/activities/${activityId}`, payload);
  return response.data;
}

export async function deleteCropActivity(activityId) {
  await apiClient.delete(`/crops/activities/${activityId}`);
}
