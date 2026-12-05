import { apiClient } from "./apiClient";

export async function generateFarmReport(params = {}) {
  const response = await apiClient.get("/reports/generate", {
    params,
    timeout: 30000,
  });
  return response.data;
}

export async function downloadFarmReportCsv(params = {}) {
  const response = await apiClient.get("/reports/export/csv", {
    params,
    responseType: "blob",
    timeout: 30000,
  });
  return response.data;
}

export async function downloadFarmReportPdf(params = {}) {
  const response = await apiClient.get("/reports/export/pdf", {
    params,
    responseType: "blob",
    timeout: 30000,
  });
  return response.data;
}
