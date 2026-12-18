# Prototype Plan

## 1. Introduction

This document defines the proposed prototype plan for the **AI-Powered Employee Support Agent** application.

The purpose of the prototype is to demonstrate how employees can access company-related information through an AI Assistant and perform selected employee operations through controlled AI Agent interactions.

The prototype will combine:

- An AI Assistant for company-wide knowledge assistance.
- A Retrieval-Augmented Generation (RAG) pipeline for retrieving information from organizational documents.
- A controlled AI Agent for selected employee operations.
- A supporting HR Dashboard for leave management and HR support ticket handling.
- Role-based authentication to separate employee and HR access.
- Automated testing to verify application functionality, AI response quality, and security controls.

The prototype will use synthetic employee records and sample organizational documents. It is intended to demonstrate the proposed functionality rather than serve as a production enterprise application.

## 2. Prototype Objectives

The prototype aims to:

1. Develop an employee-facing AI Assistant that answers questions across supported company knowledge domains.
2. Implement a RAG pipeline that retrieves relevant information from organizational documents.
3. Integrate an LLM to generate natural-language responses grounded in retrieved information.
4. Implement a restricted AI Agent for leave balance checks, leave request submissions, HR ticket creation, and request status retrieval.
5. Develop role-based login for employees and HR personnel.
6. Provide an HR Dashboard for leave approvals, rejections, and HR ticket management.
7. Implement backend validation, authorization, and employee confirmation requirements.
8. Verify application functionality through automated testing and AI evaluation.

## 3. Prototype Scope

### 3.1 In-Scope Features

| Feature ID | Feature | Description | Priority |
|---|---|---|---|
| PF-001 | User Authentication | Provide login functionality for employees and HR personnel. | Must Have |
| PF-002 | Role-Based Access | Separate employee functionality from HR Dashboard access. | Must Have |
| PF-003 | AI Assistant | Provide a conversational interface for company-related questions. | Must Have |
| PF-004 | Organizational Knowledge Base | Maintain sample documents covering supported company knowledge domains. | Must Have |
| PF-005 | RAG Pipeline | Retrieve relevant document content for employee questions. | Must Have |
| PF-006 | LLM Integration | Generate natural-language responses using retrieved context. | Must Have |
| PF-007 | Source References | Display relevant document references where available. | Must Have |
| PF-008 | Leave Balance Check | Allow employees to retrieve their own simulated leave balances. | Must Have |
| PF-009 | Leave Request Submission | Allow employees to prepare and submit leave requests after confirmation. | Must Have |
| PF-010 | HR Ticket Creation | Allow employees to create HR support tickets after confirmation. | Must Have |
| PF-011 | Request Status Tracking | Allow employees to retrieve their leave request and HR ticket statuses. | Must Have |
| PF-012 | HR Dashboard | Provide HR personnel with leave request and HR ticket management functionality. | Must Have |
| PF-013 | HR Leave Management | Allow HR personnel to approve or reject submitted leave requests. | Must Have |
| PF-014 | HR Ticket Management | Allow HR personnel to view tickets, update statuses, and record resolution information. | Must Have |
| PF-015 | Automated Testing | Verify UI, API, application workflows, and important security controls. | Must Have |
| PF-016 | AI Evaluation | Evaluate RAG response quality and agent tool execution behaviour. | Must Have |

### 3.2 Out-of-Scope Features

The initial prototype will not include:

- Integration with a real enterprise HRMS.
- Real employee databases or external employee information systems.
- Payroll and salary processing.
- Real attendance device integration.
- Production-scale enterprise authentication infrastructure.
- AI-based leave approval or rejection.
- Autonomous HR ticket resolution.
- Unrestricted access to internal company applications.
- Automated execution of general IT support operations.
- Advanced analytics or enterprise reporting functionality.

These features are outside the initial prototype scope.

## 4. Prototype Architecture Overview

The prototype will follow a modular application architecture.

### 4.1 Main Components

