export type KnowledgeDomain =
  | 'HR Policies'
  | 'Leave & Attendance'
  | 'Technical Support'
  | 'Employee Onboarding'
  | 'Internal Workflows'
  | 'Company Policies'
  | 'Company Procedures'
  | 'Tools & Applications'
  | 'General Information'
  | 'General Organization'
  | 'Other';

export interface SourceCitation {
  id: string;
  documentId?: string;
  documentTitle: string;
  sourceFilename?: string;
  filename: string;
  category?: string;
  domain: KnowledgeDomain | string;
  pageStart?: number | null;
  pageEnd?: number | null;
  chunkIndex?: number | null;
  section?: string;
  excerpt: string;
  relevanceScore?: number;
}

export type RetrievalStatus =
  | 'success'
  | 'no_relevant_information'
  | 'empty_knowledge_base';

export type AuthorizedToolName =
  | 'check_leave_balance'
  | 'submit_leave_request'
  | 'create_hr_support_ticket'
  | 'get_leave_request_status'
  | 'get_hr_ticket_status';

export type AssistantResponseType =
  | 'rag_answer'
  | 'read_only_tool'
  | 'clarification'
  | 'pending_confirmation'
  | 'completed_action'
  | 'cancelled_action'
  | 'tool_error';

export interface AgentToolExecution {
  toolName: AuthorizedToolName;
  status: 'completed' | 'awaiting_confirmation' | 'failed';
  summary: string;
}

export interface ConfirmationDraft {
  id: string;
  actionType: 'leave_request' | 'hr_ticket';
  status: 'pending' | 'confirmed' | 'cancelled' | 'expired' | 'failed';
  title: string;
  fields: Array<{ label: string; value: string }>;
  expiresAt?: string | null;
  createdRecordId?: string | null;
}

export type MessageRole = 'user' | 'assistant';

export interface ChatMessage {
  id: string;
  role: MessageRole;
  content: string;
  timestamp: string;
  citations?: SourceCitation[];
  toolExecution?: AgentToolExecution;
  confirmationDraft?: ConfirmationDraft;
  isFallbackNotice?: boolean;
  usedKnowledgeBase?: boolean;
  retrievalStatus?: RetrievalStatus;
  responseType?: AssistantResponseType;
  pendingActionId?: string | null;
  actionType?: 'leave_request' | 'hr_ticket' | null;
  expiresAt?: string | null;
  structuredResult?: Record<string, unknown> | Array<Record<string, unknown>> | null;
  createdRecordId?: string | null;
}

export interface Conversation {
  id: string;
  title: string;
  createdAt?: string;
  updatedAt: string;
  messageCount?: number;
  messagesLoaded?: boolean;
  domainHint?: KnowledgeDomain;
  messages: ChatMessage[];
}

export interface ConversationDeleteResult {
  deletedId: string;
  cancelledPendingActions: number;
  message: string;
}

export interface SuggestedQuestion {
  id: string;
  domain: KnowledgeDomain | 'Self-Service';
  prompt: string;
  description: string;
}
