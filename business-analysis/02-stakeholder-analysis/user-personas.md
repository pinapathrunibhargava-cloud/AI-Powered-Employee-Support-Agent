# 4. User Personas

## 4.1 Purpose

User personas represent the typical users of the AI-Powered Employee Support Agent. They help identify user goals, expectations, challenges and application requirements.

The project focuses on two primary user personas:

1. Employee – Primary user of the AI Assistant.
2. HR Representative – User of the supporting HR Dashboard.

These personas are fictional and are created for requirements analysis and prototype development.

## 4.2 Persona 1: Employee

### Profile

| Attribute | Details |
|---|---|
| Persona Name | Arun Kumar |
| Role | Software Engineer |
| Department | Engineering |
| Experience | 2 Years |
| User Type | Primary User |
| Application Access | Employee Portal and AI Assistant |
| Technical Comfort | متوسط / Comfortable with web applications |

### Background

Arun is a software engineer working in a fictional organization. He frequently needs information about company HR policies, leave eligibility, attendance rules and other employee-related procedures.

He currently depends on HR personnel or manually searches through company documents to find relevant information. He also needs a convenient way to submit leave applications and report HR-related issues.

### Goals and Needs

- Get quick answers to HR-related questions.
- Understand company leave policies and procedures.
- Check available leave balance.
- Submit leave requests without unnecessary manual communication.
- Raise HR support tickets when an issue cannot be resolved through the AI Assistant.
- Track the status of submitted requests and tickets.
- Receive answers supported by relevant HR documents.

### Pain Points

- Difficulty locating relevant information in multiple HR documents.
- Repeatedly contacting HR for common questions.
- Uncertainty about leave eligibility and application procedures.
- Manual follow-ups to check request status.
- Lack of visibility into the progress of reported issues.

### Expected Application Interaction

1. Logs in using employee credentials.
2. Opens the AI Assistant.
3. Asks HR-related questions and receives answers with source references.
4. Requests leave assistance and checks the available leave balance.
5. Confirms and submits a leave application.
6. Raises an HR support ticket when human assistance is required.
7. Tracks the status of submitted requests through the employee interface.

### Success Expectations

Arun should be able to find relevant HR information, submit employee requests and track their progress through a simple, centralized interface.

## 4.3 Persona 2: HR Representative

### Profile

| Attribute | Details |
|---|---|
| Persona Name | Priya Sharma |
| Role | HR Executive |
| Department | Human Resources |
| Experience | 4 Years |
| User Type | Primary Operational Stakeholder |
| Application Access | HR Dashboard |
| Technical Comfort | Comfortable with business applications |

### Background

Priya is an HR Executive responsible for reviewing employee leave applications and handling employee-related HR issues.

She receives requests from employees and needs to review their details, make leave decisions and provide updates on reported issues. Managing these requests through separate communications can make it difficult to track pending work.

### Goals and Needs

- View all submitted leave requests in one place.
- Review employee leave request details.
- Approve or reject leave applications.
- Access employee-raised HR support tickets.
- Update ticket statuses.
- Add comments and resolution details.
- Monitor pending and completed requests.
- Maintain human control over HR decisions.

### Pain Points

- Repetitive employee queries about HR procedures.
- Difficulty organizing multiple leave requests.
- Manual follow-ups regarding unresolved employee issues.
- Limited visibility into pending and completed requests.
- Time spent collecting missing information from employees.

### Expected Application Interaction

1. Logs in using HR credentials.
2. Opens the HR Dashboard.
3. Reviews pending leave applications.
4. Approves or rejects leave requests based on the available information.
5. Views HR support tickets raised by employees.
6. Updates ticket statuses and adds resolution comments.
7. Ensures employees can view the latest request and ticket statuses.

### Success Expectations

Priya should be able to manage employee leave requests and HR support tickets efficiently through a centralized dashboard while retaining control over approvals and resolutions.

## 4.4 Persona Comparison

| Aspect | Employee – Arun Kumar | HR Representative – Priya Sharma |
|---|---|---|
| Primary Goal | Obtain HR assistance and manage personal requests | Manage employee requests and HR operations |
| Main Interface | AI Assistant | HR Dashboard |
| Information Access | HR policy answers and personal request details | Submitted leave requests and HR support tickets |
| Leave Operations | Check balance and submit requests | Approve or reject requests |
| Ticket Operations | Raise and track tickets | Review, update and resolve tickets |
| AI Interaction | Direct interaction with AI Assistant | No general-purpose chatbot requirement |
| Human Involvement | Confirms requests before submission | Makes approval and resolution decisions |

## 4.5 Key User Experience Requirements

Based on the identified personas, the application should satisfy the following user experience requirements:

1. **Simple Access:** Employees and HR personnel must have separate role-based access.
2. **Conversational Assistance:** Employees should interact with the AI Assistant using natural-language questions.
3. **Reliable Information:** AI-generated HR answers should be grounded in retrieved HR documents and include source references.
4. **Request Confirmation:** Employees must review and confirm leave applications and HR ticket submissions before they are created.
5. **Request Visibility:** Employees should be able to track their submitted leave requests and tickets.
6. **Human Control:** HR personnel must retain responsibility for approving or rejecting leave requests and resolving HR-related issues.
7. **Clear Status Updates:** Changes made through the HR Dashboard should be reflected in the employee interface.

## 4.6 Summary

The two personas establish the main user expectations for the AI-Powered Employee Support Agent.

The employee persona emphasizes conversational HR assistance, document-based answers and self-service request management. The HR persona emphasizes centralized request handling, leave approvals and issue resolution.

These personas will guide the functional requirements, user stories, acceptance criteria and prototype design.