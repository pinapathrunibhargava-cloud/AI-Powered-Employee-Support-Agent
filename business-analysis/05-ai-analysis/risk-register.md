# Risk Register

## 1. Introduction

This document identifies, assesses, and defines mitigation strategies for potential risks associated with the development and implementation of the **AI-Powered Employee Support Agent** application.

The application combines an AI Assistant, Retrieval-Augmented Generation (RAG), a controlled AI Agent, and a supporting HR Dashboard.

The AI Assistant provides company-wide knowledge assistance using organizational documents covering HR, technical support, onboarding, internal workflows, company policies, tools and applications, and other company-related information.

The AI Agent supports selected employee operations, including checking leave balances, submitting leave requests, creating HR support tickets, and retrieving request statuses.

The purpose of this risk register is to identify potential issues early, assess their impact, and define appropriate preventive and corrective measures to support reliable implementation.

## 2. Risk Assessment Methodology

Each identified risk is evaluated based on two factors:

- **Likelihood:** The probability that the risk may occur.
- **Impact:** The potential effect of the risk on the application, users, security, or project delivery.

### 2.1 Likelihood Levels

| Level | Rating | Description |
|---|---|---|
| 1 | Low | Unlikely to occur during the prototype implementation. |
| 2 | Medium | May occur under certain conditions. |
| 3 | High | Likely to occur without appropriate controls. |

### 2.2 Impact Levels

| Level | Rating | Description |
|---|---|---|
| 1 | Low | Limited effect on functionality or user experience. |
| 2 | Medium | May affect specific features or require additional development effort. |
| 3 | High | May affect security, critical functionality, data integrity, or project delivery. |

### 2.3 Risk Priority

Risk priority is calculated using:

**Risk Score = Likelihood × Impact**

| Score | Priority | Required Action |
|---|---|---|
| 1–2 | Low | Monitor and apply basic controls. |
| 3–4 | Medium | Define mitigation measures and verify them during testing. |
| 6–9 | High | Prioritize mitigation and perform appropriate validation before release. |

## 3. Risk Register

### 3.1 Technical and Integration Risks

| Risk ID | Risk Description | Likelihood | Impact | Score | Priority |
|---|---|---:|---:|---:|---|
| R-001 | Integration issues between frontend, backend, database, and AI components may affect application functionality. | 2 | 3 | 6 | High |
| R-002 | Dependency or package compatibility issues may interrupt development or execution. | 2 | 2 | 4 | Medium |
| R-003 | Backend API failures may prevent employees from accessing application functionality. | 2 | 3 | 6 | High |
| R-004 | Database errors may cause incorrect or incomplete employee request records. | 2 | 3 | 6 | High |
| R-005 | Incorrect configuration of application services or environment variables may prevent successful execution. | 2 | 2 | 4 | Medium |

### 3.2 AI and RAG Risks

| Risk ID | Risk Description | Likelihood | Impact | Score | Priority |
|---|---|---:|---:|---:|---|
| R-006 | The AI Assistant may generate inaccurate or unsupported answers. | 3 | 3 | 9 | High |
| R-007 | Relevant organizational documents may not be retrieved for an employee's question. | 2 | 3 | 6 | High |
| R-008 | Incomplete, outdated, or inconsistent organizational documents may produce incorrect answers. | 2 | 3 | 6 | High |
| R-009 | The LLM may generate responses that are not sufficiently grounded in retrieved document content. | 2 | 3 | 6 | High |
| R-010 | The AI Assistant may fail to provide useful answers when information is unavailable in the knowledge base. | 2 | 2 | 4 | Medium |
| R-011 | Prompt-injection attempts may influence the AI Assistant or attempt to bypass its instructions. | 2 | 3 | 6 | High |
| R-012 | Malicious instructions embedded in retrieved documents may influence model behaviour. | 2 | 3 | 6 | High |
| R-013 | LLM API rate limits, service interruptions, or model availability changes may affect AI functionality. | 2 | 2 | 4 | Medium |
| R-014 | Large documents or unsuitable chunking strategies may reduce retrieval relevance and response quality. | 2 | 2 | 4 | Medium |

### 3.3 AI Agent and Tool Execution Risks

| Risk ID | Risk Description | Likelihood | Impact | Score | Priority |
|---|---|---:|---:|---:|---|
| R-015 | The agent may select an incorrect tool for an employee request. | 2 | 3 | 6 | High |
| R-016 | Incorrect or incomplete parameters may be supplied to backend tools. | 2 | 3 | 6 | High |
| R-017 | A leave request or HR ticket may be submitted without explicit employee confirmation. | 2 | 3 | 6 | High |
| R-018 | The agent may attempt to execute operations outside its authorized tool permissions. | 2 | 3 | 6 | High |
| R-019 | Duplicate leave requests or HR tickets may be created because of repeated submissions or uncertain responses. | 2 | 2 | 4 | Medium |
| R-020 | The agent may incorrectly communicate that an operation succeeded when the backend operation failed. | 2 | 3 | 6 | High |
| R-021 | The agent may attempt to perform HR decisions such as approving leave or resolving tickets. | 1 | 3 | 3 | Medium |

