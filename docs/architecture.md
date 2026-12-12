# Architecture

```mermaid
flowchart TD
    C[quant-ai-research: goal, stage, budget and handoff] --> L[research-literature]
    L --> R[research-paper-study]
    R --> P[paper-study-pdf]
    R --> E[research-experiments]
    E --> A[Evidence and research decision]
    A -->|Protocol-consistent next candidate| E
    A --> W[research-publication]
    W --> V[Independent review and reproducible release]
```

The coordinator retains the question, stage status, budget and evidence index. Stage executors read the relevant leaf skill and the necessary upstream artifacts. Independent contexts can be used when the user authorizes delegation.

Persistent handoffs follow [contracts.md](../skills/quant-ai-research/references/contracts.md):

| File | Role |
| --- | --- |
| `workflow.json` | Stage dependencies, status and actual artifacts |
| `evidence.json` | Sources, located claims, outputs and their hashes |
| `protocol.json` | Frozen question, conditions, metrics, feedback and budget |
| `runs.jsonl` | Attempts, actual execution, failures, logs and result snapshots |
| `results/metrics.json` | Program-produced measurements |
| `research.md` | Evidence-based interpretation and next decision |
| `review.json` | Reviewer identity/scope, issues, revisions and rechecks |

The integrity checker validates references and file/record consistency. It does not certify scientific correctness. Human or independent agent content review and actual experiments supply the corresponding evidence.

The local runner bounds individual executions. A project controller must maintain the global candidate ledger, total resource budget, selection and final-test access. See [roadmap](roadmap.md).
