# Project instructions

- Read the relevant `skills/*/SKILL.md` and workflow document for the task.
- Use `.venv/bin/python` when the project environment exists. For a fresh checkout, create `.venv` and install `requirements-test.txt` before running Python checks.
- Keep the coordinator small. Connect focused stages with the persistent evidence contracts.
- Preserve actual measurements, original failures and negative results. Label synthetic checks, author-reported results and independent evaluations separately.
- Modify frozen benchmark data only by creating a new evaluation version; retain the first-score provenance.
- Keep external papers, private chats, home-directory paths, credentials and generated work directories out of commits. Use synthetic fixtures and public bibliographic links.
- Run `python3 scripts/validate.py` and the relevant behavior tests. Use `work/` or a temporary directory for generated files.
- Project-authored sources are MIT; respect third-party input and dependency licenses.
- Before public delivery, verify the committed file inventory, README entry points and reproducibility; clean only task-created regenerable intermediates.
