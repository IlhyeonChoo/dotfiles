#!/usr/bin/env python3
"""Generate a new paper-implementation repository by orchestrating Codex CLI."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import urllib.request
from pathlib import Path
from typing import Any


CODEX_TIMEOUT_SECONDS = 60 * 60
MAX_PAPER_CHARS_FOR_EMBED = 180_000


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper", required=True, help="arXiv URL, PDF, .tex, .txt, .md, or a short paper/topic description.")
    parser.add_argument("--name", help="Output slug. Defaults to the arXiv id, input stem, or a generic slug.")
    parser.add_argument("--output-root", type=Path, default=Path.cwd(), help="Directory that will receive <name>_repo and .paper2code/<name>.")
    parser.add_argument("--codex-bin", default=os.environ.get("CODEX_BIN", "codex"))
    parser.add_argument("--model", help="Optional model passed to codex exec with -m.")
    parser.add_argument("--resume", action="store_true", help="Reuse an existing repo/artifact folder.")
    parser.add_argument("--plan-only", action="store_true", help="Stop after writing plan.md and repo_plan.json.")
    parser.add_argument("--max-files", type=int, help="Implement only the first N planned files. Useful for workflow smoke tests.")
    parser.add_argument("--skip-validation", action="store_true")
    parser.add_argument("--codex-config", action="append", default=[], help="Extra codex -c key=value override. Repeatable.")
    return parser.parse_args()


def fail(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(2)


def slugify(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"https?://", "", value)
    value = re.sub(r"[^a-z0-9]+", "_", value)
    value = re.sub(r"_+", "_", value).strip("_")
    return value[:80] or "paper_implementation"


def arxiv_id(value: str) -> str | None:
    match = re.search(r"arxiv\.org/(?:abs|pdf)/([^?#/]+)", value)
    if match:
        return match.group(1).removesuffix(".pdf")
    if re.fullmatch(r"\d{4}\.\d{4,5}(v\d+)?", value):
        return value
    return None


def default_name(paper_arg: str) -> str:
    paper_path = Path(paper_arg).expanduser()
    if paper_path.exists():
        return slugify(paper_path.stem)
    paper_id = arxiv_id(paper_arg)
    if paper_id:
        return slugify(f"arxiv_{paper_id}")
    return slugify(paper_arg) or "paper_implementation"


def ensure_fresh_dir(path: Path, *, resume: bool, role: str) -> None:
    if path.exists() and any(path.iterdir()) and not resume:
        fail(f"{role} already exists and is not empty: {path}; pass --resume or choose --name")
    path.mkdir(parents=True, exist_ok=True)


def download(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "paper2code-codex-skill/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        dest.write_bytes(response.read())
    return dest


def run_text_capture(cmd: list[str], *, cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=check,
    )


def pdf_to_text(pdf_path: Path, out_path: Path) -> str:
    pdftotext = shutil.which("pdftotext")
    if pdftotext is None:
        fail(f"cannot extract PDF text because pdftotext is not installed: {pdf_path}")
    run_text_capture([pdftotext, str(pdf_path), str(out_path)])
    return out_path.read_text(encoding="utf-8", errors="replace")


def trim_references(text: str) -> str:
    pattern = re.compile(r"\n\s*(references|bibliography)\s*\n", re.IGNORECASE)
    match = pattern.search(text)
    if match and match.start() > len(text) * 0.45:
        return text[: match.start()].rstrip() + "\n"
    return text


def prepare_paper(paper_arg: str, artifact_dir: Path) -> Path:
    raw_dir = artifact_dir / "raw"
    prepared = artifact_dir / "paper.md"
    paper_id = arxiv_id(paper_arg)

    if paper_id:
        pdf_url = f"https://arxiv.org/pdf/{paper_id}"
        pdf_path = download(pdf_url, raw_dir / f"{paper_id}.pdf")
        text = pdf_to_text(pdf_path, raw_dir / f"{paper_id}.txt")
    else:
        candidate = Path(paper_arg).expanduser()
        if candidate.is_file():
            if candidate.suffix.lower() == ".pdf":
                text = pdf_to_text(candidate.resolve(), raw_dir / f"{candidate.stem}.txt")
            else:
                text = candidate.read_text(encoding="utf-8", errors="replace")
        elif paper_arg.startswith(("http://", "https://")):
            downloaded = download(paper_arg, raw_dir / "downloaded_paper")
            if "pdf" in paper_arg.lower():
                text = pdf_to_text(downloaded, raw_dir / "downloaded_paper.txt")
            else:
                text = downloaded.read_text(encoding="utf-8", errors="replace")
        else:
            text = paper_arg

    text = trim_references(text)
    if len(text) > MAX_PAPER_CHARS_FOR_EMBED:
        text = text[:MAX_PAPER_CHARS_FOR_EMBED] + "\n\n[TRUNCATED BY paper2code_codex.py]\n"

    prepared.write_text(text, encoding="utf-8")
    return prepared


def codex_base_cmd(
    args: argparse.Namespace,
    *,
    cwd: Path,
    out_file: Path,
    sandbox: str,
    add_dirs: list[Path] | None = None,
) -> list[str]:
    cmd = [
        args.codex_bin,
        "exec",
        "--ephemeral",
        "--skip-git-repo-check",
        "--sandbox",
        sandbox,
        "--cd",
        str(cwd),
        "--output-last-message",
        str(out_file),
        "--color",
        "never",
    ]
    for add_dir in add_dirs or []:
        cmd.extend(["--add-dir", str(add_dir)])
    if args.model:
        cmd.extend(["-m", args.model])
    for item in args.codex_config:
        cmd.extend(["-c", item])
    return cmd


def run_codex(
    args: argparse.Namespace,
    *,
    cwd: Path,
    prompt: str,
    out_file: Path,
    log_file: Path,
    sandbox: str,
    add_dirs: list[Path] | None = None,
) -> str:
    out_file.parent.mkdir(parents=True, exist_ok=True)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    cmd = codex_base_cmd(args, cwd=cwd, out_file=out_file, sandbox=sandbox, add_dirs=add_dirs)

    with log_file.open("w", encoding="utf-8") as log:
        log.write("$ " + " ".join(cmd) + " -\n\n")
        process = subprocess.run(
            cmd + ["-"],
            input=prompt,
            text=True,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=CODEX_TIMEOUT_SECONDS,
            check=False,
        )
        if process.returncode != 0:
            fail(f"codex exec failed with exit code {process.returncode}; see {log_file}")

    if not out_file.exists():
        fail(f"codex did not write expected final-message file: {out_file}; see {log_file}")
    return out_file.read_text(encoding="utf-8", errors="replace")


def extract_json_object(text: str) -> dict[str, Any]:
    stripped = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    try:
        obj = json.loads(stripped)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", stripped)
        if not match:
            raise
        obj = json.loads(match.group(0))
    if not isinstance(obj, dict):
        fail("repo plan JSON must be an object")
    return obj


def repair_repo_plan(args: argparse.Namespace, *, artifact_dir: Path, bad_text: str) -> dict[str, Any]:
    prompt = f"""
