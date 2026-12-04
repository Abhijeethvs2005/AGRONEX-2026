import { apiClient } from "./apiClient";

export async function fetchCropDoctorModelInfo() {
  const response = await apiClient.get("/crop-doctor/model-info");
  return response.data;
}

export async function analyzeCropImage(formData) {
  const response = await apiClient.post("/crop-doctor/analyze", formData);
  return response.data;
}

export async function listCropDoctorRecords(params = {}) {
  const response = await apiClient.get("/crop-doctor/records", { params });
  return response.data;
}

export async function deleteCropDoctorRecord(recordId) {
  await apiClient.delete(`/crop-doctor/records/${recordId}`);
}
