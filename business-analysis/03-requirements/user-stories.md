# 9. User Stories

## 9.1 Purpose

This document defines the user stories for the AI-Powered Employee Support Agent.

User stories describe the application's expected capabilities from the perspective of employees, HR personnel and project stakeholders. They help translate business requirements into manageable development tasks and provide a foundation for acceptance criteria, backlog prioritization and QA testing.

The user stories are organized into the following epics:

1. User Authentication and Role Management
2. AI Employee Support Assistant
3. Organizational Knowledge Base and RAG
4. Employee Self-Service
5. Leave Request Management
6. HR Support Ticket Management
7. AI Agent and Tool Integration
8. Quality Assurance and AI Evaluation

## 9.2 Epic 1: User Authentication and Role Management

**Epic Description:** Enable employees and HR personnel to securely access the application according to their assigned roles.

| Story ID | User Story | Priority | Related Requirements |
|---|---|---|---|
| US-001 | As a user, I want to log in using my credentials so that I can access the application securely. | High | FR-001, FR-002 |
| US-002 | As an employee, I want to be redirected to the Employee Portal after login so that I can access employee features. | High | FR-003, FR-004 |
| US-003 | As an HR representative, I want to be redirected to the HR Dashboard after login so that I can manage employee requests. | High | FR-003, FR-005 |
| US-004 | As a user, I want the application to restrict features according to my assigned role so that unauthorized operations are prevented. | High | FR-006 |
| US-005 | As a user, I want to log out securely so that my authenticated session is terminated. | Medium | FR-007 |

## 9.3 Epic 2: AI Employee Support Assistant

**Epic Description:** Provide employees with a centralized conversational AI Assistant for accessing company-wide information and completing supported employee self-service operations.

| Story ID | User Story | Priority | Related Requirements |
|---|---|---|---|
| US-006 | As an employee, I want to ask company-related questions in natural language so that I can obtain information without manually searching different organizational documents. | High | FR-008, FR-009 |
| US-007 | As an employee, I want the AI Assistant to provide answers using relevant company documents so that the information is specific to my organization. | High | FR-010, FR-011 |
| US-008 | As an employee, I want to see source references with AI-generated answers so that I can verify the supporting organizational information. | High | FR-012 |
| US-009 | As an employee, I want the assistant to inform me when relevant information is unavailable so that I am not misled by unsupported answers. | High | FR-013 |
| US-010 | As an employee, I want the assistant to offer HR ticket creation when an HR-related issue requires human assistance so that unresolved HR issues can be handled by HR personnel. | High | FR-014 |
| US-011 | As an employee, I want to view messages in my active conversation so that I can follow the discussion and ask relevant follow-up questions. | Medium | FR-015 |

## 9.4 Epic 3: Organizational Knowledge Base and RAG

**Epic Description:** Build a document-based knowledge retrieval system that provides relevant information from different company knowledge domains to the AI Assistant.

Supported knowledge domains include:

- HR policies and employee information.
- Technical support and technical documentation.
- Employee onboarding.
- Internal workflows and processes.
- Company policies and procedures.
- Tools and applications.
- General organizational information.

| Story ID | User Story | Priority | Related Requirements |
|---|---|---|---|
| US-012 | As a project administrator, I want to add sample organizational documents from supported company knowledge domains to the knowledge base so that the assistant can use them as information sources. | High | FR-016 |
| US-013 | As a system, I want to extract and divide document content into searchable chunks so that relevant information can be retrieved efficiently. | High | FR-017, FR-018 |
| US-014 | As a system, I want to generate embeddings for organizational document chunks so that semantically relevant information can be searched. | High | FR-019 |
| US-015 | As a system, I want to store embeddings and document metadata in a vector database so that document content can be retrieved with its source information and knowledge domain. | High | FR-020, FR-023 |
| US-016 | As an employee, I want the system to retrieve relevant sections from organizational documents for my questions so that the AI Assistant can generate grounded answers across supported company knowledge domains. | High | FR-021, FR-022 |

## 9.5 Epic 4: Employee Self-Service

**Epic Description:** Allow employees to access the AI Assistant, view their own information and track submitted requests through the Employee Portal.

