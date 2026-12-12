# Contributing

Open an issue with the research task, expected behavior and a minimal public or synthetic example. Keep private papers, credentials, account files and proprietary datasets out of issues and commits.

For a change, create a `codex/` or other descriptive feature branch and submit a draft pull request. Describe the concrete behavior and the checks actually run. Update the workflow documentation when behavior changes.

Run:

```sh
python3 -m pip install -r requirements-test.txt
python3 scripts/validate.py
python3 -m unittest discover -s tests -p 'test_*.py'
python3 benchmarks/reproduce_scores.py --check
```

For PDF changes, also install the dependencies in [reading setup](docs/reading-workflow.md), then run `python3 tests/pdf_regression.py`. Review the generated layout for changes that affect appearance.

Keep benchmark v1 inputs and first scores immutable. Record new evaluations under a new version; preserve failures, predeclared analysis and the distinction between arithmetic reproduction and independent scientific review. Add tests for consequential behavior or demonstrated failures.