Convert the following text into strict JSON only. No Markdown. No commentary.

Required top-level object:
{{
  "project_summary": "string",
  "dependencies": ["requirement strings"],
  "files": [
    {{"path": "relative/path.py", "purpose": "what to implement", "depends_on": ["relative/path.py"]}}
  ],
  "run_commands": ["commands"],
  "validation_commands": ["commands"]
}}

Text to repair:
{bad_text}
"""
    repaired = run_codex(
        args,
        cwd=artifact_dir,
        prompt=textwrap.dedent(prompt),
        out_file=artifact_dir / "codex" / "repo_plan_repaired.txt",
        log_file=artifact_dir / "logs" / "repo_plan_repaired.log",
        sandbox="read-only",
    )
    return extract_json_object(repaired)


def file_entries(repo_plan: dict[str, Any]) -> list[dict[str, Any]]:
    files = repo_plan.get("files")
    if not isinstance(files, list) or not files:
        fail("repo_plan.json must contain a non-empty 'files' list")
    normalized = []
    for item in files:
        if isinstance(item, str):
            normalized.append({"path": item, "purpose": "Implement this repository file.", "depends_on": []})
        elif isinstance(item, dict) and isinstance(item.get("path"), str):
            normalized.append(item)
        else:
            fail(f"invalid file entry in repo plan: {item!r}")
    return normalized


def validate_repo_relative_path(path_str: str) -> Path:
    path = Path(path_str)
    if path.is_absolute() or ".." in path.parts:
        fail(f"unsafe planned file path: {path_str}")
    return path


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def create_plan(args: argparse.Namespace, *, artifact_dir: Path, paper_path: Path) -> str:
    prompt = f"""
You are the planning agent in a Codex-native paper-to-code workflow.

Read `{paper_path.name}` in this directory. Create a concise but implementation-ready reproduction plan.

