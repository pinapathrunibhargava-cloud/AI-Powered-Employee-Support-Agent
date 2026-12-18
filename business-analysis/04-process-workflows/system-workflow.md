# System Workflow

## 1. Introduction

The AI-Powered Employee Support Agent is designed to simplify employee interactions with company information and selected employee support operations through an AI-powered self-service assistant.

The AI Assistant is the primary component of the application. It helps employees obtain answers to company-related questions across different organizational knowledge domains, including HR policies, technical support and documentation, employee onboarding, internal workflows, company policies, tools and applications, and general organizational information.

The system uses Retrieval-Augmented Generation (RAG) to retrieve relevant information from approved organizational documents. A controlled AI Agent supports specific employee operations, such as checking leave balances, submitting leave requests, retrieving request statuses, and creating HR support tickets.

A supporting HR Dashboard allows authorized HR personnel to review leave requests, approve or reject them, manage employee-raised HR support tickets, and update their statuses.

The system separates company-wide knowledge assistance from restricted transactional operations. The AI Assistant can answer questions across supported knowledge domains, while its authorized actions remain limited to the operations defined by the application.

## 2. System Actors

| Actor | Responsibilities |
|---|---|
| Employee | Logs in, interacts with the AI Assistant, asks company-related questions, submits leave requests, and raises or tracks HR support tickets. |
| AI Assistant | Understands employee queries, retrieves relevant organizational information, generates grounded answers, and assists with permitted employee operations. |
| HR Personnel | Reviews leave requests, approves or rejects them, manages HR support tickets, and updates their statuses. |
| Application Backend | Handles authentication, authorization, business rules, database operations, and communication between application components. |

## 3. High-Level System Workflow

The system follows the workflow below:

1. The user accesses the application and logs in.
2. The backend authenticates the user and identifies their role.
3. Employees are directed to the Employee Portal, while HR personnel are directed to the HR Dashboard.
4. Employees interact with the AI Assistant for company-wide information and supported employee operations.
5. The AI Assistant determines whether the query requires organizational knowledge retrieval, a permitted agent action, or human intervention.
6. The system processes the request using the RAG pipeline, controlled agent tools, or HR ticket management functionality.
7. HR personnel handle requests requiring human review or approval.
8. Employees can track the status of their leave requests and HR support tickets.

## 4. Detailed Workflow

### 4.1 User Authentication and Role-Based Access

1. The user opens the application login page.
2. The user enters their registered demo credentials.
3. The backend validates the credentials.
4. The system identifies the authenticated user's role.
5. Based on the role:
   - Employees access the Employee Portal containing the AI Assistant and employee self-service features.
   - HR personnel access the HR Dashboard.
6. Unauthorized users are prevented from accessing restricted application features.

**Expected Outcome:** Users can access only the features permitted by their authenticated roles.

### 4.2 AI Assistant – Company-Wide Question Answering (RAG Workflow)

This is the primary workflow of the application.

1. The employee logs in and opens the AI Assistant.
2. The employee submits a company-related question, such as:
   - What is the company's leave policy?
   - How do I configure the company's development environment?
   - What is the employee onboarding procedure?
   - What is the work-from-home policy?
   - How do I access a particular internal application?
3. The backend forwards the query to the RAG pipeline.
4. The retrieval component searches the configured organizational knowledge base.
5. Relevant document content is retrieved from the supported knowledge domains, such as:
   - HR policies and employee information.
   - Technical support and technical documentation.
   - Employee onboarding.
   - Internal workflows and processes.
   - Company policies and procedures.
   - Tools and applications.
   - General organizational information.
6. The retrieved content is provided to the language model as context.
7. The language model generates an answer using the employee query and retrieved information.
8. The assistant presents the response along with relevant source references.
9. If sufficient supporting information is unavailable, the assistant communicates the limitation rather than inventing an answer.
10. If an HR-related issue requires human assistance, the assistant can offer to create an HR support ticket.

**Expected Outcome:** Employees receive relevant, document-grounded answers across supported company knowledge domains.

### 4.3 Leave Request Workflow (Agent-Assisted)

The AI Assistant helps employees submit leave requests, while HR personnel retain final approval authority.

1. The employee asks the AI Assistant to apply for leave.
2. The assistant retrieves relevant leave policy information from the organizational knowledge base.
3. The assistant collects the required leave details, such as:
   - Leave type.
   - Start date.
   - End date.
   - Reason for leave, if required.
4. The controlled agent tool retrieves the authenticated employee's simulated leave balance.
5. The assistant validates the request against the available business rules and applicable policy information.
6. The assistant presents the request details for employee confirmation.
7. After explicit confirmation, the system submits the leave request.
8. The request is stored with a Pending status.
9. HR personnel can view the pending request through the HR Dashboard.
10. HR reviews the request and approves or rejects it.
11. The system updates the request status.
12. The employee can check the updated leave request status through the application.

**Expected Outcome:** Employees can submit leave requests through the AI Assistant, while HR maintains control over approval decisions.

### 4.4 HR Support Ticket Workflow

This workflow handles employee HR-related issues that require human assistance or cannot be adequately resolved through available organizational information.

1. The employee describes an HR-related issue to the AI Assistant.
2. The assistant attempts to understand the issue and retrieve relevant information using RAG.
3. If the available information resolves the issue, the assistant provides an answer.
4. If the issue requires human intervention or cannot be resolved using available information, the assistant offers to create an HR support ticket.
5. The assistant collects the necessary ticket details, such as:
   - Issue category.
   - Issue description.
   - Relevant details.
