import { apiClient } from "./apiClient";

const AUTH_TIMEOUT_MS = 45000;

export async function registerAccount(payload) {
  const response = await apiClient.post("/auth/register", payload, {
    timeout: AUTH_TIMEOUT_MS,
  });
  return response.data;
}

export async function resendConfirmationEmail(payload) {
  const response = await apiClient.post("/auth/resend-confirmation", payload, {
    timeout: AUTH_TIMEOUT_MS,
  });
  return response.data;
}

export async function loginAccount(payload) {
  const response = await apiClient.post("/auth/login", payload, {
    timeout: AUTH_TIMEOUT_MS,
  });
  return response.data;
}

export async function logoutAccount() {
  const response = await apiClient.post("/auth/logout");
  return response.data;
}

export async function fetchCurrentIdentity() {
  const response = await apiClient.get("/auth/me", {
    timeout: AUTH_TIMEOUT_MS,
  });
  return response.data;
}