Requirements:
- Identify the paper's main method and the smallest useful implementation target.
- Separate exact paper facts from assumptions.
- Prefer a runnable research scaffold over a fake full-scale reproduction.
- Name required data formats, configs, metrics, and commands.
- Include a section "Implementation Risks".
- Final answer must be Markdown.
"""
    return run_codex(
        args,
        cwd=artifact_dir,
        prompt=textwrap.dedent(prompt),
        out_file=artifact_dir / "plan.md",
        log_file=artifact_dir / "logs" / "plan.log",
        sandbox="read-only",
    )


def create_repo_plan(args: argparse.Namespace, *, artifact_dir: Path) -> dict[str, Any]:
    prompt = """
You are the architecture agent in a Codex-native paper-to-code workflow.

Read `paper.md` and `plan.md` in this directory. Produce strict JSON only. No Markdown.

Design a new, small, runnable repository. Keep it practical and testable. Include README.md and either pyproject.toml or requirements.txt for Python projects.

Required JSON shape:
{
  "project_summary": "one paragraph",
  "dependencies": ["dependency requirement strings"],
  "files": [
    {"path": "relative/path", "purpose": "concrete implementation responsibility", "depends_on": ["relative/path"]}
  ],
  "run_commands": ["commands users should run from repo root"],
  "validation_commands": ["cheap commands to validate from repo root"]
}

Constraints:
- Use only relative file paths.
- Do not plan downloaded datasets, checkpoints, or generated binary artifacts as repository files.
- Include a tiny synthetic/demo path when the full paper data is unavailable.
- Keep the initial file list below 20 files unless the paper truly requires more.
"""
    raw = run_codex(
        args,
        cwd=artifact_dir,
        prompt=textwrap.dedent(prompt),
        out_file=artifact_dir / "codex" / "repo_plan_raw.txt",
        log_file=artifact_dir / "logs" / "repo_plan.log",
        sandbox="read-only",
    )
    try:
        return extract_json_object(raw)
    except json.JSONDecodeError:
        return repair_repo_plan(args, artifact_dir=artifact_dir, bad_text=raw)


def create_brief(args: argparse.Namespace, *, artifact_dir: Path, entry: dict[str, Any]) -> str:
    path = entry["path"]
    prompt = f"""
You are the per-file analysis agent in a Codex-native paper-to-code workflow.

Read `paper.md`, `plan.md`, and `repo_plan.json` in this directory.

Write an implementation brief for exactly this file:
PATH: {path}
PURPOSE: {entry.get("purpose", "")}
DEPENDS_ON: {entry.get("depends_on", [])}

The brief must specify:
- public functions/classes/CLI behavior to implement in this file,
- important paper-aligned formulas or algorithms,
- config/data inputs and outputs,
- interactions with dependent files,
- quick checks for this file.

Do not write the code yet. Final answer must be Markdown.
"""
    safe_name = path.replace("/", "__")
    return run_codex(
        args,
        cwd=artifact_dir,
        prompt=textwrap.dedent(prompt),
        out_file=artifact_dir / "briefs" / f"{safe_name}.md",
        log_file=artifact_dir / "logs" / f"brief__{safe_name}.log",
        sandbox="read-only",
    )


def implement_file(args: argparse.Namespace, *, repo_dir: Path, artifact_dir: Path, entry: dict[str, Any], prior_files: list[str]) -> None:
    path = entry["path"]
    target = validate_repo_relative_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    safe_name = path.replace("/", "__")

    prompt = f"""
You are a file-writing Codex agent creating a paper implementation repository.

Repository root is the current working directory.
Read the workflow context from this artifact directory:
{artifact_dir}

You must create or update exactly this file and any required parent directories:
{path}

Use these context files:
- {artifact_dir / "paper.md"}
- {artifact_dir / "plan.md"}
- {artifact_dir / "repo_plan.json"}
- {artifact_dir / "briefs" / (safe_name + ".md")}

Files already implemented before this pass:
{json.dumps(prior_files, indent=2)}

Rules:
- Edit the target file in the repository.
- Keep imports compatible with previously created files.
- Write complete, runnable code or documentation; no TODO placeholders.
- If paper details are missing, implement a conservative configurable default and document the assumption in the file when relevant.
- Final response: short summary plus files changed.
"""
    run_codex(
        args,
        cwd=repo_dir,
        prompt=textwrap.dedent(prompt),
        out_file=artifact_dir / "codex" / f"implement__{safe_name}.txt",
        log_file=artifact_dir / "logs" / f"implement__{safe_name}.log",
        sandbox="workspace-write",
        add_dirs=[artifact_dir],
    )
    if not (repo_dir / target).exists():
        fail(f"Codex pass completed but target file was not created: {repo_dir / target}")


def integration_review(args: argparse.Namespace, *, repo_dir: Path, artifact_dir: Path) -> str:
    prompt = f"""