6. The assistant displays the ticket information for employee confirmation.
7. After explicit confirmation, the system creates the ticket.
8. The ticket is stored and made available in the HR Dashboard.
9. HR personnel review the ticket and take appropriate action.
10. HR updates the ticket status and adds resolution comments when applicable.
11. The employee can view the ticket status and available updates.

**Expected Outcome:** Employees can raise and track HR issues, while HR personnel handle cases requiring human intervention.

### 4.5 HR Dashboard Workflow

The HR Dashboard is a supporting component intended for authorized HR personnel.

After successful authentication, HR personnel can:

**A. Leave Request Management**

1. View submitted leave requests.
2. Review employee and leave details.
3. Approve or reject pending requests.
4. Update the request status.
5. View previously processed leave requests.

**B. HR Ticket Management**

1. View employee-raised HR support tickets.
2. Review ticket descriptions and categories.
3. Update ticket statuses.
4. Add comments or resolution information.
5. View ticket history.

**Expected Outcome:** HR personnel can manage employee requests through a centralized interface without relying on the AI Assistant for approval or resolution decisions.

## 5. AI and Human Responsibility

The system follows a human-supervised approach. The AI Assistant supports employees and performs only explicitly permitted actions.

| Activity | AI Assistant | Employee | HR Personnel |
|---|---|---|---|
| Retrieve organizational information | Performs through RAG | Asks questions | Maintains relevant source documents |
| Generate company-specific answers | Performs using retrieved context | Reviews response | Provides human support when needed |
| Check leave balance | Retrieves through an authorized tool | Requests information | Maintains simulated records |
| Prepare leave request | Assists | Provides details | — |
| Confirm leave submission | Waits for confirmation | Confirms | — |
| Approve or reject leave | Not permitted | Views status | Performs |
| Create HR support ticket | Assists after confirmation | Confirms submission | — |
| Review and resolve HR tickets | Not permitted to make HR decisions | Tracks status | Performs |
| Update ticket status | Not permitted | Views updates | Performs |

## 6. System Components and Their Responsibilities

| Component | Responsibility |
|---|---|
| Login Page | Provides user authentication and role-based access. |
| Employee Interface | Provides access to the AI Assistant and employee request tracking. |
| AI Assistant | Handles employee conversations, company-wide knowledge questions, and supported employee workflows. |
| RAG Pipeline | Retrieves relevant information from organizational documents and provides context for grounded answers. |
| Organizational Knowledge Base | Stores and organizes approved documents across supported company knowledge domains. |
| Language Model | Generates responses using the employee query and retrieved context. |
| Agent Tools | Perform permitted operations such as checking leave balances, submitting leave requests, retrieving request statuses, and creating HR tickets. |
| Backend Services | Enforce business rules, authorization, validation, and application operations. |
| Database | Stores demo users, leave balances, leave requests, tickets, and their statuses. |
| HR Dashboard | Allows HR personnel to review leave requests and manage HR support tickets. |

## 7. Security and Control Considerations

The following controls are considered in the proposed workflow:

1. Role-based access ensures employees and HR personnel can access only their permitted features.
2. Employee-specific information is retrieved using the authenticated user's identity.
3. The AI Assistant cannot access or disclose another employee's private information.
4. Leave requests and HR tickets require explicit employee confirmation before submission.
5. Leave approval and rejection remain exclusively under HR control.
6. Ticket resolution and HR status updates remain under HR control.
7. The assistant must use approved organizational documents as its source of information and avoid unsupported answers.
8. User inputs and retrieved documents must be handled with appropriate safeguards against prompt injection and unauthorized actions.
9. The backend must independently enforce authorization and business rules rather than relying on AI-generated decisions.
10. Retrieved document content must be treated as reference information and must not override application instructions, security rules, or authorized tool restrictions.

## 8. Assumptions and Scope Boundaries

The proposed workflow is based on the following assumptions:

- The application uses fictional organization details and synthetic employee records.
- Sample organizational documents are used as knowledge sources for RAG across supported company domains.
- The knowledge base may contain sample HR policies, technical documentation, onboarding guides, internal workflows, company policies, and tool or application documentation.
- Leave balances and request records are maintained using simulated application data.
- Initial authentication uses predefined demo accounts for employees and HR personnel.
- The AI Assistant uses a language model through an API for response generation.
- Agent operations are restricted to the tools explicitly permitted by the application.
- HR personnel make final leave approval and ticket resolution decisions.
- The prototype uses a controlled set of sample documents and does not require integration with actual organizational repositories.

The initial prototype does not include:

- Integration with real enterprise HRMS platforms.
- Actual payroll processing or salary management.
- Real employee records or confidential company data.
- Automatic leave approval by AI.
- Autonomous resolution of HR support tickets.
- Unrestricted execution of company operations by the AI Agent.
- Integration with live enterprise IT service management platforms.

## 9. Conclusion

The proposed system provides an AI-powered self-service experience for company-wide employee information and selected employee support operations.

The AI Assistant acts as the primary interface, using RAG to answer questions across supported organizational knowledge domains and controlled agent tools to assist with leave requests, leave balance checks, request status retrieval, and HR ticket creation.

The supporting HR Dashboard enables authorized HR personnel to review leave requests, make approval decisions, and manage employee-raised HR support tickets.

By combining company-wide knowledge assistance with controlled AI operations and human oversight, the system aims to improve access to organizational information, simplify routine employee interactions, and maintain appropriate control over HR operations.