/**
 * ISOLATED UI DEMONSTRATION RESPONDER
 * --------------------------------------------------------------------------
 * Deterministic local responder used ONLY in Demo Preview Mode so the UI can
 * be demonstrated without calling Groq or consuming any LLM API quota.
 */
import type { ChatMessage, LeaveBalance } from '@/types';

export function buildDemoAssistantReply(
  userText: string,
  leaveBalance: LeaveBalance
): ChatMessage {
  const normalized = userText.toLowerCase();
  const now = new Date().toISOString();
  const id = `msg-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;

  if (normalized.includes('balance') || normalized.includes('remaining leave')) {
    return {
      id,
      role: 'assistant',
      timestamp: now,
      toolExecution: {
        toolName: 'check_leave_balance',
        status: 'completed',
        summary: 'Retrieved authenticated employee leave balance',
      },
      content: `Here is your current simulated leave balance:\n\n- **Annual Leave:** ${leaveBalance.annualRemaining} days remaining (${leaveBalance.annualUsed} of ${leaveBalance.annualTotal} used)\n- **Sick Leave:** ${leaveBalance.sickRemaining} days remaining (${leaveBalance.sickUsed} of ${leaveBalance.sickTotal} used)\n- **Casual Leave:** ${leaveBalance.casualRemaining} days remaining (${leaveBalance.casualUsed} of ${leaveBalance.casualTotal} used)\n\nWould you like me to help prepare a leave request?`,
    };
  }

  if (
    normalized.includes('submit a leave') ||
    normalized.includes('apply for leave') ||
    normalized.includes('request leave') ||
    normalized.includes('leave request')
  ) {
    return {
      id,
      role: 'assistant',
      timestamp: now,
      toolExecution: {
        toolName: 'submit_leave_request',
        status: 'awaiting_confirmation',
        summary: 'Validated leave details against policy — awaiting explicit confirmation',
      },
      content:
        'I checked the **HR Leave Policy** and verified you have **12 Annual Leave days** available. Please review the prepared leave request summary below and explicitly confirm before I submit it to HR.',
      citations: [
        {
          id: 'cit-demo-lr',
          documentTitle: 'HR Leave & Attendance Policy 2026',
          filename: 'HR_Leave_Policy_2026.pdf',
          domain: 'HR Policies',
          section: 'Section 3.4 — Leave Submission & Approval',
          excerpt:
            'All leave submissions remain Pending until reviewed and approved by HR personnel.',
          relevanceScore: 0.92,
        },
      ],
      confirmationDraft: {
        id: `draft-lr-${Date.now()}`,
        actionType: 'leave_request',
        status: 'pending',
        title: 'Leave Request Confirmation',
        fields: [
          { label: 'Leave Type', value: 'Annual Leave' },
          { label: 'Start Date', value: 'Dec 23, 2026' },
          { label: 'End Date', value: 'Dec 24, 2026' },
          { label: 'Duration', value: '2 business days' },
          { label: 'Reason', value: 'Personal year-end break' },
        ],
      },
    };
  }

  if (
    normalized.includes('ticket') ||
    normalized.includes('payroll') ||
    normalized.includes('hr issue') ||
    normalized.includes('human assistance')
  ) {
    return {
      id,
      role: 'assistant',
      timestamp: now,
      toolExecution: {
        toolName: 'create_hr_support_ticket',
        status: 'awaiting_confirmation',
        summary: 'Prepared HR support ticket draft — awaiting explicit confirmation',
      },
      content:
        'I can register an HR support ticket so HR personnel can review and follow up on this request. Please verify the ticket summary below and confirm creation.',
      confirmationDraft: {
        id: `draft-tkt-${Date.now()}`,
        actionType: 'hr_ticket',
        status: 'pending',
        title: 'HR Support Ticket Confirmation',
        fields: [
          { label: 'Category', value: 'Payroll & Benefits' },
          { label: 'Priority', value: 'Medium' },
          { label: 'Subject', value: 'Payroll deduction / benefits clarification' },
          {
            label: 'Description',
            value: userText,
          },
        ],
      },
    };
  }

  if (normalized.includes('leave') || normalized.includes('sick') || normalized.includes('policy')) {
    return {
      id,
      role: 'assistant',
      timestamp: now,
      content:
        'Based on the **HR Leave & Attendance Policy 2026**:\n\n- **Annual Leave:** 18 days per year (up to 5 unused days carry over into Q1).\n- **Sick Leave:** 10 days per year; medical certificate required for absences exceeding 2 consecutive days.\n- **Casual Leave:** 6 days per year for urgent personal errands.\n\nAll submitted leave applications start in **Pending** status and require HR approval.',
      citations: [
        {
          id: 'cit-demo-hr',
          documentTitle: 'HR Leave & Attendance Policy 2026',
          filename: 'HR_Leave_Policy_2026.pdf',
          domain: 'HR Policies',
          section: 'Sections 3.1 – 3.3',
          excerpt:
            'Annual Leave (18 days), Sick Leave (10 days), and Casual Leave (6 days) are allocated annually to all full-time employees.',
          relevanceScore: 0.95,
        },
      ],
    };
  }

  if (normalized.includes('vpn') || normalized.includes('dev') || normalized.includes('environment')) {
    return {
      id,
      role: 'assistant',
      timestamp: now,
      content:
        'Per the **Developer Workstation & VPN Setup Guide**:\n\n1. Launch the **Enterprise VPN Client** and connect to `corp-sso-gateway` with SSO + MFA.\n2. Run the internal bootstrap script documented in Section 3 to install container runtimes and configure `artifacts.internal` credentials.\n3. Verify local service health before cloning project repositories.',
      citations: [
        {
          id: 'cit-demo-it',
          documentTitle: 'Developer Workstation & VPN Setup Guide',
          filename: 'IT_Developer_Onboarding_Guide.md',
          domain: 'Technical Support',
          section: 'Sections 2.1 – 3.2',
          excerpt:
            'Connect via corp-sso-gateway prior to accessing internal package registries or staging environments.',
          relevanceScore: 0.93,
        },
      ],
    };
  }

  if (normalized.includes('onboarding') || normalized.includes('first-week') || normalized.includes('checklist')) {
    return {
      id,
      role: 'assistant',
      timestamp: now,
      content:
        'Your **First-Week Onboarding Checklist** covers four core milestones:\n\n1. **Day 1:** Activate corporate SSO, MFA hardware key, and workstation encryption.\n2. **Day 2:** Attend HR Policy & Benefits orientation session.\n3. **Day 3:** Complete mandatory Information Security & Compliance training.\n4. **Days 4–5:** Meet your onboarding buddy and configure team access tools.',
      citations: [
        {
          id: 'cit-demo-onboard',
          documentTitle: 'New Hire First-Week Checklist',
          filename: 'New_Hire_First_Week_Checklist.pdf',
          domain: 'Employee Onboarding',
          section: 'Week 1 Schedule',
          excerpt:
            'New hires complete SSO/MFA setup on Day 1, HR orientation on Day 2, and security compliance modules by Day 3.',
          relevanceScore: 0.91,
        },
      ],
    };
  }

  if (normalized.includes('expense') || normalized.includes('travel') || normalized.includes('reimbursement')) {
    return {
      id,
      role: 'assistant',
      timestamp: now,
      content:
        'Under the **Expense & Travel Workflow SOP**:\n\n- Submit itemized receipts within **14 calendar days** of expenditure.\n- Requests under $250 are routed to your reporting manager; amounts above $250 require department head approval.\n- Approved reimbursements are processed in the next semi-monthly payroll cycle.',
      citations: [
        {
          id: 'cit-demo-exp',
          documentTitle: 'Expense & Travel Workflow SOP',
          filename: 'Expense_Travel_Workflow_SOP.docx',
          domain: 'Internal Workflows',
          section: 'Section 4 — Reimbursement SLA',
          excerpt:
            'Expense claims must include itemized receipts within 14 days and follow tiered manager/department approval.',
          relevanceScore: 0.9,
        },
      ],
    };
  }

  return {
    id,
    role: 'assistant',
    timestamp: now,
    isFallbackNotice: true,
    content:
      'I could not find verified information for this specific question in the current organizational knowledge base. Rather than guessing company policy, I recommend checking the phrasing or creating an **HR Support Ticket** if you need direct assistance from HR personnel.',
  };
}
