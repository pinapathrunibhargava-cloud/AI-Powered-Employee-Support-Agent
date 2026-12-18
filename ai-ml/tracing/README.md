# Tracing and Observability

- **No External Tracing Platform**: The application does **not** use LangSmith, Langfuse, Phoenix, OpenTelemetry, or distributed token-level LLM tracing dashboards.
- **Actual Observability Mechanisms**:
  - **Application Logging & Error Mapping**: Standard FastAPI/Python logging and structured HTTP error handling (`GroqConfigurationError`, `GroqUpstreamError`, `ToolArgumentError`, `UnauthorizedToolError`).
  - **MySQL Conversation Persistence**: `assistant_conversations` and `assistant_messages` (`0005_assistant_conversations`) persist prompts, responses, `response_type`, `retrieval_status`, `is_fallback_notice`, `used_knowledge_base`, `citations`, `toolExecution`, and `confirmationDraft` metadata.
  - **Pending Action Audit Trail**: `pending_agent_actions` records `tool_name`, `action_type`, `status`, `expires_at`, `confirmed_at`, `execution_result_ref`, and `error_message`.
  - **QA Telemetry**: Automated JUnit XML / JSON latency benchmarks stored under `qa-automation/test-results/`.

See [Agent Design](../agent/agent-design.md) and [RAG Design](../rag/rag-design.md) for implementation details.