You are the integration reviewer for a generated paper implementation.

Review this repository against:
- {artifact_dir / "paper.md"}
- {artifact_dir / "plan.md"}
- {artifact_dir / "repo_plan.json"}

Make small fixes directly if they are necessary for imports, CLI help, README accuracy, or smoke execution.
Do not start large rewrites.

Final response must include:
- changed files,
- remaining gaps,
- exact smoke commands to run next.
"""
    return run_codex(
        args,
        cwd=repo_dir,
        prompt=textwrap.dedent(prompt),
        out_file=artifact_dir / "codex" / "integration_review.txt",
        log_file=artifact_dir / "logs" / "integration_review.log",
        sandbox="workspace-write",
        add_dirs=[artifact_dir],
    )


def compile_python(repo_dir: Path) -> tuple[int, str]:
    py_files = list(repo_dir.rglob("*.py"))
    if not py_files:
        return 0, "No Python files found; skipped compileall.\n"
    process = run_text_capture([sys.executable, "-m", "compileall", "-q", str(repo_dir)], check=False)
    return process.returncode, process.stdout


def validation_fix(args: argparse.Namespace, *, repo_dir: Path, artifact_dir: Path, validation_output: str) -> None:
    prompt = f"""
The generated repository failed validation.

Validation output:
```text
{validation_output}
```

Read the repository and the context in `{artifact_dir}`. Make the smallest direct fixes needed.
Then summarize changed files and the command that should now pass.
"""
    run_codex(
        args,
        cwd=repo_dir,
        prompt=textwrap.dedent(prompt),
        out_file=artifact_dir / "codex" / "validation_fix.txt",
        log_file=artifact_dir / "logs" / "validation_fix.log",
        sandbox="workspace-write",
        add_dirs=[artifact_dir],
    )


def main() -> None:
    args = parse_args()
    if shutil.which(args.codex_bin) is None:
        fail(f"codex executable not found: {args.codex_bin}")

    name = slugify(args.name) if args.name else default_name(args.paper)
    output_root = args.output_root.expanduser().resolve()
    repo_dir = output_root / f"{name}_repo"
    artifact_dir = output_root / ".paper2code" / name

    ensure_fresh_dir(repo_dir, resume=args.resume, role="output repository")
    ensure_fresh_dir(artifact_dir, resume=args.resume, role="artifact directory")

    print(f"[paper2code] output repo: {repo_dir}")
    print(f"[paper2code] artifacts: {artifact_dir}")

    paper_path = prepare_paper(args.paper, artifact_dir)
    print(f"[paper2code] prepared paper: {paper_path}")

    create_plan(args, artifact_dir=artifact_dir, paper_path=paper_path)
    repo_plan = create_repo_plan(args, artifact_dir=artifact_dir)
    write_json(artifact_dir / "repo_plan.json", repo_plan)

    entries = file_entries(repo_plan)
    if args.max_files is not None:
        entries = entries[: args.max_files]

    if args.plan_only:
        print("[paper2code] plan-only complete")
        return

    prior_files: list[str] = []
    for entry in entries:
        create_brief(args, artifact_dir=artifact_dir, entry=entry)
        implement_file(args, repo_dir=repo_dir, artifact_dir=artifact_dir, entry=entry, prior_files=prior_files)
        prior_files.append(entry["path"])

    integration_review(args, repo_dir=repo_dir, artifact_dir=artifact_dir)

    validation_log = artifact_dir / "validation.log"
    if not args.skip_validation:
        returncode, output = compile_python(repo_dir)
        validation_log.write_text(output, encoding="utf-8")
        if returncode != 0:
            validation_fix(args, repo_dir=repo_dir, artifact_dir=artifact_dir, validation_output=output)
            returncode, output = compile_python(repo_dir)
            validation_log.write_text(output, encoding="utf-8")
        if returncode != 0:
            fail(f"Python compile validation failed; see {validation_log}")

    print("[paper2code] complete")
    print(f"[paper2code] output repo: {repo_dir}")
    print(f"[paper2code] artifacts: {artifact_dir}")
    if validation_log.exists():
        print(f"[paper2code] validation log: {validation_log}")


if __name__ == "__main__":
    main()
