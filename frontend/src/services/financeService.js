import { apiClient } from "./apiClient";

export async function listExpenses(params = {}) {
  const response = await apiClient.get("/finance/expenses", { params });
  return response.data;
}

export async function createExpense(payload) {
  const response = await apiClient.post("/finance/expenses", payload);
  return response.data;
}

export async function updateExpense(expenseId, payload) {
  const response = await apiClient.put(`/finance/expenses/${expenseId}`, payload);
  return response.data;
}

export async function deleteExpense(expenseId) {
  await apiClient.delete(`/finance/expenses/${expenseId}`);
}

export async function listIncome(params = {}) {
  const response = await apiClient.get("/finance/income", { params });
  return response.data;
}

export async function createIncome(payload) {
  const response = await apiClient.post("/finance/income", payload);
  return response.data;
}

export async function updateIncome(incomeId, payload) {
  const response = await apiClient.put(`/finance/income/${incomeId}`, payload);
  return response.data;
}

export async function deleteIncome(incomeId) {
  await apiClient.delete(`/finance/income/${incomeId}`);
}

export async function fetchFinanceAnalytics(params = {}) {
  const response = await apiClient.get("/finance/analytics", { params });
  return response.data;
}
