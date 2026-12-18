import { apiClient } from './apiClient';
import type {
  DocumentChunkPreview,
  DocumentStatus,
  EmployeeRecord,
  HRTicket,
  IndexingStatus,
  KnowledgeDocument,
  KnowledgeDocumentListResponse,
  LeaveBalance,
  LeaveRequest,
  LeaveStatus,
  RebuildIndexResponse,
  TicketComment,
  TicketStatus,
  UploadKnowledgeDocumentPayload,
} from '@/types';

interface BackendKnowledgeDocument {
  id: string;
  title: string;
  originalFilename: string;
  category: string;
  description?: string | null;
  fileExtension: string;
  fileFormat: string;
  fileSizeBytes: number;
  status: DocumentStatus;
  pageCount?: number | null;
  chunkCount: number;
  extractedTextLength: number;
  hasExtractedText: boolean;
  processingError?: string | null;
  indexingStatus?: IndexingStatus;
  indexedChunkCount?: number;
  lastIndexedAt?: string | null;
  indexingError?: string | null;
  uploadedById: string;
  uploadedByName: string;
  uploadedAt: string;
  updatedAt: string;
  chunksPreview?: DocumentChunkPreview[];
}

interface BackendKnowledgeDocumentListResponse {
  items: BackendKnowledgeDocument[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

export function formatFileSizeLabel(bytes: number): string {
  if (bytes >= 1024 * 1024) {
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }
  if (bytes >= 1024) {
    return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  }
  return `${Math.max(0, bytes)} B`;
}

function toFrontendDocument(raw: BackendKnowledgeDocument): KnowledgeDocument {
  return {
    id: raw.id,
    title: raw.title,
    filename: raw.originalFilename,
    originalFilename: raw.originalFilename,
    category: raw.category,
    description: raw.description,
    fileExtension: raw.fileExtension,
    fileFormat: raw.fileFormat,
    fileSizeBytes: raw.fileSizeBytes,
    fileSizeLabel: formatFileSizeLabel(raw.fileSizeBytes),
    uploadedAt: raw.uploadedAt,
    updatedAt: raw.updatedAt,
    uploadedBy: raw.uploadedByName,
    status: raw.status,
    pageCount: raw.pageCount,
    chunkCount: raw.chunkCount,
    extractedTextLength: raw.extractedTextLength,
    hasExtractedText: raw.hasExtractedText,
    processingError: raw.processingError,
    indexingStatus: raw.indexingStatus,
    indexedChunkCount: raw.indexedChunkCount,
    lastIndexedAt: raw.lastIndexedAt,
    indexingError: raw.indexingError,
    summary: raw.description ?? undefined,
    chunksPreview: raw.chunksPreview,
  };
}

/**
 * HR & Self-Service API Service (Backend REST Contract)
 */
export const hrService = {
  // Employee Self-Service Endpoints
  async getMyLeaveBalance(): Promise<LeaveBalance> {
    const response = await apiClient.get<LeaveBalance>('/employee/leave-balance');
    return response.data;
  },

  async getMyLeaveRequests(): Promise<LeaveRequest[]> {
    const response = await apiClient.get<LeaveRequest[]>('/employee/leave-requests');
    return response.data;
  },

  async getMyTickets(): Promise<HRTicket[]> {
    const response = await apiClient.get<HRTicket[]>('/employee/tickets');
    return response.data;
  },

  // HR Personnel Endpoints
  async getAllLeaveRequests(status?: LeaveStatus): Promise<LeaveRequest[]> {
    const response = await apiClient.get<LeaveRequest[]>('/hr/leave-requests', {
      params: status ? { status } : undefined,
    });
    return response.data;
  },

  async decideLeaveRequest(
    requestId: string,
    decision: 'Approved' | 'Rejected',
    decisionNote?: string
  ): Promise<LeaveRequest> {
    const trimmedNote = decisionNote?.trim();
    const response = await apiClient.patch<LeaveRequest>(
      `/hr/leave-requests/${requestId}`,
      {
        status: decision,
        decisionNote: trimmedNote ? trimmedNote : undefined,
      }
    );
    return response.data;
  },

  async getAllTickets(status?: TicketStatus): Promise<HRTicket[]> {
    const response = await apiClient.get<HRTicket[]>('/hr/tickets', {
      params: status ? { status } : undefined,
    });
    return response.data;
  },

  async updateTicket(
    ticketId: string,
    status: TicketStatus,
    resolutionComment?: string
  ): Promise<HRTicket> {
    const trimmed = resolutionComment?.trim();
    const response = await apiClient.patch<HRTicket>(`/hr/tickets/${ticketId}`, {
      status,
      resolutionComment: trimmed ? trimmed : undefined,
    });
    return response.data;
  },

  async getTicketComments(ticketId: string): Promise<TicketComment[]> {
    const response = await apiClient.get<TicketComment[]>(
      `/hr/tickets/${ticketId}/comments`
    );
    return response.data;
  },

  async addTicketComment(
    ticketId: string,
    comment: string,
    isResolution = false
  ): Promise<TicketComment> {
    const response = await apiClient.post<TicketComment>(
      `/hr/tickets/${ticketId}/comments`,
      {
        comment: comment.trim(),
        isResolution,
      }
    );
    return response.data;
  },

  async getEmployees(): Promise<EmployeeRecord[]> {
    const response = await apiClient.get<EmployeeRecord[]>('/hr/employees');
    return response.data;
  },

  async getDocuments(params?: {
    page?: number;
    pageSize?: number;
    category?: string;
    status?: string;
    search?: string;
  }): Promise<KnowledgeDocumentListResponse> {
    const response = await apiClient.get<BackendKnowledgeDocumentListResponse>(
      '/hr/knowledge-base/documents',
      { params }
    );
    return {
      ...response.data,
      items: response.data.items.map(toFrontendDocument),
    };
  },

  async getDocumentDetails(documentId: string): Promise<KnowledgeDocument> {
    const response = await apiClient.get<BackendKnowledgeDocument>(
      `/hr/knowledge-base/documents/${documentId}`
    );
    return toFrontendDocument(response.data);
  },

  async uploadDocument(
    payload: UploadKnowledgeDocumentPayload
  ): Promise<KnowledgeDocument> {
    const formData = new FormData();
    formData.append('file', payload.file);
    formData.append('category', payload.category);
    if (payload.title?.trim()) {
      formData.append('title', payload.title.trim());
    }
    if (payload.description?.trim()) {
      formData.append('description', payload.description.trim());
    }

    const response = await apiClient.post<BackendKnowledgeDocument>(
      '/hr/knowledge-base/documents',
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        onUploadProgress: (progressEvent) => {
          if (payload.onUploadProgress && progressEvent.total) {
            const pct = Math.min(
              100,
              Math.round((progressEvent.loaded * 100) / progressEvent.total)
            );
            payload.onUploadProgress(pct);
          }
        },
      }
    );
    return toFrontendDocument(response.data);
  },

  async deleteDocument(documentId: string): Promise<{ message: string }> {
    const response = await apiClient.delete<{ message: string }>(
      `/hr/knowledge-base/documents/${documentId}`
    );
    return response.data;
  },

  async retryDocumentProcessing(documentId: string): Promise<KnowledgeDocument> {
    const response = await apiClient.post<BackendKnowledgeDocument>(
      `/hr/knowledge-base/documents/${documentId}/retry`
    );
    return toFrontendDocument(response.data);
  },

  async indexDocument(documentId: string): Promise<KnowledgeDocument> {
    const response = await apiClient.post<BackendKnowledgeDocument>(
      `/hr/knowledge-base/documents/${documentId}/index`
    );
    return toFrontendDocument(response.data);
  },

  async rebuildVectorIndex(): Promise<RebuildIndexResponse> {
    const response = await apiClient.post<RebuildIndexResponse>(
      '/hr/knowledge-base/documents/rebuild-index'
    );
    return response.data;
  },
};
