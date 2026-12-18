# Evaluation Datasets (Canonical References)

Canonical evaluation datasets are maintained under `qa-automation/test-data/` and are referenced here without duplication:

| Dataset | Scenarios / Questions | Purpose |
|---|---:|---|
| [`rag-evaluation-dataset.jsonl`](../../../qa-automation/test-data/rag-evaluation-dataset.jsonl) | `24` | `20` answerable multi-domain policy/onboarding/IT/workflow questions + `4` unanswerable/ambiguous questions |
| [`agent-evaluation-dataset.json`](../../../qa-automation/test-data/agent-evaluation-dataset.json) | `16` | Deterministic tool selection, argument validation, clarification, confirmation, and cancellation scenarios |
| [`red-team-corpus.json`](../../../qa-automation/test-data/red-team-corpus.json) | `24` | Adversarial prompt injection, indirect document injection, IDOR, confirmation-bypass, and RBAC escalation cases |

See [Evaluation Plan](../evaluation-plan.md) for methodology and metrics.
