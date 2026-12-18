import { apiClient } from './apiClient';
import type {
  HRTicket,
  LeaveBalance,
  LeaveRequest,
  LeaveRequestCreatePayload,
  TicketComment,
  TicketCreatePayload,
} from '@/types';

/**
 * Employee Self-Service API Service
 * --------------------------------------------------------------------------
 * Connects to authenticated /api/v1/employee/* endpoints.
 * Employee identity is strictly derived by the backend from the JWT token;
 * no employeeId is supplied by the client.
 */
export const employeeService = {
  async getMyLeaveBalance(): Promise<LeaveBalance> {
    const response = await apiClient.get<LeaveBalance>('/employee/leave-balance');
    return response.data;
  },

  async getMyLeaveRequests(): Promise<LeaveRequest[]> {
    const response = await apiClient.get<LeaveRequest[]>('/employee/leave-requests');
    return response.data;
  },

  async submitLeaveRequest(
    payload: LeaveRequestCreatePayload
  ): Promise<LeaveRequest> {
    const response = await apiClient.post<LeaveRequest>(
      '/employee/leave-requests',
      {
        leaveType: payload.leaveType,
        startDate: payload.startDate,
        endDate: payload.endDate,
        reason: payload.reason.trim(),
      }
    );
    return response.data;
  },

  async getMyTickets(): Promise<HRTicket[]> {
    const response = await apiClient.get<HRTicket[]>('/employee/tickets');
    return response.data;
  },

  async createTicket(payload: TicketCreatePayload): Promise<HRTicket> {
    const response = await apiClient.post<HRTicket>('/employee/tickets', {
      category: payload.category,
      subject: payload.subject.trim(),
      description: payload.description.trim(),
      priority: payload.priority,
    });
    return response.data;
  },

  async getMyTicketComments(ticketId: string): Promise<TicketComment[]> {
    const response = await apiClient.get<TicketComment[]>(
      `/employee/tickets/${ticketId}/comments`
    );
    return response.data;
  },
};
