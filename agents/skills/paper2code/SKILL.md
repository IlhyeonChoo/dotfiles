---
name: paper2code
description: Codex-native paper-to-repository implementation workflow. Use when the user gives an arXiv link, paper PDF, LaTeX/text paper, paper summary, or research idea and asks Codex to implement it, reproduce the paper, create a runnable code repository, create code from a paper, or continue/review a generated paper implementation. Runs through planning, architecture, per-file implementation, integration review, and smoke validation without requiring OpenAI API keys.
---

# Paper2Code

## Core Rule

Use Codex as the implementation agent. Do not ask for `OPENAI_API_KEY`, do not call the OpenAI SDK, and do not run the historical Paper2Code pipeline unless the user explicitly asks for that repository.

Default output is a new sibling project named `<paper_slug>_repo/` under the current working directory. Keep planning artifacts under `.paper2code/<paper_slug>/` in that same working root.

## Recommended Path

For an end-to-end run, call the orchestrator:

```bash
python3 ~/.codex/skills/paper2code/scripts/paper2code_codex.py \
  --paper "<arxiv-url-or-local-file>" \
  --name "<paper_slug>" \
  --output-root .
```

The script uses `codex exec` internally. It writes a paper summary, plan, JSON repo plan, per-file briefs, agent transcripts, and a validation log. It creates and edits the new repo directly.

## Manual Workflow

Use this when custom control is needed:

1. Prepare paper text. Prefer source `.tex` or cleaned text; use PDF text if source is unavailable.
2. Ask a planning Codex pass for:
   - method summary,
   - reproduction target,
   - datasets / inputs,
   - implementation risks,
   - minimum runnable demo.
3. Ask an architecture Codex pass for a JSON plan with:
   - package/dependency choice,
   - exact file list,
   - purpose for every file,
   - CLI commands,
   - smoke validation commands.
4. Create a new repo folder and call Codex per file.
   - Each file-writing call must read the plan and only edit the assigned file.
   - Preserve imports and public interfaces already created by earlier file-writing calls.
5. Run the smallest validation first:
   ```bash
   python3 -m compileall <paper_slug>_repo
   ```
6. If validation fails, run one focused Codex fix pass in the generated repo.

## Operating Expectations

Be explicit with the user that this is an implementation scaffold/reproduction attempt, not an official implementation.

Before long runs, tell the user the output repo and artifact directory. After a run, report:

- generated repo path,
- artifact path,
- validation command and result,
- any paper details that were unavailable and encoded as assumptions.

## Useful Options

```bash
# Plan without writing code
python3 ~/.codex/skills/paper2code/scripts/paper2code_codex.py --paper paper.txt --name trial --plan-only

# Smoke the workflow on the first two planned files
python3 ~/.codex/skills/paper2code/scripts/paper2code_codex.py --paper paper.txt --name trial --max-files 2

# Continue into an existing output repo/artifact folder
python3 ~/.codex/skills/paper2code/scripts/paper2code_codex.py --paper paper.txt --name trial --resume
```
