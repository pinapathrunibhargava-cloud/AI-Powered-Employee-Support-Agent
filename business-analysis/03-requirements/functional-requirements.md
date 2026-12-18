# 6. Functional Requirements

## 6.1 Purpose

This document defines the functional requirements of the AI-Powered Employee Support Agent. It describes the features and operations the application must provide to employees and HR personnel.

The application will consist of a role-based login system, an AI-powered Employee Support Assistant, a company-wide RAG-based organizational knowledge base, controlled AI Agent operations, and a supporting HR Dashboard.

The AI Assistant will serve as the primary employee-facing component, providing answers to company-related questions and assisting employees with authorized operations. The HR Dashboard will support HR personnel in managing leave requests and employee-raised HR support tickets.

## 6.2 User Authentication and Role Management

| Requirement ID | Functional Requirement | Priority |
|---|---|---|
| FR-001 | The system shall provide a login interface for registered users. | High |
| FR-002 | The system shall authenticate users using valid login credentials. | High |
| FR-003 | The system shall identify the authenticated user's assigned role as Employee or HR. | High |
| FR-004 | The system shall redirect employees to the Employee Portal after successful login. | High |
| FR-005 | The system shall redirect HR personnel to the HR Dashboard after successful login. | High |
| FR-006 | The system shall restrict access to application features according to the authenticated user's role. | High |
| FR-007 | The system shall provide a logout function to terminate the user's authenticated session. | Medium |

## 6.3 AI Employee Support Assistant

The AI Assistant is the primary application component and the main interaction point for employees.

It must support questions across different company information domains, including HR, technical support, onboarding, internal workflows, company policies, tools, applications, and general organizational information.

| Requirement ID | Functional Requirement | Priority |
|---|---|---|
| FR-008 | The system shall provide a conversational interface for employees to submit company-related questions. | High |
| FR-009 | The AI Assistant shall process natural-language questions related to approved organizational information across different company domains. | High |
| FR-010 | The AI Assistant shall use the configured organizational knowledge base to answer company-specific questions. | High |
| FR-011 | The AI Assistant shall generate answers using relevant retrieved organizational document content. | High |
| FR-012 | The AI Assistant shall display source references for document-based answers wherever source information is available. | High |
| FR-013 | The AI Assistant shall communicate when relevant information cannot be found in the knowledge base instead of generating unsupported answers. | High |
| FR-014 | The AI Assistant shall offer HR ticket creation when an issue requires HR intervention. | High |
| FR-015 | The system shall display previous conversation messages within the active conversation. | Medium |

## 6.4 RAG-Based Organizational Knowledge Base

The RAG system will provide the AI Assistant with access to relevant information from approved company documents.

The knowledge base may contain sample documents from the following domains:

- HR policies and leave information.
- Technical support documentation.
- Employee onboarding information.
- Internal workflows and business processes.
- Company policies and procedures.
- Tools and applications used within the organization.
- General organizational information.

| Requirement ID | Functional Requirement | Priority |
|---|---|---|
| FR-016 | The system shall support a collection of sample organizational documents covering the defined company information domains. | High |
| FR-017 | The system shall extract and process text from supported organizational documents. | High |
| FR-018 | The system shall divide processed document content into searchable chunks. | High |
| FR-019 | The system shall generate embeddings for document chunks using an embedding model. | High |
| FR-020 | The system shall store document embeddings and associated metadata in a vector database. | High |
| FR-021 | The system shall retrieve relevant document chunks based on employee questions. | High |
| FR-022 | The system shall provide retrieved document content as context to the language model for answer generation. | High |
| FR-023 | The system shall maintain document metadata required to identify the source and information domain of retrieved content. | High |

## 6.5 Employee Self-Service Features

| Requirement ID | Functional Requirement | Priority |
|---|---|---|
| FR-024 | The Employee Portal shall provide access to the AI Assistant. | High |
| FR-025 | The system shall allow employees to request their own leave balance through the AI Assistant. | High |
| FR-026 | The system shall retrieve leave balance information using the authenticated employee's account. | High |
| FR-027 | The system shall allow employees to view their submitted leave requests. | High |
| FR-028 | The system shall allow employees to view their submitted HR support tickets. | High |
| FR-029 | The system shall display the latest available status of employee leave requests and HR support tickets. | High |

## 6.6 Leave Request Management

### Employee Leave Operations

| Requirement ID | Functional Requirement | Priority |
|---|---|---|
| FR-030 | The AI Assistant shall retrieve relevant leave policy information from the organizational knowledge base when assisting with a leave request. | High |
| FR-031 | The AI Assistant shall collect leave type, start date, end date, and reason from the employee. | High |
| FR-032 | The system shall validate required leave request information before submission. | High |
| FR-033 | The system shall validate that the leave end date is not earlier than the start date. | High |
| FR-034 | The AI Assistant shall present the completed leave request details for employee review. | High |
| FR-035 | The system shall require explicit employee confirmation before submitting a leave request. | High |
| FR-036 | The system shall create a leave request after successful validation and confirmation. | High |
| FR-037 | The system shall assign a unique identifier to each submitted leave request. | High |
| FR-038 | The system shall initially assign Pending status to a newly submitted leave request. | High |

### HR Leave Approval Operations

| Requirement ID | Functional Requirement | Priority |
|---|---|---|
| FR-039 | The HR Dashboard shall display submitted employee leave requests. | High |
| FR-040 | The HR Dashboard shall display relevant leave request details for review. | High |
| FR-041 | The system shall allow authorized HR personnel to approve a pending leave request. | High |
| FR-042 | The system shall allow authorized HR personnel to reject a pending leave request. | High |
| FR-043 | The system shall update the leave request status according to the HR decision. | High |
| FR-044 | The system shall record the HR decision associated with the leave request. | High |
| FR-045 | The Employee Portal shall display the updated status of the employee's leave request. | High |

