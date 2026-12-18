# 3. Stakeholder Analysis

## 3.1 Purpose

Stakeholder analysis identifies the individuals and groups who interact with, influence, or are affected by the AI-Powered Employee Support Agent.

It helps understand their responsibilities, expectations, interests, and involvement in the project so that the application addresses the needs of its intended users.

The analysis also establishes the distinction between employees who use the AI Assistant for company-wide information and self-service operations, and HR personnel who use the supporting HR Dashboard to manage leave requests and HR-related tickets.

## 3.2 Identified Stakeholders

The following stakeholders have been identified for the project:

| Stakeholder | Type | Role in the Project |
|---|---|---|
| Employees | Primary User | Use the AI Assistant to obtain information across company knowledge domains, including HR, technical support, onboarding, internal workflows, company policies, tools, and organizational procedures. They can also submit leave requests and raise HR support tickets. |
| HR Personnel | Supporting Operational Stakeholder | Review and approve or reject leave requests, manage employee-raised HR tickets, and provide resolutions through the HR Dashboard. |
| Project Developer | Project Team | Analyse requirements, design and develop the application, integrate AI capabilities, and implement testing and deployment. |
| Academic Mentor / Evaluator | External Stakeholder | Provide project guidance, review deliverables, and evaluate the completed capstone. |

## 3.3 Stakeholder Roles and Expectations

### 3.3.1 Employees

**Description:**

Employees are the primary users of the application. They interact with the AI Assistant to obtain information from different company knowledge sources and receive assistance with selected employee operations.

The AI Assistant serves as their centralized interface for accessing organizational knowledge without manually searching through multiple documents or communication channels.

**Responsibilities and Interactions:**

- Log in using employee credentials.
- Ask questions about company-related information across supported knowledge domains.
- Obtain information about HR policies, technical documentation, employee onboarding, internal workflows, company procedures, tools, and applications.
- Review AI-generated answers and their source references.
- Receive guidance when relevant information is unavailable.
- Check their leave balances.
- Submit leave requests after reviewing and confirming the details.
- Raise HR support tickets when an issue requires human assistance.
- Track the status of their submitted leave requests and tickets.

**Needs and Expectations:**

- Centralized access to company-related information.
- Quick retrieval of accurate information from organizational documents.
- Clear answers supported by relevant source references.
- Simple conversational interaction with the AI Assistant.
- Reliable guidance across different company knowledge domains.
- Simple leave request submission and tracking.
- Transparency about HR request and ticket statuses.
- Protection of personal and employee information.
- Access to human assistance when AI support is insufficient.

**Expected Benefits:**

- Reduced dependency on manually searching multiple information sources.
- Easier access to organizational knowledge.
- Faster resolution of routine information-related queries.
- Simplified leave request submission and tracking.
- Better visibility into the progress of employee requests.
- A centralized employee support experience.

### 3.3.2 HR Personnel

**Description:**

HR Personnel are supporting operational users responsible for handling employee requests that require human review or intervention.

They use the supporting HR Dashboard rather than the employee-facing AI Assistant interface.

Their responsibilities are limited to HR-related operations, including leave request decisions and employee-raised HR support ticket management.

**Responsibilities and Interactions:**

- Log in using authorized HR credentials.
- Access the HR Dashboard.
- View submitted leave requests.
- Review leave request details.
- Approve or reject leave applications.
- View HR support tickets raised by employees.
- Review ticket descriptions and relevant details.
- Update ticket statuses.
- Add comments and resolution details.
- Monitor pending and completed requests.

**Needs and Expectations:**

- A centralized view of employee leave requests and HR tickets.
- Complete and understandable request information.
- Simple leave approval and rejection workflows.
- Efficient ticket management.
- Accurate status updates.
- Appropriate access controls for employee information.
- Human control over HR decisions.

**Expected Benefits:**

- Reduced effort in collecting employee request details.
- Better organization of pending leave requests and HR issues.
- Improved visibility into request handling.
- More efficient management of routine HR operations.
- Reduced repetitive communication with employees.

### 3.3.3 Project Developer

**Description:**

The project developer is responsible for analysing, designing, implementing, integrating, and testing the application.

The developer ensures that the business requirements are translated into a functional solution combining company-wide knowledge retrieval, controlled agent operations, employee self-service, and HR management capabilities.

