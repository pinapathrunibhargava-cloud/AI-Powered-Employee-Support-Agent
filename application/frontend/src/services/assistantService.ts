import { apiClient } from './apiClient';
import type {
  AgentToolExecution,
  AssistantResponseType,
  ChatMessage,
  ConfirmationDraft,
  Conversation,
  ConversationDeleteResult,
  RetrievalStatus,
  SourceCitation,
} from '@/types';

interface BackendChatResponse {
  id: string;
  conversationId?: string | null;
  role: 'assistant';
  answer?: string;
  content?: string;
  timestamp: string;
  responseType?: AssistantResponseType;
  citations?: SourceCitation[];
  usedKnowledgeBase?: boolean;
  retrievalStatus?: RetrievalStatus;
  isFallbackNotice?: boolean;
  toolExecution?: AgentToolExecution | null;
  confirmationDraft?: ConfirmationDraft | null;
  pendingActionId?: string | null;
  actionType?: 'leave_request' | 'hr_ticket' | null;
  expiresAt?: string | null;
  structuredResult?: Record<string, unknown> | Array<Record<string, unknown>> | null;
}

interface BackendConfirmResponse {
  id: string;
  role: 'assistant';
  answer?: string;
  content?: string;
  timestamp: string;
  responseType?: AssistantResponseType;
  draftId: string;
  actionId: string;
  actionStatus: 'Executed' | 'Cancelled';
  draftStatus: 'confirmed' | 'cancelled';
  actionType: 'leave_request' | 'hr_ticket';
  createdRecordId?: string | null;
  toolExecution?: AgentToolExecution;
  structuredResult?: Record<string, unknown> | null;
}

interface BackendConversationSummary {
  id: string;
  title: string;
  createdAt: string;
  updatedAt: string;
  messageCount: number;
}

interface BackendConversationMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  responseType?: AssistantResponseType | null;
  citations?: SourceCitation[];
  usedKnowledgeBase?: boolean;
  retrievalStatus?: RetrievalStatus | null;
  isFallbackNotice?: boolean;
  toolExecution?: AgentToolExecution | null;
  confirmationDraft?: ConfirmationDraft | null;
  pendingActionId?: string | null;
  actionType?: 'leave_request' | 'hr_ticket' | null;
  expiresAt?: string | null;
  structuredResult?: Record<string, unknown> | Array<Record<string, unknown>> | null;
  createdRecordId?: string | null;
}

interface BackendConversationDetail {
  id: string;
  title: string;
  createdAt: string;
  updatedAt: string;
  messages: BackendConversationMessage[];
}

export interface AssistantHistoryItem {
  role: 'user' | 'assistant';
  content: string;
}

function mapBackendMessage(msg: BackendConversationMessage): ChatMessage {
  return {
    id: msg.id,
    role: msg.role,
    content: msg.content,
    timestamp: msg.timestamp,
    responseType: msg.responseType ?? undefined,
    citations: msg.citations ?? [],
    usedKnowledgeBase: msg.usedKnowledgeBase,
    retrievalStatus: msg.retrievalStatus ?? undefined,
    isFallbackNotice: msg.isFallbackNotice,
    toolExecution: msg.toolExecution ?? undefined,
    confirmationDraft: msg.confirmationDraft ?? undefined,
    pendingActionId: msg.pendingActionId ?? undefined,
    actionType: msg.actionType ?? undefined,
    expiresAt: msg.expiresAt ?? undefined,
    structuredResult: msg.structuredResult ?? undefined,
    createdRecordId: msg.createdRecordId ?? undefined,
  };
}

/**
 * AI Assistant Service (Phase 5B + Persistent Conversations API Contract)
 */
export const assistantService = {
  async getConversations(): Promise<Conversation[]> {
    const response = await apiClient.get<BackendConversationSummary[]>(
      '/assistant/conversations'
    );
    return response.data.map((summary) => ({
      id: summary.id,
      title: summary.title,
      createdAt: summary.createdAt,
      updatedAt: summary.updatedAt,
      messageCount: summary.messageCount,
      messagesLoaded: false,
      messages: [],
    }));
  },

  async createConversation(title?: string): Promise<Conversation> {
    const response = await apiClient.post<BackendConversationDetail>(
      '/assistant/conversations',
      title ? { title } : {}
    );
    const data = response.data;
    return {
      id: data.id,
      title: data.title,
      createdAt: data.createdAt,
      updatedAt: data.updatedAt,
      messageCount: data.messages.length,
      messagesLoaded: true,
      messages: data.messages.map(mapBackendMessage),
    };
  },

  async getConversation(conversationId: string): Promise<Conversation> {
    const response = await apiClient.get<BackendConversationDetail>(
      `/assistant/conversations/${encodeURIComponent(conversationId)}`
    );
    const data = response.data;
    return {
      id: data.id,
      title: data.title,
      createdAt: data.createdAt,
      updatedAt: data.updatedAt,
      messageCount: data.messages.length,
      messagesLoaded: true,
      messages: data.messages.map(mapBackendMessage),
    };
  },

  async deleteConversation(
    conversationId: string
  ): Promise<ConversationDeleteResult> {
    const response = await apiClient.delete<ConversationDeleteResult>(
      `/assistant/conversations/${encodeURIComponent(conversationId)}`
    );
    return response.data;
  },

  async sendMessage(
    conversationId: string,
    content: string,
    history: AssistantHistoryItem[] = []
  ): Promise<ChatMessage & { conversationId?: string }> {
    const response = await apiClient.post<BackendChatResponse>('/assistant/chat', {
      conversationId,
      message: content,
      history: history.slice(-8),
    });

    const data = response.data;
    const text = data.answer || data.content || '';
    return {
      id: data.id,
      conversationId: data.conversationId ?? undefined,
      role: 'assistant',
      content: text,
      timestamp: data.timestamp,
      responseType: data.responseType,
      citations: data.citations ?? [],
      usedKnowledgeBase: data.usedKnowledgeBase,
      retrievalStatus: data.retrievalStatus,
      isFallbackNotice: data.isFallbackNotice,
      toolExecution: data.toolExecution ?? undefined,
      confirmationDraft: data.confirmationDraft ?? undefined,
      pendingActionId: data.pendingActionId ?? undefined,
      actionType: data.actionType ?? undefined,
      expiresAt: data.expiresAt ?? undefined,
      structuredResult: data.structuredResult ?? undefined,
    };
  },

  async confirmAction(
    conversationId: string,
    draftId: string,
    confirmed: boolean
  ): Promise<ChatMessage> {
    const response = confirmed
      ? await apiClient.post<BackendConfirmResponse>('/assistant/confirm', {
          conversationId,
          draftId,
          confirmed: true,
        })
      : await apiClient.post<BackendConfirmResponse>(
          `/assistant/actions/${encodeURIComponent(draftId)}/cancel`
        );

    const data = response.data;
    const text = data.answer || data.content || '';
    return {
      id: data.id,
      role: 'assistant',
      content: text,
      timestamp: data.timestamp,
      responseType:
        data.responseType ?? (confirmed ? 'completed_action' : 'cancelled_action'),
      toolExecution: data.toolExecution,
      actionType: data.actionType,
      createdRecordId: data.createdRecordId ?? undefined,
      structuredResult: data.structuredResult ?? undefined,
    };
  },
};
