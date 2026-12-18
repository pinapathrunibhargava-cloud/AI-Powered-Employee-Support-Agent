# 8. Non-Functional Requirements

## 8.1 Purpose

This document defines the non-functional requirements (NFRs) of the AI-Powered Employee Support Agent.

These requirements describe the quality attributes, operational constraints and performance expectations of the application. They ensure that the system is secure, reliable, maintainable and suitable for academic demonstration and pilot-level evaluation.

## 8.2 Security Requirements

| Requirement ID | Non-Functional Requirement | Priority |
|---|---|---|
| NFR-001 | The system shall require authentication before granting access to protected application features. | Critical |
| NFR-002 | The system shall enforce role-based access control for Employee and HR accounts. | Critical |
| NFR-003 | Backend APIs shall independently validate user permissions rather than relying only on frontend restrictions. | Critical |
| NFR-004 | Employees shall only be able to access their own leave requests, leave balances and support tickets. | Critical |
| NFR-005 | HR-only operations, including leave approval and ticket management, shall require HR authorization. | Critical |
| NFR-006 | The AI Agent shall execute only explicitly authorized tools. | Critical |
| NFR-007 | The system shall prevent untrusted user input and retrieved document content from overriding application security rules. | Critical |
| NFR-008 | The system shall validate API inputs and reject invalid or unauthorized requests. | High |
| NFR-009 | Passwords and sensitive configuration values shall not be stored in plaintext or committed to the source repository. | Critical |
| NFR-010 | The system shall return controlled error messages without exposing internal implementation details or sensitive information. | High |

## 8.3 Performance Requirements

| Requirement ID | Non-Functional Requirement | Priority |
|---|---|---|
| NFR-011 | Normal application pages and dashboard views should load within 3 seconds under the defined local test conditions. | Medium |
| NFR-012 | Common backend API operations should respond within 2 seconds under normal local test conditions, excluding external AI model calls. | High |
| NFR-013 | RAG retrieval should complete within 2 seconds for the configured prototype knowledge base under normal local test conditions. | Medium |
| NFR-014 | AI-generated responses should complete within 15 seconds under normal conditions when the configured model service is available. | Medium |
| NFR-015 | The application should provide a loading indicator while processing longer AI requests. | Medium |
| NFR-016 | The application should handle repeated requests without creating duplicate leave applications or support tickets unintentionally. | High |

*Performance targets are prototype benchmarks. Actual measurements will depend on the local environment, model availability, network conditions and dataset size.*

## 8.4 Reliability and Availability Requirements

| Requirement ID | Non-Functional Requirement | Priority |
|---|---|---|
| NFR-017 | The application shall handle unavailable AI model services without crashing the entire application. | High |
| NFR-018 | The system shall provide meaningful fallback messages when AI generation or document retrieval fails. | High |
| NFR-019 | Failed operations shall not be reported as successful. | Critical |
| NFR-020 | The system shall preserve successfully submitted leave requests and support tickets in the application database. | High |
| NFR-021 | The application shall implement appropriate request timeouts for external AI service calls. | High |
| NFR-022 | The application shall handle temporary service failures through controlled retries or fallback responses where appropriate. | High |
| NFR-023 | The system shall prevent unauthorized or invalid operations from modifying application data. | Critical |

## 8.5 AI Quality and Accuracy Requirements

| Requirement ID | Non-Functional Requirement | Priority |
|---|---|---|
| NFR-024 | The AI Assistant should generate company-specific answers using relevant information retrieved from the configured organizational knowledge base. | Critical |
| NFR-025 | Document-based answers should include source references that allow users to identify the supporting organizational content. | High |
| NFR-026 | The AI Assistant should avoid generating unsupported company policies, procedures or technical information when relevant information is unavailable. | Critical |
| NFR-027 | The RAG pipeline shall be evaluated using a prepared dataset containing representative questions across the supported company knowledge domains. | High |
| NFR-028 | The AI Agent shall be evaluated for tool-selection accuracy and argument correctness. | High |
| NFR-029 | AI evaluation results shall be recorded with measurable metrics and documented thresholds. | High |
| NFR-030 | The system shall maintain human control over business decisions, including leave approvals and HR ticket resolution, regardless of AI-generated recommendations. | Critical |
| NFR-031 | The AI Assistant shall communicate uncertainty or operational limitations when it cannot reliably answer a question or complete a request. | High |

## 8.6 Usability Requirements

| Requirement ID | Non-Functional Requirement | Priority |
|---|---|---|
| NFR-032 | The application shall provide a simple and understandable user interface for employees and HR personnel. | High |
| NFR-033 | The AI Assistant shall support natural-language questions rather than requiring predefined commands for every interaction. | High |
| NFR-034 | The application shall provide clear feedback for successful operations, validation errors and failed requests. | High |
| NFR-035 | Employees shall be able to understand the status of their leave requests and HR support tickets. | High |
| NFR-036 | The HR Dashboard shall organize pending requests and tickets so HR personnel can identify items requiring attention. | Medium |
| NFR-037 | The interface shall provide consistent navigation and visual elements across application pages. | Medium |
| NFR-038 | Important actions, especially leave submission and ticket creation, shall require clear user confirmation. | Critical |

