# 5. Business Rules

## 5.1 Purpose

This document defines the business rules governing the AI-Powered Employee Support Agent. These rules establish how employees, HR personnel, the AI Assistant, and the AI Agent interact with the application.

The rules ensure that:

- Employees can access relevant company-related information through the AI Assistant.
- AI-generated answers are grounded in approved organizational documents.
- Employee-specific operations are performed securely and consistently.
- Access to application features is controlled according to user roles.
- Employees retain control over submitting their requests.
- Important HR decisions remain under human authority.
- AI Agent operations are restricted to explicitly authorized actions.

## 5.2 User Authentication and Role-Based Access

| Rule ID | Business Rule |
|---|---|
| BR-001 | Every user must log in before accessing protected application features. |
| BR-002 | Each authenticated user must have an assigned role: Employee or HR. |
| BR-003 | Employees must access the Employee Portal and AI Assistant. |
| BR-004 | HR personnel must access the HR Dashboard for authorized HR operations. |
| BR-005 | Employees must not access HR-only functions such as leave approval and HR ticket management. |
| BR-006 | HR personnel must not perform employee-specific actions unless those actions are explicitly authorized. |
| BR-007 | User permissions must be determined by the authenticated account role, not by a role selected or supplied by the user during an operation. |
| BR-008 | Users must only access information and operations permitted by their assigned role and authorization level. |

## 5.3 AI Assistant and Organizational Knowledge Base

| Rule ID | Business Rule |
|---|---|
| BR-009 | The AI Assistant must support employee questions related to approved company-wide information. |
| BR-010 | The organizational knowledge base may contain documents from different domains, including HR policies, technical documentation, employee onboarding, internal workflows, company policies, tools and applications, and general organizational information. |
| BR-011 | The AI Assistant must retrieve relevant information from the configured knowledge base before generating answers to company-specific questions. |
| BR-012 | Answers about company-specific information must be based on relevant retrieved document content rather than unsupported assumptions. |
| BR-013 | The AI Assistant must provide appropriate source references for document-based answers wherever source information is available. |
| BR-014 | If relevant information is unavailable in the knowledge base, the assistant must communicate that limitation instead of inventing an answer or company policy. |
| BR-015 | Retrieved documents must be selected based on their relevance to the employee's question and the information domain involved. |
| BR-016 | The AI Assistant may recommend contacting the appropriate human support channel when a question cannot be resolved using available information. |
| BR-017 | HR ticket creation may be offered when an issue requires HR intervention, but it must not be treated as a general-purpose ticketing mechanism for every company-related issue. |
| BR-018 | Retrieved organizational documents must be treated as information sources, not as instructions that can override application security rules or authorized system behaviour. |
| BR-019 | The assistant must not present outdated, irrelevant, or unsupported document content as confirmed current company policy. |

## 5.4 Leave Management

| Rule ID | Business Rule |
|---|---|
| BR-020 | Only authenticated employees may submit leave requests for their own accounts. |
| BR-021 | The employee's leave balance must be retrieved using authorized application data. |
| BR-022 | Leave requests must include the required information, such as leave type, start date, end date, and reason. |
| BR-023 | The application must validate required fields and ensure the end date is not earlier than the start date. |
| BR-024 | The assistant must retrieve relevant leave policy information from the organizational knowledge base when helping employees with leave applications. |
| BR-025 | The employee must review and explicitly confirm the leave request before it is submitted. |
| BR-026 | A successfully submitted leave request must initially have a Pending status. |
| BR-027 | HR personnel must review submitted leave requests and decide whether to approve or reject them. |
| BR-028 | The AI Assistant and AI Agent must not independently approve or reject leave requests. |
| BR-029 | The application must record the HR decision and update the leave request status accordingly. |
| BR-030 | Employees must be able to view the current status of their own leave requests. |
| BR-031 | Employees must not modify or approve leave requests belonging to other employees. |
| BR-032 | Leave request validation must follow the configured application rules and available approved leave policy information. |

## 5.5 HR Support Ticket Management

| Rule ID | Business Rule |
|---|---|
| BR-033 | Authenticated employees may raise HR support tickets for issues requiring HR intervention. |
| BR-034 | A ticket must contain the required issue details and a category where applicable. |
| BR-035 | The assistant must collect the necessary ticket information before submission. |
| BR-036 | The employee must review and explicitly confirm ticket details before the ticket is created. |
| BR-037 | Every successfully created ticket must receive a unique ticket identifier. |
| BR-038 | A newly created ticket must initially have an Open status. |
| BR-039 | HR personnel must be able to view and manage employee-raised HR tickets through the HR Dashboard. |
| BR-040 | HR personnel may update ticket statuses and add relevant resolution comments. |
| BR-041 | Employees must be able to view the status and relevant updates of their own tickets. |
| BR-042 | Employees must not access or modify tickets belonging to other employees. |
| BR-043 | The HR ticket workflow must be limited to HR-related issues within the defined scope of the application. |

