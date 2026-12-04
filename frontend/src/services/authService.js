import { apiClient } from "./apiClient";

export async function registerAccount(payload) {
  const response = await apiClient.post("/auth/register", payload);
  return response.data;
}

export async function resendConfirmationEmail(payload) {
  const response = await apiClient.post("/auth/resend-confirmation", payload);
  return response.data;
}

export async function loginAccount(payload) {
  const response = await apiClient.post("/auth/login", payload);
  return response.data;
}

export async function logoutAccount() {
  const response = await apiClient.post("/auth/logout");
  return response.data;
}

export async function fetchCurrentIdentity() {
  const response = await apiClient.get("/auth/me");
  return response.data;
}
