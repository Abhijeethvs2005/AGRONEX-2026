import { apiClient } from "./apiClient";

export async function browseExperts(params = {}) {
  const response = await apiClient.get("/experts", { params });
  return response.data;
}

export async function fetchExpertIdentity() {
  const response = await apiClient.get("/experts/me");
  return response.data;
}

export async function applyAsExpert(payload) {
  const response = await apiClient.post("/experts/apply", payload);
  return response.data;
}

export async function updateMyAvailability(payload) {
  const response = await apiClient.patch("/experts/me/availability", payload);
  return response.data;
}

export async function listMyConsultations() {
  const response = await apiClient.get("/experts/consultations");
  return response.data;
}

export async function submitConsultation(formData) {
  const response = await apiClient.post("/experts/consultations", formData, {
    timeout: 30000,
  });
  return response.data;
}

export async function listAssignedConsultations() {
  const response = await apiClient.get("/experts/assigned");
  return response.data;
}

export async function fetchConsultationAttachmentBlob(requestId) {
  const response = await apiClient.get(`/experts/consultations/${requestId}/attachment`, {
    responseType: "blob",
  });
  return response.data;
}

export async function replyToConsultation(requestId, payload) {
  const response = await apiClient.post(`/experts/consultations/${requestId}/respond`, payload);
  return response.data;
}

export async function updateConsultationStatus(requestId, statusVal) {
  const response = await apiClient.patch(`/experts/consultations/${requestId}/status`, {
    status: statusVal,
  });
  return response.data;
}

export async function fetchAdminExpertsOverview() {
  const response = await apiClient.get("/experts/admin/overview");
  return response.data;
}

export async function adminRegisterExpert(payload) {
  const response = await apiClient.post("/experts/admin/register", payload);
  return response.data;
}

export async function adminUpdateExpertApproval(expertId, payload) {
  const response = await apiClient.patch(`/experts/admin/${expertId}/approval`, payload);
  return response.data;
}

export async function adminAssignConsultation(requestId, expertId) {
  const response = await apiClient.patch(`/experts/admin/consultations/${requestId}/assign`, {
    expert_id: expertId,
  });
  return response.data;
}