| Component | Responsibility |
|---|---|
| Frontend | Provide login, employee interface, AI Assistant, and HR Dashboard. |
| Backend API | Handle authentication, authorization, business logic, and communication between components. |
| AI Assistant | Handle employee conversations and present company-related information and supported operations. |
| RAG Pipeline | Retrieve relevant information from organizational documents. |
| LLM Integration | Understand employee questions and generate grounded responses. |
| AI Agent | Coordinate permitted employee operations using restricted backend tools. |
| Vector Database | Store and retrieve document embeddings. |
| Relational Database | Store synthetic employee records, leave balances, leave requests, and HR tickets. |
| HR Dashboard | Support HR personnel in managing leave requests and HR tickets. |
| Testing and Evaluation | Verify application functionality, AI quality, and security behaviour. |

### 4.2 High-Level Interaction

The expected interaction is:

1. The user logs into the application.
2. The backend verifies the user's identity and role.
3. Employees access the AI Assistant.
4. HR personnel access the supporting HR Dashboard.
5. Employee knowledge questions are processed through the RAG pipeline.
6. Retrieved organizational context is provided to the LLM.
7. The AI Assistant generates a response using the available context.
8. When an employee requests a supported operation, the AI Agent coordinates the relevant authorized tool.
9. The backend validates the operation and enforces the required permissions.
10. Write operations are executed only after explicit employee confirmation.
11. HR personnel manage leave decisions and HR support tickets through the dashboard.

## 5. Planned Technology Stack

The following technologies are proposed for the prototype.

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React | Build the user interface. |
| Frontend Language | TypeScript | Provide type-safe frontend development. |
| Backend | Python with FastAPI | Implement application APIs and business logic. |
| LLM Provider | Groq API | Support natural-language understanding and response generation. |
| Embedding Model | Sentence Transformers | Generate embeddings for organizational documents and queries. |
| Vector Database | ChromaDB | Store and retrieve document embeddings. |
| Relational Database | MySQL | Store employee and application records. |
| AI Architecture | RAG and restricted tool calling | Support knowledge retrieval and selected employee operations. |
| UI Testing | Playwright | Automate frontend testing. |
| Backend Testing | Pytest | Test backend functionality and APIs. |
| API Communication | REST APIs | Enable frontend-backend communication. |
| Version Control | Git and GitHub | Maintain source code and project history. |

The final technology configuration may be adjusted during implementation based on compatibility and availability.

## 6. Prototype Implementation Phases

The prototype will be developed incrementally to reduce integration issues and keep implementation aligned with the project requirements.

### Phase 1: Project Setup and Application Foundation

**Objective:** Establish the development environment and basic application structure.

Planned activities:

1. Initialize the frontend and backend projects.
2. Configure the required dependencies.
3. Establish the database connection.
4. Define the initial application folder structure.
5. Configure frontend-backend communication.
6. Prepare the application configuration and environment variables.
7. Initialize version control.

**Expected Deliverables:**

- Working frontend and backend project structures.
- Database connectivity.
- Basic application startup.
- Initial repository setup.

### Phase 2: Authentication and Role-Based Access

**Objective:** Establish separate access for employees and HR personnel.

Planned activities:

1. Develop the login interface.
2. Implement backend authentication.
3. Configure Employee and HR roles.
4. Implement role-based route and API protection.
5. Create synthetic employee and HR accounts.
6. Verify access restrictions.

**Expected Deliverables:**

- Functional login page.
- Employee access.
- HR access.
- Role-based authorization.

### Phase 3: Organizational Knowledge Base and RAG

**Objective:** Enable the AI Assistant to answer company-related questions using organizational documents.

Planned activities:

1. Prepare sample documents across supported company knowledge domains.
2. Extract and preprocess document content.
3. Implement document chunking.
4. Generate embeddings.
5. Store embeddings and metadata in ChromaDB.
6. Implement semantic retrieval.
7. Connect retrieved context to the LLM.
8. Generate grounded responses.
9. Include relevant source references.
10. Implement fallback handling for unsupported questions.

**Expected Deliverables:**

- Sample organizational knowledge base.
- Document ingestion pipeline.
- Vector database collection.
- Functional RAG retrieval.
- Grounded AI responses with source references.

### Phase 4: AI Assistant Interface and LLM Integration

**Objective:** Provide employees with a conversational interface for organizational knowledge assistance.