## 8.7 Privacy and Data Protection Requirements

| Requirement ID | Non-Functional Requirement | Priority |
|---|---|---|
| NFR-039 | The prototype shall use synthetic employee records and sample organizational documents. | Critical |
| NFR-040 | The application shall restrict access to employee-specific information according to authenticated user permissions. | Critical |
| NFR-041 | The system shall avoid including unnecessary personal information in AI model requests. | High |
| NFR-042 | Application logs shall not expose passwords, API keys or unnecessary sensitive employee information. | Critical |
| NFR-043 | AI prompts and responses shall not expose information belonging to other employees. | Critical |
| NFR-044 | The project repository shall exclude environment files containing secrets and credentials. | Critical |

## 8.8 Maintainability and Scalability Requirements

| Requirement ID | Non-Functional Requirement | Priority |
|---|---|---|
| NFR-045 | The application shall use a modular structure separating frontend, backend, RAG, AI Agent and data components. | High |
| NFR-046 | The system shall maintain a clear separation between AI-generated responses and backend business logic. | Critical |
| NFR-047 | The RAG pipeline and AI Agent tools shall be maintainable independently of the frontend. | Medium |
| NFR-048 | The application shall use consistent naming conventions and organized source code. | Medium |
| NFR-049 | Important application components and setup procedures shall be documented. | High |
| NFR-050 | The application architecture should allow additional organizational knowledge documents and supported knowledge domains to be added without redesigning the entire system. | Medium |

## 8.9 Deployment and Portability Requirements

| Requirement ID | Non-Functional Requirement | Priority |
|---|---|---|
| NFR-051 | The application shall support containerized deployment using Docker. | High |
| NFR-052 | Application configuration shall be managed through environment variables or appropriate configuration files. | High |
| NFR-053 | The project shall include instructions for installing dependencies and starting the application. | High |
| NFR-054 | The application shall be runnable in the documented development environment. | High |
| NFR-055 | The project shall include a configured CI pipeline for executing relevant automated tests. | High |
| NFR-056 | The application shall provide appropriate health or status checks for its critical services. | Medium |

## 8.10 Monitoring and Evaluation Requirements

| Requirement ID | Non-Functional Requirement | Priority |
|---|---|---|
| NFR-057 | The system shall record relevant application errors for troubleshooting. | High |
| NFR-058 | The project shall measure AI response latency during evaluation. | Medium |
| NFR-059 | The project shall estimate AI model usage and associated costs during evaluation. | Medium |
| NFR-060 | The project shall maintain structured results for RAG, Agent and security evaluations. | High |
| NFR-061 | The project shall generate automated test reports for reviewing application quality. | High |
| NFR-062 | Important agent-initiated operations shall have sufficient records for testing and traceability. | High |

## 8.11 NFR Priority Summary

The following table summarizes the quality attributes and their importance.

| Quality Attribute | Priority | Main Focus |
|---|---|---|
| Security | Critical | Authentication, authorization and safe tool execution |
| Privacy | Critical | Protection of employee information and secrets |
| AI Quality | Critical | Grounded company-wide answers and controlled agent behaviour |
| Reliability | High | Failure handling and correct operation results |
| Performance | High | Acceptable response times |
| Usability | High | Simple employee and HR workflows |
| Maintainability | High | Modular and understandable code |
| Deployment | High | Docker setup and reproducible execution |
| Monitoring | Medium | Latency, cost, errors and evaluation results |

## 8.12 Overall Acceptance Definition

The application will satisfy its non-functional objectives when:

1. Authentication and role-based access restrictions operate correctly.
2. Employees cannot access other employees' private requests or HR-only operations.
3. AI Agent tools cannot execute unauthorized actions.
4. The application handles AI service failures and invalid requests safely.
5. AI responses across supported company knowledge domains are evaluated for relevance, grounding and source references.
6. Performance measurements are recorded against the proposed prototype targets.
7. The application provides understandable interfaces and feedback.
8. Secrets and real employee data are excluded from the demonstration repository.
9. The application can be started using the documented Docker setup.
10. Relevant logs, test reports and evaluation results are available for review.

Actual performance and AI quality results will be measured during implementation and testing.

## 8.13 Summary

These non-functional requirements establish the expected quality, security and operational standards of the AI-Powered Employee Support Agent.

Security, privacy and controlled AI operations are critical because the application handles employee-specific requests and uses AI to initiate selected operations.

AI quality requirements ensure that the Assistant provides grounded answers across supported company knowledge domains, while maintaining clear boundaries around its authorized operations.

Performance, reliability, usability, maintainability and deployment requirements ensure that the prototype can be tested, demonstrated and evaluated effectively.

These requirements will guide architecture decisions, implementation, QA automation, AI evaluation and final release readiness.