| Story ID | User Story | Priority | Related Requirements |
|---|---|---|---|
| US-017 | As an employee, I want to access the AI Assistant from the Employee Portal so that I can obtain company information and employee assistance in one place. | High | FR-024 |
| US-018 | As an employee, I want to check my leave balance so that I can understand my available leave before applying. | High | FR-025, FR-026 |
| US-019 | As an employee, I want to view my submitted leave requests so that I can monitor their progress. | High | FR-027 |
| US-020 | As an employee, I want to view my submitted HR support tickets so that I can track reported issues. | High | FR-028 |
| US-021 | As an employee, I want to see the latest status of my requests and tickets so that I know whether HR action is pending or completed. | High | FR-029 |

## 9.6 Epic 5: Leave Request Management

**Epic Description:** Enable employees to submit leave requests through the AI Assistant and allow HR personnel to make approval decisions through the HR Dashboard.

### Employee Leave Operations

| Story ID | User Story | Priority | Related Requirements |
|---|---|---|---|
| US-022 | As an employee, I want to receive relevant leave policy information so that I understand the applicable leave rules before applying. | High | FR-030 |
| US-023 | As an employee, I want the AI Assistant to collect my leave details so that I can prepare a leave application conversationally. | High | FR-031 |
| US-024 | As an employee, I want the system to validate my leave details so that incomplete or invalid applications are not submitted. | High | FR-032, FR-033 |
| US-025 | As an employee, I want to review my leave application before submission so that I can verify the details. | High | FR-034 |
| US-026 | As an employee, I want to confirm or cancel my leave application so that I retain control over submitting the request. | High | FR-035 |
| US-027 | As an employee, I want my confirmed leave application to receive a unique request ID so that I can identify and track it. | High | FR-036, FR-037 |
| US-028 | As an employee, I want my newly submitted leave application to have Pending status so that I know it is awaiting HR review. | High | FR-038 |

### HR Leave Approval Operations

| Story ID | User Story | Priority | Related Requirements |
|---|---|---|---|
| US-029 | As an HR representative, I want to view submitted leave applications so that I can review employee requests. | High | FR-039, FR-040 |
| US-030 | As an HR representative, I want to approve pending leave applications so that eligible employee requests can be accepted. | High | FR-041, FR-043 |
| US-031 | As an HR representative, I want to reject pending leave applications so that requests that do not meet applicable conditions can be declined. | High | FR-042, FR-043 |
| US-032 | As an HR representative, I want the system to record my leave decisions so that the request history is traceable. | High | FR-044 |
| US-033 | As an employee, I want to view the HR decision on my leave application so that I know whether it has been approved or rejected. | High | FR-045 |

## 9.7 Epic 6: HR Support Ticket Management

**Epic Description:** Allow employees to raise HR-related issues and enable HR personnel to manage and resolve them.

### Employee Ticket Operations

| Story ID | User Story | Priority | Related Requirements |
|---|---|---|---|
| US-034 | As an employee, I want to raise an HR support ticket through the AI Assistant so that issues requiring HR intervention can be reported. | High | FR-046 |
| US-035 | As an employee, I want the assistant to collect my issue details so that HR receives sufficient information to understand the problem. | High | FR-047, FR-048 |
| US-036 | As an employee, I want to review my ticket details before submission so that I can verify the information. | High | FR-049 |
| US-037 | As an employee, I want to confirm or cancel ticket creation so that a ticket is not created without my approval. | High | FR-050 |
| US-038 | As an employee, I want a unique ticket ID after successful submission so that I can identify my issue. | High | FR-051, FR-052 |
| US-039 | As an employee, I want a newly created ticket to have Open status so that I know it has been registered. | High | FR-053 |
| US-040 | As an employee, I want to view my submitted tickets and their statuses so that I can track their progress. | High | FR-054 |

### HR Ticket Management Operations

| Story ID | User Story | Priority | Related Requirements |
|---|---|---|---|
| US-041 | As an HR representative, I want to view employee-raised HR support tickets so that I can identify issues requiring attention. | High | FR-055, FR-056 |
| US-042 | As an HR representative, I want to update ticket statuses so that employees can see the progress of their issues. | High | FR-057, FR-059 |
| US-043 | As an HR representative, I want to add resolution comments so that employees understand how their issues were handled. | High | FR-058 |
| US-044 | As an employee, I want to see the latest ticket status and relevant resolution updates so that I remain informed about my reported issue. | High | FR-060 |

## 9.8 Epic 7: AI Agent and Tool Integration

**Epic Description:** Enable the AI Agent to perform selected employee operations through controlled application tools while enforcing authorization and confirmation requirements.

