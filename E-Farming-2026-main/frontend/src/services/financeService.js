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

export async function uploadExpenseReceipt(expenseId, file) {
  const formData = new FormData();
  formData.append("file", file);
  const response = await apiClient.post(`/finance/expenses/${expenseId}/receipt`, formData, {
    timeout: 30000,
  });
  return response.data;
}

export async function fetchExpenseReceiptBlob(expenseId) {
  const response = await apiClient.get(`/finance/expenses/${expenseId}/receipt`, {
    responseType: "blob",
  });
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

export async function listLoans(params = {}) {
  const response = await apiClient.get("/finance/loans", { params });
  return response.data;
}

export async function createLoan(payload) {
  const response = await apiClient.post("/finance/loans", payload);
  return response.data;
}

export async function updateLoan(loanId, payload) {
  const response = await apiClient.put(`/finance/loans/${loanId}`, payload);
  return response.data;
}

export async function deleteLoan(loanId) {
  await apiClient.delete(`/finance/loans/${loanId}`);
}

export async function listLoanRepayments(loanId) {
  const response = await apiClient.get(`/finance/loans/${loanId}/repayments`);
  return response.data;
}

export async function recordLoanRepayment(loanId, payload) {
  const response = await apiClient.post(`/finance/loans/${loanId}/repayments`, payload);
  return response.data;
}
