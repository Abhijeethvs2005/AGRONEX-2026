import { apiClient } from "./apiClient";

export async function fetchMyProfile() {
  const response = await apiClient.get("/profile");
  return response.data;
}

export async function updateMyProfile(payload) {
  const response = await apiClient.put("/profile", payload);
  return response.data;
}

export async function submitOnboarding(payload) {
  const response = await apiClient.post("/profile/onboarding", payload);
  return response.data;
}

export async function fetchMyFarms() {
  const response = await apiClient.get("/farms");
  return response.data;
}

export async function createFarm(payload) {
  const response = await apiClient.post("/farms", payload);
  return response.data;
}