**Responsibilities and Interactions:**

- Gather and document project requirements.
- Analyse stakeholder needs and define application workflows.
- Design the employee interface and supporting HR Dashboard.
- Develop the frontend and backend.
- Prepare sample organizational documents across different knowledge domains.
- Implement RAG-based company document retrieval.
- Integrate the language model and controlled AI Agent tools.
- Implement role-based access and backend authorization.
- Develop QA automation and AI evaluation tests.
- Configure CI and Docker deployment.
- Prepare project documentation and demonstration evidence.

**Needs and Expectations:**

- Clearly defined functional and non-functional requirements.
- Accessible development tools and AI services.
- Well-organized sample organizational documents and synthetic data.
- Clearly defined agent permissions and business rules.
- Testable workflows and measurable success criteria.
- A manageable implementation scope.
- Reliable development and testing environments.

**Expected Benefits:**

- Successful integration of BA, QA, and AIML competencies.
- A demonstrable end-to-end application.
- Practical experience with RAG, agent integration, and AI-enabled application development.
- Experience in requirements analysis, automation, evaluation, and deployment.

### 3.3.4 Academic Mentor / Evaluator

**Description:**

The academic mentor or evaluator provides guidance and assesses the project against the capstone requirements.

The evaluator reviews whether the project demonstrates the integration of Business Analysis, Quality Assurance, and AI/ML competencies through a functional application.

**Responsibilities and Interactions:**

- Review the project scope and objectives.
- Provide feedback on requirements and implementation.
- Evaluate the integration of BA, QA, and AIML concepts.
- Review company knowledge retrieval and agent functionality.
- Review testing, documentation, and demonstration evidence.
- Assess the project's functionality and overall quality.

**Needs and Expectations:**

- Clear problem definition and project objectives.
- Traceable requirements and documented workflows.
- Demonstrable company-wide AI knowledge assistance.
- Evidence of RAG and controlled agent functionality.
- Evidence of automated testing and AI evaluation.
- Proper documentation of limitations, risks, and AI usage.
- A functional and explainable prototype.

**Expected Benefits:**

- Clear evidence of the student's practical competencies.
- A project that demonstrates the required course learning outcomes.
- An integrated application with measurable functionality and testing evidence.

## 3.4 Stakeholder Interest and Influence

The following table summarizes stakeholder interest and influence.

| Stakeholder | Interest | Influence | Engagement Approach |
|---|---|---|---|
| Employees | High | High | Understand their information needs and validate company knowledge assistance and employee-facing workflows. |
| HR Personnel | High | High | Validate leave approval, ticket management, and resolution workflows. |
| Project Developer | High | High | Coordinate requirements, architecture, development, integration, and testing. |
| Academic Mentor / Evaluator | High | High | Share project progress, incorporate feedback, and demonstrate deliverables. |

## 3.5 Stakeholder Communication Plan

| Stakeholder | Information to Communicate | Communication Method | Frequency |
|---|---|---|---|
| Employees | Application features, supported knowledge domains, AI responses, and request statuses | Application interface and demonstration feedback | During prototype validation |
| HR Personnel | Leave requests, ticket details, and status updates | HR Dashboard | Whenever requests require attention |
| Project Developer | Requirements, implementation progress, issues, and test results | Project documentation and development tracking | Throughout development |
| Academic Mentor / Evaluator | Project scope, progress, implementation results, and final demonstration | Project reviews and presentation | At defined review milestones |

## 3.6 Stakeholder Summary

Employees are the primary users of the AI-Powered Employee Support Agent, with the AI Assistant serving as their centralized interaction point for company-wide information and selected self-service operations.

The AI Assistant provides access to information across supported organizational knowledge domains, including HR, technical support, onboarding, internal workflows, policies, tools, and other company-related documentation.

HR Personnel are supporting operational users who handle leave approvals and employee-raised HR support tickets through the HR Dashboard. They retain responsibility for leave decisions and HR issue resolution.

The project developer is responsible for delivering the integrated solution, while the academic mentor or evaluator provides guidance and assesses the project outcomes.

The application will be designed around these stakeholder responsibilities to ensure that AI improves access to organizational knowledge and assists with selected employee operations without replacing human decision-making in HR processes.