### 3.4 Security and Privacy Risks

| Risk ID | Risk Description | Likelihood | Impact | Score | Priority |
|---|---|---:|---:|---:|---|
| R-022 | Employees may attempt to access another employee's private information. | 2 | 3 | 6 | High |
| R-023 | Incorrect role-based access controls may allow employees to access HR Dashboard functionality. | 2 | 3 | 6 | High |
| R-024 | Sensitive application information may be exposed through API responses or AI-generated messages. | 2 | 3 | 6 | High |
| R-025 | Weak authentication or session handling may allow unauthorized application access. | 2 | 3 | 6 | High |
| R-026 | The backend may rely too heavily on LLM decisions instead of independently enforcing authorization and business rules. | 2 | 3 | 6 | High |
| R-027 | Retrieved documents may contain confidential information that should not be accessible to every employee. | 2 | 3 | 6 | High |

### 3.5 Operational and Business Workflow Risks

| Risk ID | Risk Description | Likelihood | Impact | Score | Priority |
|---|---|---:|---:|---:|---|
| R-028 | Incorrect leave validation may allow requests that violate applicable business rules. | 2 | 3 | 6 | High |
| R-029 | Incorrect leave balances or request statuses may be displayed to employees. | 2 | 3 | 6 | High |
| R-030 | HR personnel may not receive or correctly update submitted leave requests or support tickets. | 2 | 2 | 4 | Medium |
| R-031 | Employees may misunderstand AI-generated information or the status of their requests. | 2 | 2 | 4 | Medium |
| R-032 | The boundary between AI Agent responsibilities and HR decision-making may not be enforced correctly. | 1 | 3 | 3 | Medium |

### 3.6 Testing and Project Delivery Risks

| Risk ID | Risk Description | Likelihood | Impact | Score | Priority |
|---|---|---:|---:|---:|---|
| R-033 | Insufficient testing may allow functional defects to remain undetected. | 2 | 3 | 6 | High |
| R-034 | Inadequate AI evaluation datasets may produce an inaccurate assessment of RAG and agent quality. | 2 | 2 | 4 | Medium |
| R-035 | Limited development time may affect the completion of mandatory project features. | 2 | 3 | 6 | High |
| R-036 | Incomplete documentation may make the application difficult to understand, test, or demonstrate. | 2 | 2 | 4 | Medium |
| R-037 | Differences between local development environments may affect application execution and demonstration. | 2 | 2 | 4 | Medium |

## 4. Risk Mitigation and Contingency Plan

The following measures will be used to reduce the identified risks.