| Story ID | User Story | Priority | Related Requirements |
|---|---|---|---|
| US-045 | As an employee, I want the AI Assistant to use authorized tools for supported operations so that I can complete requests conversationally. | High | FR-061 |
| US-046 | As an employee, I want the agent to retrieve my leave balance using my authenticated identity so that I receive my own information. | High | FR-062 |
| US-047 | As an employee, I want the agent to submit my leave request after my confirmation so that I can apply through the assistant. | High | FR-063 |
| US-048 | As an employee, I want the agent to create an HR ticket after my confirmation so that my HR-related issue is formally registered. | High | FR-064 |
| US-049 | As an employee, I want the agent to retrieve my request statuses so that I can check progress through the assistant. | High | FR-065 |
| US-050 | As a system administrator, I want tool inputs to be validated so that invalid operations are prevented. | High | FR-066 |
| US-051 | As an application owner, I want unauthorized agent operations to be blocked so that HR-only decisions and restricted data remain protected. | Critical | FR-067 |
| US-052 | As an employee, I want clear feedback when an agent operation fails so that I understand whether my request was completed. | High | FR-068, FR-069 |

## 9.9 Epic 8: Quality Assurance and AI Evaluation

**Epic Description:** Validate application functionality, AI behaviour, security and reliability through automated testing and evaluation.

| Story ID | User Story | Priority | Related Requirements |
|---|---|---|---|
| US-053 | As a QA engineer, I want automated UI tests for employee and HR workflows so that important user interactions are validated. | High | FR-070 |
| US-054 | As a QA engineer, I want automated API tests for critical backend operations so that application services are validated independently. | High | FR-071 |
| US-055 | As an AI evaluator, I want a prepared RAG evaluation dataset containing questions across supported company knowledge domains so that retrieval relevance and answer quality can be measured. | High | FR-072 |
| US-056 | As an AI evaluator, I want to evaluate agent tool selection and argument correctness so that agent operations can be validated. | High | FR-073 |
| US-057 | As a security tester, I want to test role-based access and unauthorized tool execution so that security restrictions are verified. | Critical | FR-074 |
| US-058 | As a security tester, I want to execute prompt-injection tests so that malicious instructions cannot override application safeguards. | High | FR-075 |
| US-059 | As a project developer, I want test and evaluation reports so that application quality can be reviewed and demonstrated. | High | FR-076 |
| US-060 | As a project developer, I want automated tests to run through CI so that code changes are continuously validated. | High | FR-077 |

## 9.10 User Story Priority Summary

The stories are prioritized based on their importance to the core application workflows.

| Priority | Description |
|---|---|
| Critical | Essential security and authorization requirements that must not be compromised. |
| High | Core application functionality required for the capstone demonstration. |
| Medium | Supporting functionality that improves usability and experience. |

### Recommended Implementation Order

| Phase | User Stories | Focus |
|---|---|---|
| Phase 1 | US-001 to US-005 | Authentication and role-based access |
| Phase 2 | US-012 to US-016 | Organizational knowledge base and RAG |
| Phase 3 | US-006 to US-011 | Employee AI Assistant |
| Phase 4 | US-017 to US-033 | Employee self-service and leave management |
| Phase 5 | US-034 to US-044 | HR support ticket management |
| Phase 6 | US-045 to US-052 | AI Agent and controlled tool integration |
| Phase 7 | US-053 to US-060 | QA automation, AI evaluation and security testing |

The implementation order is a suggested development sequence. Some components may be developed in parallel when their dependencies are available.

## 9.11 Definition of Done

A user story will be considered complete when:

1. The functionality described in the story is implemented.
2. Relevant business rules are enforced.
3. Associated acceptance criteria are satisfied.
4. Appropriate UI or API tests are executed.
5. Security and authorization requirements are validated where applicable.
6. Test evidence or results are recorded.
7. Relevant documentation is updated.

## 9.12 Summary

These 60 user stories describe the expected capabilities of the AI-Powered Employee Support Agent from the perspectives of employees, HR personnel, the project team and QA evaluators.

The AI Assistant remains the primary employee interaction point and provides access to information across supported company knowledge domains through the RAG knowledge base.

The AI Agent performs only selected authorized employee operations, while the HR Dashboard supports human review, leave approvals and HR support ticket resolution.

The stories provide a structured foundation for backlog planning, implementation prioritization, acceptance testing and requirements traceability.