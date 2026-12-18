# Evaluation Results (Canonical References)

Canonical evaluation reports and machine-readable test outputs live under `qa-automation/` and are linked here without duplication:

## Human-Readable Reports (`qa-automation/reports/`)
- [RAG Evaluation Report](../../../qa-automation/reports/rag-evaluation-report.md)
- [Agent Evaluation Report](../../../qa-automation/reports/agent-evaluation-report.md)
- [Agent & Red-Team Evaluation Report](../../../qa-automation/reports/agent-red-team-evaluation-report.md)
- [Security Test Report](../../../qa-automation/reports/security-test-report.md)
- [Actual Deployed-Application Integration Report](../../../qa-automation/reports/actual-application-integration-report.md)

## Machine-Readable Execution Artifacts (`qa-automation/test-results/`)
- [qa-offline-junit.xml](../../../qa-automation/test-results/qa-offline-junit.xml) (Offline API, RAG, Agent & Security JUnit XML)
- [actual-integration-junit.xml](../../../qa-automation/test-results/actual-integration-junit.xml) (Deployed-stack integration JUnit XML)
- [actual-integration-metrics.json](../../../qa-automation/test-results/actual-integration-metrics.json) (Measured read-only & controlled live AI latencies)

Human-readable reports interpret metrics, caveats, and test scope; JUnit XML / JSON files provide raw automated execution outputs.
