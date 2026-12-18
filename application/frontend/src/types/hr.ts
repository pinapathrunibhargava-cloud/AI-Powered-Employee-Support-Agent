import type { KnowledgeDomain } from './assistant';

export type LeaveType = 'Annual Leave' | 'Sick Leave' | 'Casual Leave';

export type LeaveStatus = 'Pending' | 'Approved' | 'Rejected';

export interface LeaveBalance {
  annualTotal: number;
  annualUsed: number;
  annualRemaining: number;
  sickTotal: number;
  sickUsed: number;
  sickRemaining: number;
  casualTotal: number;
  casualUsed: number;
  casualRemaining: number;
  totalEntitlement?: number;
}

export interface LeaveRequestCreatePayload {
  leaveType: LeaveType;
  startDate: string;
  endDate: string;
  reason: string;
}

export interface LeaveRequest {
  id: string;
  employeeId: string;
  employeeCode?: string;
  employeeName: string;
  department: string;
  leaveType: LeaveType;
  startDate: string;
  endDate: string;
  days: number;
  reason: string;
  status: LeaveStatus;
  submittedAt: string;
  reviewedBy?: string;
  decisionNote?: string;
  reviewedAt?: string;
}

export type TicketStatus = 'Open' | 'In Progress' | 'Resolved' | 'Closed';

export type TicketCategory =
  | 'Payroll & Benefits'
  | 'Leave & Attendance'
  | 'Policy Clarification'
  | 'Onboarding & Access'
  | 'Workplace & HR Operations';

export type TicketPriority = 'Low' | 'Medium' | 'High';

export interface HRTicket {
  id: string;
  employeeId: string;
  employeeName: string;
  department: string;
  category: TicketCategory;
  subject: string;
  description: string;
  priority: TicketPriority;
  status: TicketStatus;
  createdAt: string;
  updatedAt: string;
  assignedTo?: string;
  resolutionComment?: string;
}

export interface TicketCreatePayload {
  category: TicketCategory;
  subject: string;
  description: string;
  priority: TicketPriority;
}

export interface TicketComment {
  id: string;
  ticketId: string;
  authorId: string;
  authorName: string;
  authorRole: string;
  comment: string;
  isResolution: boolean;
  createdAt: string;
}

export interface EmployeeRecord {
  id: string;
  employeeCode: string;
  name: string;
  email: string;
  department: string;
  title: string;
  location: string;
  joinedDate: string;
  leaveBalance: LeaveBalance;
  activeRequestsCount: number;
}

export type DocumentStatus =
  | 'Uploaded'
  | 'Processing'
  | 'Processed'
  | 'Failed'
  | 'Indexed';

export type IndexingStatus =
  | 'Not Indexed'
  | 'Indexing'
  | 'Indexed'
  | 'Indexing Failed';

export interface DocumentChunkPreview {
  id: string;
  chunkIndex: number;
  charCount: number;
  pageStart?: number | null;
  pageEnd?: number | null;
  contentPreview: string;
}

export interface KnowledgeDocument {
  id: string;
  title?: string;
  filename: string;
  originalFilename?: string;
  category: KnowledgeDomain | string;
  description?: string | null;
  fileExtension?: string;
  fileFormat?: string;
  fileSizeBytes?: number;
  fileSizeLabel: string;
  uploadedAt: string;
  updatedAt?: string;
  uploadedBy: string;
  status: DocumentStatus;
  pageCount?: number | null;
  chunkCount: number;
  extractedTextLength?: number;
  hasExtractedText?: boolean;
  processingError?: string | null;
  indexingStatus?: IndexingStatus;
  indexedChunkCount?: number;
  lastIndexedAt?: string | null;
  indexingError?: string | null;
  summary?: string;
  chunksPreview?: DocumentChunkPreview[];
}

export interface RebuildIndexResponse {
  totalProcessedDocuments: number;
  indexedDocuments: number;
  failedDocuments: number;
  totalVectors: number;
}

export interface KnowledgeDocumentListResponse {
  items: KnowledgeDocument[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

export interface UploadKnowledgeDocumentPayload {
  file: File;
  category: KnowledgeDomain | string;
  title?: string;
  description?: string;
  onUploadProgress?: (percent: number) => void;
}
