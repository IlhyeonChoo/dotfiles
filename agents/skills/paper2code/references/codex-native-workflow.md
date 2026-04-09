# Codex-Native Paper2Code Workflow

## Intent

This skill is inspired by PaperCoder's staging:

1. plan the reproduction,
2. design a small repository,
3. analyze each target file,
4. write code,
5. validate and fix.

It does not require the Paper2Code repo and does not use an API key. It delegates to `codex exec`, which uses the locally logged-in Codex account.

## Practical Defaults

- Output root: current directory
- Repo dir: `<name>_repo`
- Artifact dir: `.paper2code/<name>`
- Paper text artifact: `.paper2code/<name>/paper.md`
- Plan: `.paper2code/<name>/plan.md`
- Repo plan: `.paper2code/<name>/repo_plan.json`
- Briefs: `.paper2code/<name>/briefs/*.md`
- Codex final messages: `.paper2code/<name>/codex/*.txt`

## Recommended Project Shape

For Python reproductions, prefer:

- `README.md`
- `pyproject.toml` or `requirements.txt`
- package directory or small flat module set
- `configs/` when there are many settings
- `scripts/` for data prep or training entrypoints
- `tests/` only when the paper has testable pure logic or the scaffold can include smoke tests

Keep demos small. If the paper needs unavailable datasets or GPUs, create an executable synthetic-data smoke path and document the full-data path separately.