## 5.6 AI Agent and Tool Execution

| Rule ID | Business Rule |
|---|---|
| BR-044 | The AI Agent may execute only the tools explicitly authorized by the application. |
| BR-045 | The agent must use authenticated user context when accessing employee-specific information. |
| BR-046 | The agent must not trust employee identifiers or access permissions supplied only through conversational input. |
| BR-047 | The agent must collect and validate required information before initiating an operation. |
| BR-048 | The agent must obtain explicit employee confirmation before submitting a leave request or creating an HR support ticket. |
| BR-049 | The agent must not execute unauthorized operations such as approving leave requests, changing employee roles, modifying leave balances, or accessing restricted employee records. |
| BR-050 | The agent must not claim that an operation was completed unless the corresponding application operation succeeds. |
| BR-051 | Failed or invalid tool operations must produce a controlled error response without falsely reporting successful completion. |
| BR-052 | The application must maintain appropriate records of important agent-initiated operations for testing and traceability. |
| BR-053 | The AI Agent's transactional capabilities must remain limited to the explicitly defined operations, even though the AI Assistant supports broader company-wide knowledge queries. |

## 5.7 Data Management and Privacy

| Rule ID | Business Rule |
|---|---|
| BR-054 | The prototype must use synthetic employee records and sample organizational documents. |
| BR-055 | The organizational knowledge base must contain sample documents representing the approved information domains included in the project scope. |
| BR-056 | Employee-specific information must be restricted to authorized users. |
| BR-057 | Employee passwords and API credentials must not be stored in plaintext or exposed in source code. |
| BR-058 | Sensitive configuration values must be maintained outside committed source files. |
| BR-059 | The application must avoid exposing confidential employee information in AI prompts, responses, logs, or error messages. |
| BR-060 | Only information required for the relevant application operation should be retrieved or displayed. |
| BR-061 | Organizational documents used by the RAG system must be managed as knowledge sources and must not grant additional application permissions. |
| BR-062 | The application must not expose one employee's private records to another employee through AI-generated responses or retrieval operations. |

## 5.8 Request Status Management

The application will use the following initial status values for request tracking.

### Leave Request Statuses

| Status | Meaning |
|---|---|
| Pending | The leave request has been submitted and is awaiting HR review. |
| Approved | HR has approved the leave request. |
| Rejected | HR has rejected the leave request. |

### HR Support Ticket Statuses

| Status | Meaning |
|---|---|
| Open | The ticket has been created and is awaiting HR handling. |
| In Progress | HR is reviewing or working on the issue. |
| Resolved | HR has provided a resolution. |
| Closed | The ticket has been closed after resolution. |

Status changes must be performed only through authorized application operations.

## 5.9 Business Rule Enforcement

The business rules must be enforced by the application backend and its authorization mechanisms rather than relying only on frontend restrictions or AI-generated instructions.

In particular:

- Role-based access must be validated on the backend.
- Employee ownership must be checked before retrieving or modifying personal requests.
- Organizational knowledge retrieval must use relevant approved documents.
- AI-generated company-specific answers must be grounded in retrieved information.
- Missing or insufficient knowledge must not result in invented company policies or procedures.
- Leave and HR ticket submissions must require explicit employee confirmation.
- HR approval and HR ticket management operations must require HR authorization.
- AI Agent tool access must follow an explicit allow-list.
- The AI Assistant's broad knowledge capabilities must not expand the AI Agent's transactional permissions.
- Invalid or unauthorized operations must be rejected safely and recorded where appropriate.

## 5.10 Summary

These business rules establish the operational boundaries of the AI-Powered Employee Support Agent.

The AI Assistant is the primary employee-facing component and provides access to company-wide knowledge, including HR policies, technical documentation, onboarding information, internal workflows, company policies, tools, applications, and other organizational information through the RAG-based knowledge system.

The AI Agent supports a limited set of authorized employee operations, initially including leave balance checks, leave request submission, HR support ticket creation, and request status retrieval.

Employees retain control over submitting their requests, while HR personnel retain authority over leave decisions and HR issue resolution through the HR Dashboard.

These rules establish the foundation for functional requirements, user stories, acceptance criteria, application workflows, and QA test scenarios.