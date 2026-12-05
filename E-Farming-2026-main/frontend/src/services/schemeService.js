import { apiClient } from "./apiClient";

export async function listSchemes(params = {}) {
  const response = await apiClient.get("/schemes", { params });
  return response.data;
}

export async function getSchemeCategories() {
  const response = await apiClient.get("/schemes/categories");
  return response.data;
}

export async function getSchemeDetail(schemeId) {
  const response = await apiClient.get(`/schemes/${schemeId}`);
  return response.data;
}

export async function checkSchemeEligibility(payload) {
  const response = await apiClient.post("/schemes/check-eligibility", payload, {
    timeout: 45000,
  });
  return response.data;
}

export async function getMyEligibility(params = {}) {
  const response = await apiClient.get("/schemes/my-eligibility", { params });
  return response.data;
}

export async function getRskGuidance(params = {}) {
  const response = await apiClient.get("/schemes/rsk", { params });
  return response.data;
}
