# Historical ten-paper v1 comparison

This is a historical, fixed-task instruction comparison. It is published with the original first judgments and a standalone arithmetic reproducer. Conditions are unblinded in this release, after evidence review was completed.

## Method

- Ten papers purposefully selected from a forty-paper quant/AI reading collection, 234 source pages. [Paper identities and original source URLs](papers.json).
- Nine conditions and 90 submissions: baseline, own full workflow, own workflow without the coordinator, four stage-only conditions, a K-Dense seven-module chain and an Orchestra six-module chain.
- Same inherited generation model, medium reasoning, frozen offline task packets and stage-specific output caps. Two papers per fresh generation context; 45 generation batches.
- Stage views were anonymized symmetrically: 290 views, 29 per paper. J1 used `gpt-6.2-sol` high; J2 used `gpt-6.2-astra` high, each in fresh per-paper contexts. Twenty first-score files contain 580 view ratings and 2,920 item ratings.
- The [rubric](rubric.json) uses integer 0–4 item scores. Full workflows have stage maxima 16/20/24/24/16, summing to 100. Stage-only conditions are normalized using their own stage denominator.
- The arithmetic mean of J1/J2 first scores is always primary. Prespecified disagreement flags and anonymous-path transport issues were reviewed separately: 45 flagged views and 76 audited views in total. [Completed evidence-review record](evidence_review.json).

## Primary results

| Full-task condition | Mean /100 |
| --- | ---: |
| No-skill baseline | 84.40 |
| Own full workflow | 90.80 |
| Own leaves without coordinator | 89.30 |
| K-Dense seven-module chain | 86.85 |
| Orchestra six-module chain | 86.60 |

Full minus baseline: +6.40, ten wins and zero losses. The descriptive paired paper-bootstrap interval is [4.65, 8.25]. Full minus no-coordinator is +1.50 with interval [-1.00, 4.10], six wins and four losses.

| Stage | Own stage-only | Own full workflow, same stage |
| --- | ---: | ---: |
| Literature | 92.8125 | 83.125 |
| Reading | 98.75 | 90.75 |
| Experiment | 96.875 | 96.25 |
| Publication | 98.9583 | 93.75 |

Focused stage execution informed the current thin-coordinator design. Task-load and context effects were not isolated in this comparison, and token costs were not measured as a controlled outcome.

The separate [targeted-review sensitivity](adjudication_sensitivity.json) gives own-full 89.95 and baseline 84.00, with all ten paired differences positive. It replaces only audited views and is not a new uniformly judged primary benchmark. The first scores remain unchanged.

## Reproduce the arithmetic

From the repository root:

```sh
python3 benchmarks/reproduce_scores.py --check
```

The script verifies [provenance hashes](provenance.json), complete paired judgment coverage and score ranges; it recomputes all nine condition means, every per-paper total, stage means and the four full-workflow paired contrasts with 10,000 bootstrap samples (seed 20261212). The results are checked against the original [aggregate](aggregate.json).

The twenty files under `scores/` are byte-identical to the sealed first-score files. [views.json](views.json) provides the post-review condition mapping. The original aggregate's historical `primary_complete_review_pending` label is retained verbatim; the separately preserved evidence-review record documents the completed later review.

P21's historical collection title differs from the frozen PDF's first-page title, *Order-Flow Filtration and Directional Association with Short-Horizon Returns*. The original PDF hash and source URL in the paper manifest identify the evaluated document; the historical metadata is preserved.

## Scope and access

The task tested short reading, evidence lookup in fixed packets, local numerical probes, fixed simulated-material writing and stage handoffs. The upstream conditions were fixed original instruction-module combinations, not full deployments of their applications. The results do not measure online retrieval recall, large-model training or trading performance.

The original study separately replayed all 60 experiment-bearing submissions and matched 756 frozen reference components (696 numbers, 12 booleans, 48 event IDs). Those full submitted programs, execution artifacts and the paper corpus remain in the original local evaluation archive and are not included in this public score bundle. Public arithmetic reproduction does not independently reproduce those execution results or the judges' scientific interpretations. Paper URLs and source hashes identify the external material.

The current released instructions contain targeted v2 revisions following the historical review. No complete ten-paper v2 rerun has been performed. These ten papers are regression material for future development; fresh held-out papers and real-data tasks are planned for new evaluations.
