import { apiClient } from "./apiClient";

export async function sendAssistantMessage(payload) {
  const response = await apiClient.post("/assistant/chat", payload, {
    timeout: 60000,
  });
  return response.data;
}

export async function listConversations(params = {}) {
  const response = await apiClient.get("/assistant/conversations", { params });
  return response.data;
}

export async function getConversationDetail(conversationId) {
  const response = await apiClient.get(`/assistant/conversations/${conversationId}`);
  return response.data;
}

export async function deleteConversation(conversationId) {
  await apiClient.delete(`/assistant/conversations/${conversationId}`);
}