## 6.7 HR Support Ticket Management

### Employee Ticket Operations

| Requirement ID | Functional Requirement | Priority |
|---|---|---|
| FR-046 | The AI Assistant shall allow employees to initiate an HR support ticket when human HR assistance is required. | High |
| FR-047 | The AI Assistant shall collect the required issue details from the employee. | High |
| FR-048 | The system shall validate the required ticket information before submission. | High |
| FR-049 | The AI Assistant shall present the ticket details for employee review. | High |
| FR-050 | The system shall require explicit employee confirmation before creating a ticket. | High |
| FR-051 | The system shall create an HR support ticket after successful validation and confirmation. | High |
| FR-052 | The system shall assign a unique identifier to each created ticket. | High |
| FR-053 | The system shall initially assign Open status to a newly created ticket. | High |
| FR-054 | The Employee Portal shall display the employee's submitted HR tickets and their statuses. | High |

### HR Ticket Management Operations

| Requirement ID | Functional Requirement | Priority |
|---|---|---|
| FR-055 | The HR Dashboard shall display employee-raised HR support tickets. | High |
| FR-056 | The HR Dashboard shall display relevant ticket details for review. | High |
| FR-057 | The system shall allow authorized HR personnel to update ticket statuses. | High |
| FR-058 | The system shall allow HR personnel to add comments or resolution details to tickets. | High |
| FR-059 | The system shall save ticket updates made by HR personnel. | High |
| FR-060 | The Employee Portal shall display the latest available ticket status and relevant resolution updates. | High |

## 6.8 AI Agent and Tool Integration

The AI Agent will support a limited set of authorized transactional operations. Its capabilities must remain separate from the broader knowledge-answering capabilities of the AI Assistant.

| Requirement ID | Functional Requirement | Priority |
|---|---|---|
| FR-061 | The system shall integrate an AI Agent capable of selecting from explicitly authorized application tools. | High |
| FR-062 | The AI Agent shall use an authorized tool to retrieve the authenticated employee's leave balance. | High |
| FR-063 | The AI Agent shall use an authorized tool to submit a validated leave request after employee confirmation. | High |
| FR-064 | The AI Agent shall use an authorized tool to create an HR support ticket after employee confirmation. | High |
| FR-065 | The AI Agent shall use authorized tools to retrieve the authenticated employee's leave request and HR ticket statuses. | High |
| FR-066 | The system shall validate tool inputs before executing operations. | High |
| FR-067 | The system shall prevent the AI Agent from executing unauthorized operations, including leave approval, employee role modification, and access to restricted employee records. | High |
| FR-068 | The system shall return a controlled response when a tool operation fails. | High |
| FR-069 | The system shall report an operation as successful only after the corresponding backend operation succeeds. | High |

## 6.9 QA and Evaluation Support

| Requirement ID | Functional Requirement | Priority |
|---|---|---|
| FR-070 | The project shall include automated UI tests for important employee and HR workflows. | High |
| FR-071 | The project shall include automated API tests for critical application operations. | High |
| FR-072 | The project shall include an evaluation dataset for testing RAG answer quality and retrieval relevance across the supported organizational information domains. | High |
| FR-073 | The project shall include tests for AI Agent tool selection and tool argument correctness. | High |
| FR-074 | The project shall include security tests for role-based access and unauthorized tool execution. | High |
| FR-075 | The project shall include prompt-injection tests to evaluate resistance to malicious instructions in user inputs and retrieved documents. | High |
| FR-076 | The project shall generate test and evaluation reports for reviewing application quality. | High |
| FR-077 | The project shall execute relevant automated tests through a configured CI pipeline. | High |

## 6.10 Functional Requirement Summary

The functional requirements are organized into the following modules:

| Module | Requirement IDs | Main Responsibility |
|---|---|---|
| Authentication and Role Management | FR-001 to FR-007 | Login, authentication, and role-based access |
| AI Employee Support Assistant | FR-008 to FR-015 | Conversational assistance for company-wide information |
| RAG Organizational Knowledge Base | FR-016 to FR-023 | Organizational document processing, embedding, and retrieval |
| Employee Self-Service | FR-024 to FR-029 | Employee access and request tracking |
| Leave Management | FR-030 to FR-045 | Leave submission and HR approval |
| HR Support Tickets | FR-046 to FR-060 | HR ticket creation and HR issue management |
| AI Agent Integration | FR-061 to FR-069 | Controlled transactional tool execution |
| QA and Evaluation | FR-070 to FR-077 | Automated testing and AI quality evaluation |

## 6.11 Summary

The functional requirements define the expected behaviour of the AI-Powered Employee Support Agent.

The AI Assistant is the primary employee-facing component. It provides company-wide knowledge assistance through RAG, using approved organizational documents covering HR, technical support, onboarding, internal workflows, company policies, tools, applications, and other relevant company information.

The AI Agent supports a limited set of authorized employee operations, including leave balance retrieval, leave request submission, HR support ticket creation, and request status retrieval. Employees must explicitly confirm requests before submission.

The supporting HR Dashboard enables HR personnel to review leave applications, make approval decisions, and manage employee-raised HR support tickets.

These requirements will serve as the foundation for user stories, Gherkin acceptance criteria, system design, implementation, and QA test coverage.