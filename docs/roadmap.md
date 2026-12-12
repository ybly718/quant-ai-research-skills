# Development roadmap

## Available in 0.2.0

- A private research library with source verification, bounded evidence review, Zotero handoff and Obsidian recovery.
- A searchable [prompt guide](prompts.zh-CN.md) covering seven modules, a display layout for PDF reading and independent reproduction checks.

## Introduced in 0.1.0

- Six interoperable instruction packages with reading and research contracts.
- A bounded local execution helper, evidence-integrity checker and PDF builder.
- Synthetic executable examples, behavior tests and historical score recomputation.

## Next development

1. **Global research controller.** A durable candidate/run ledger; atomic total-budget reservation; proposal → execution → measurement → selection; checkpoints and reconciliation; protocol-version branching. Acceptance includes interrupted jobs, rejected candidates, duplicate results, exhausted budgets and recovery without double counting.
2. **Quant and AI evaluation adapters.** One accessible real baseline in each domain; frozen inputs and independent metrics/diagnostics; data-time and contamination checks; explicit compute and final-test boundaries. Evaluate adverse cases and negative findings as well as successful runs.
3. **Remote execution adapter.** Connect an authorized local/cluster runner with job IDs, actual terminal states and artifact hashes. Preserve the common protocol and resource accounting.
4. **Fresh validation tasks.** Keep the ten historical papers as regression material and reserve new papers/real-data tasks before further tuning. Evaluate changed versions with independent contexts and prespecified scoring.

These are planned features. The historical v1 score is retained as the original fixed-task result, and is not a measurement of the future controller or every current v2 instruction.