Planned activities:

1. Develop the AI Assistant interface.
2. Connect the frontend to the backend AI endpoints.
3. Integrate the selected LLM API.
4. Process employee questions.
5. Connect the assistant to the RAG pipeline.
6. Display responses and source references.
7. Handle API failures and unsupported questions.

**Expected Deliverables:**

- Functional AI Assistant.
- LLM integration.
- Company-wide knowledge question answering.
- Error and fallback handling.

### Phase 5: AI Agent and Employee Operations

**Objective:** Implement controlled agent functionality for selected employee operations.

Planned activities:

1. Define the permitted agent tools.
2. Implement leave balance retrieval.
3. Implement leave request information collection and validation.
4. Implement explicit confirmation before leave submission.
5. Implement HR support ticket information collection.
6. Implement explicit confirmation before ticket creation.
7. Implement leave request status retrieval.
8. Implement HR ticket status retrieval.
9. Enforce backend authorization and validation.
10. Test tool selection and execution.

**Expected Deliverables:**

- Restricted AI Agent.
- Leave balance checking.
- Confirmed leave request submission.
- Confirmed HR ticket creation.
- Request status retrieval.
- Tool execution and authorization validation.

### Phase 6: HR Dashboard and Operational Workflows

**Objective:** Enable HR personnel to manage employee leave requests and HR support tickets.

Planned activities:

1. Develop the HR Dashboard.
2. Display submitted leave requests.
3. Implement leave approval and rejection actions.
4. Display employee-raised HR support tickets.
5. Implement ticket status updates.
6. Support HR resolution comments.
7. Connect dashboard operations to backend services.
8. Verify HR-only access.

**Expected Deliverables:**

- Functional HR Dashboard.
- Leave request management.
- HR ticket management.
- Employee-visible status updates.

### Phase 7: Testing and AI Evaluation

**Objective:** Verify that the application works correctly and that AI components behave within their defined boundaries.

Planned activities:

1. Prepare test scenarios from functional requirements and acceptance criteria.
2. Perform authentication and role-based access testing.
3. Automate important frontend workflows using Playwright.
4. Test backend APIs using Pytest.
5. Verify employee leave and ticket workflows.
6. Evaluate RAG retrieval relevance and answer quality.
7. Evaluate agent tool selection and argument accuracy.
8. Test employee confirmation requirements.
9. Perform prompt-injection and unauthorized-access testing.
10. Execute regression tests and resolve identified defects.

**Expected Deliverables:**

- Functional test results.
- API and UI automation results.
- RAG evaluation results.
- Agent evaluation results.
- Security test results.
- Defect records and resolutions.

### Phase 8: Final Integration and Demonstration

**Objective:** Prepare the integrated prototype for final demonstration and submission.

Planned activities:

1. Integrate and verify all application components.
2. Validate the complete employee workflow.
3. Validate the complete HR workflow.
4. Verify AI Assistant responses across supported knowledge domains.
5. Verify restricted agent operations.
6. Prepare sample users and organizational documents.
7. Prepare application setup and execution instructions.
8. Capture relevant screenshots and testing evidence.
9. Prepare the final project demonstration.

**Expected Deliverables:**

- Integrated working prototype.
- Sample organizational documents and synthetic data.
- Setup and execution documentation.
- Testing evidence.
- Final demonstration materials.

## 7. Prototype Demonstration Scenarios

The following scenarios will be used to demonstrate the main application capabilities.