| Risk ID | Mitigation Strategy | Contingency / Corrective Action |
|---|---|---|
| R-001 | Define clear API contracts and integrate components incrementally. | Isolate the failing component and test its interface independently. |
| R-002 | Use compatible, documented package versions and maintain dependency files. | Pin compatible versions or replace problematic dependencies. |
| R-003 | Implement API validation, controlled error responses, and backend logging. | Display an appropriate error and allow safe retry. |
| R-004 | Apply database constraints, validation, and transaction handling. | Restore or correct affected records using controlled application operations. |
| R-005 | Maintain documented configuration requirements and validate required settings without exposing secrets. | Correct configuration and restart the affected service. |
| R-006 | Ground responses in retrieved organizational documents and evaluate answer quality. | Communicate uncertainty or indicate that verified information is unavailable. |
| R-007 | Improve document preprocessing, chunking, embeddings, and retrieval settings. | Review source documents and provide a controlled fallback response. |
| R-008 | Maintain clear, consistent, and reviewed sample organizational documents. | Correct or replace inaccurate documents and reprocess the knowledge base. |
| R-009 | Include retrieved context in generation and evaluate faithfulness. | Refine prompts and retrieval configuration; avoid unsupported answers. |
| R-010 | Implement an explicit fallback when relevant information cannot be retrieved. | Direct the employee toward the appropriate human support channel. |
| R-011 | Apply instruction hierarchy, input safeguards, and restricted tool permissions. | Reject suspicious requests and verify that no unauthorized operation occurred. |
| R-012 | Treat retrieved documents as untrusted reference content and enforce security controls outside the model. | Exclude the affected document and repeat security testing. |
| R-013 | Handle API errors, timeouts, and rate limits with controlled responses. | Retry safely where appropriate or temporarily disable AI-dependent functionality. |
| R-014 | Apply suitable chunk sizes, overlap, metadata, and retrieval evaluation. | Reprocess affected documents and adjust retrieval configuration. |
| R-015 | Define tool-selection rules and test expected tool behaviour. | Reject invalid tool selections and request clarification when necessary. |
| R-016 | Validate tool parameters at both the agent and backend levels. | Return validation errors and request corrected information. |
| R-017 | Require explicit employee confirmation before every write operation. | Reject the operation if confirmation is missing or ambiguous. |
| R-018 | Maintain a restricted tool allow-list and enforce backend authorization. | Block the unauthorized operation and record the security event. |
| R-019 | Add duplicate checks and safe handling of uncertain operation outcomes. | Verify existing records before allowing another submission. |
| R-020 | Use backend execution results as the source of truth for operation status. | Correct the response and verify the actual application record. |
| R-021 | Keep leave approval and ticket resolution exclusively under authorized HR control. | Block the attempted operation and verify HR permissions. |
| R-022 | Enforce authenticated employee identity and record-level access checks. | Deny access and investigate the unauthorized request. |
| R-023 | Apply role-based access control to frontend routes and backend endpoints. | Revoke unauthorized access and correct role enforcement. |
| R-024 | Limit sensitive information in API responses, logs, and AI context. | Remove exposed information where possible and correct the affected response or endpoint. |
| R-025 | Implement secure authentication, password handling, and session validation. | Invalidate affected sessions and correct authentication controls. |
| R-026 | Enforce permissions and business rules independently in backend services. | Disable affected tool execution until backend enforcement is verified. |
| R-027 | Review document access requirements and apply suitable metadata-based filtering where needed. | Restrict or remove the affected document from employee retrieval. |
| R-028 | Centralize leave validation in backend business logic. | Reject invalid requests and correct the validation rules. |
| R-029 | Use consistent database records and verify returned values. | Correct affected records and retest status retrieval. |
| R-030 | Test HR Dashboard workflows and verify request updates. | Provide an authorized manual review and correct the workflow. |
| R-031 | Use clear responses, request identifiers, and understandable status descriptions. | Provide clarification and display the actual application status. |
| R-032 | Define clear responsibilities in the agent charter and enforce them through backend permissions. | Disable unauthorized capabilities and retest the human approval workflow. |
| R-033 | Prepare functional, API, UI, integration, and regression tests. | Prioritize critical defects and repeat affected tests. |
| R-034 | Prepare representative questions and expected answers across supported knowledge domains. | Expand the evaluation dataset and repeat AI evaluation. |
| R-035 | Prioritize mandatory requirements and implement features incrementally. | Defer non-essential enhancements and complete core workflows first. |
| R-036 | Maintain updated BA, technical, testing, and deployment documentation. | Complete missing documentation before final submission. |
| R-037 | Document dependencies, configuration, setup, and execution commands. | Recreate the environment using the documented setup process. |

## 5. High-Priority Risk Focus

The following risks require particular attention because they can directly affect application reliability, security, or employee trust.

| Risk ID | Priority Area | Reason for Attention |
|---|---|---|
| R-006 | AI Answer Accuracy | Incorrect company information may mislead employees. |
| R-007 | RAG Retrieval | Missing relevant information may reduce the usefulness of the AI Assistant. |
| R-011 | Prompt Injection | Malicious instructions may attempt to bypass AI restrictions. |
| R-017 | Employee Confirmation | Unconfirmed submissions may create unwanted employee requests. |
| R-018 | Agent Tool Restrictions | Unauthorized operations may affect application data and permissions. |
| R-022 | Employee Data Privacy | Unauthorized access may expose private employee information. |
| R-023 | Role-Based Access | Incorrect permissions may expose HR-only functionality. |
| R-026 | Backend Authorization | Application security must not depend solely on LLM behaviour. |
| R-033 | Testing Coverage | Insufficient testing may allow critical defects to reach the final demonstration. |
| R-035 | Project Delivery | Limited time may affect completion of mandatory project requirements. |

## 6. Risk Monitoring and Review

Risks will be reviewed throughout the project lifecycle.

The following activities will be used to monitor and manage risks:

1. Review identified risks during application design and implementation.
2. Verify that mitigation controls are included in the relevant requirements and business rules.
3. Include high-priority risks in functional, security, integration, and AI testing.
4. Reassess risks when application workflows or technical components change.
5. Record newly identified risks during development and testing.
6. Verify that corrective actions address the identified issues before the final demonstration.

Risk scores represent initial planning estimates and may be updated based on implementation and testing results.

## 7. Conclusion

The AI-Powered Employee Support Agent application involves risks associated with AI-generated responses, organizational knowledge retrieval, agent tool execution, application security, data integrity, and project delivery.

These risks can be managed through grounded RAG responses, restricted agent permissions, explicit employee confirmation, backend validation, role-based access control, and systematic testing.

Particular attention will be given to preventing unauthorized employee data access, avoiding unsupported AI responses, protecting agent tool execution, and maintaining human control over HR decisions.

This risk register provides a basis for identifying, monitoring, and mitigating potential issues throughout the development and evaluation of the prototype.