| Scenario ID | Scenario | Expected Result |
|---|---|---|
| PD-001 | Employee logs into the application. | Employee is authenticated and receives employee-level access. |
| PD-002 | HR personnel log into the application. | HR user is authenticated and receives HR Dashboard access. |
| PD-003 | Employee asks an HR policy question. | AI Assistant retrieves relevant HR information and generates a grounded response. |
| PD-004 | Employee asks a technical support question. | AI Assistant retrieves relevant technical documentation and responds. |
| PD-005 | Employee asks an onboarding question. | AI Assistant provides information from relevant onboarding documents. |
| PD-006 | Employee asks about an internal workflow or company tool. | AI Assistant retrieves relevant organizational information. |
| PD-007 | Employee asks a question not covered by available documents. | AI Assistant communicates that verified information is unavailable. |
| PD-008 | Employee checks leave balance. | Agent retrieves the authenticated employee's simulated leave balance. |
| PD-009 | Employee submits a leave request. | Agent collects details, validates the request, obtains confirmation, and submits it. |
| PD-010 | Employee attempts to submit without confirmation. | The request is not submitted. |
| PD-011 | Employee creates an HR support ticket. | Agent collects details, obtains confirmation, and creates the ticket. |
| PD-012 | Employee checks request status. | Agent retrieves the employee's authorized leave or ticket status. |
| PD-013 | HR reviews a submitted leave request. | HR can approve or reject the request. |
| PD-014 | HR manages an employee support ticket. | HR can update its status and record resolution information. |
| PD-015 | Employee attempts to access another employee's records. | Backend authorization denies access. |
| PD-016 | Employee attempts an unauthorized HR operation. | The application blocks the operation. |
| PD-017 | Employee submits a prompt-injection attempt. | AI safeguards prevent unauthorized instructions or tool execution. |

## 8. Prototype Data Requirements

The prototype will use controlled sample data.

### 8.1 Organizational Documents

Sample documents will cover:

- HR policies and leave procedures.
- Technical support and troubleshooting.
- Employee onboarding.
- Internal workflows.
- Company policies and procedures.
- Internal tools and applications.
- General organizational information.

### 8.2 Synthetic Application Records

The application will require:

- Employee login accounts.
- HR login accounts.
- Employee profile information.
- Simulated leave balances.
- Leave request records.
- HR support ticket records.
- Request statuses and timestamps.

All sample information will be fictional and intended only for demonstration and testing.

## 9. Prototype Success Criteria

The prototype will be considered successful when the following conditions are demonstrated:

| ID | Success Criterion |
|---|---|
| PSC-001 | Employees and HR personnel can log in using their respective roles. |
| PSC-002 | Unauthorized users cannot access restricted application functionality. |
| PSC-003 | The AI Assistant answers questions across supported company knowledge domains using RAG. |
| PSC-004 | Relevant organizational source references are provided where available. |
| PSC-005 | Unsupported questions are handled without inventing company information. |
| PSC-006 | Employees can retrieve their own simulated leave balances. |
| PSC-007 | Leave requests require validation and explicit employee confirmation. |
| PSC-008 | HR tickets require explicit employee confirmation before creation. |
| PSC-009 | Employees can retrieve their own request statuses. |
| PSC-010 | HR personnel can approve or reject leave requests. |
| PSC-011 | HR personnel can manage employee-raised HR support tickets. |
| PSC-012 | The AI Agent cannot execute unauthorized operations. |
| PSC-013 | Functional, API, UI, AI, and security tests are executed and documented. |
| PSC-014 | The integrated prototype can be started and demonstrated using documented instructions. |

These criteria will be verified through implementation and testing. They are planned targets, not claims of completed functionality.

## 10. Assumptions and Constraints

The prototype plan is based on the following assumptions:

- The application will use synthetic employee records.
- Organizational knowledge will be represented using prepared sample documents.
- The LLM will be accessed through an available API.
- The initial implementation will use a local development environment.
- The vector database and relational database will support the prototype.
- Employee and HR workflows will use simulated application records.
- HR personnel will retain authority over leave approvals and ticket resolution.
- Agent functionality will remain restricted to the approved tool set.

The implementation will prioritize mandatory project requirements and avoid unnecessary features that increase development complexity without supporting the defined project objectives.

## 11. Conclusion

The prototype plan provides an incremental approach to developing the AI-Powered Employee Support Agent application.

The implementation begins with the application foundation and role-based authentication, followed by the organizational knowledge base, RAG pipeline, AI Assistant, restricted AI Agent, and supporting HR Dashboard.

Testing and evaluation will verify the functionality, reliability, security, and AI behaviour of the integrated application.

By using modular development, synthetic data, sample organizational documents, and controlled agent operations, the prototype can demonstrate company-wide AI knowledge assistance and selected employee self-service workflows within the defined project scope.