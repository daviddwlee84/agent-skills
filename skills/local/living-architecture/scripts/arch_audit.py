#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Audit a LikeC4 architecture model against the code it describes.

The model is evidence only where it is anchored. Each model element may carry

    metadata {
      source 'path/in/repo'          # or 'repoName:path' for a multi-repo model
      checked_rev 'abc1234'          # commit at which a person/agent last confirmed it
    }

This script checks those anchors deterministically. It does not decide whether
the architecture is *right*: it lists what must be looked at.

Checks (severity in brackets):
  missing-path   [error] source path does not exist in the resolved repo
  unknown-rev    [error] checked_rev is not a commit of that repo
  stale          [warn]  the path changed after checked_rev
  missing-anchor [warn]  element has no source (kinds in --anchorless-kinds are exempt)
  unmapped       [warn]  a path matching --expect is not covered by any source
  unchecked      [info]  source has no checked_rev yet

Stdlib only. Text report on stdout (or one JSON object with --json); diagnostics
on stderr. Exit codes: 0 no finding at or above --fail-on, 1 findings at or
above --fail-on, 2 usage / input error.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

SEVERITY_RANK = {"info": 0, "warn": 1, "error": 2}
CHECK_SEVERITY = {
    "missing-path": "error",
    "unknown-rev": "error",
    "stale": "warn",
    "missing-anchor": "warn",
    "unmapped": "warn",
    "unchecked": "info",
}
DEFAULT_ANCHORLESS = "actor,person,external,user"

STRING = r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\""
RE_SPEC_ELEMENT = re.compile(r"^\s*element\s+([A-Za-z_][\w-]*)\b")
RE_ASSIGN = re.compile(r"^\s*([A-Za-z_][\w-]*)\s*=\s*([A-Za-z_][\w-]*)\b")
RE_KIND_FIRST = re.compile(r"^\s*([A-Za-z_][\w-]*)\s+([A-Za-z_][\w-]*)\b")
RE_META_KV = re.compile(r"^\s*([A-Za-z_][\w-]*)\s+(" + STRING + r")\s*$")


class UsageError(Exception):
    pass


@dataclass
class Element:
    fqn: str
    kind: str
    file: str
    line: int
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass
class Finding:
    check: str
    severity: str
    detail: str
    element: str | None = None
    file: str | None = None
    line: int | None = None
    source: str | None = None
    latest_rev: str | None = None


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def strip_comment(line: str) -> str:
    """Drop // comments outside quotes (block comments are rare in models; skipped)."""
    out, quote = [], None
    i = 0
    while i < len(line):
        ch = line[i]
        if quote:
            out.append(ch)
            if ch == "\\" and i + 1 < len(line):
                out.append(line[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
            out.append(ch)
        elif line.startswith("//", i):
            break
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def brace_delta(line: str) -> int:
    no_strings = re.sub(STRING, "''", line)
    return no_strings.count("{") - no_strings.count("}")


def unquote(token: str) -> str:
    return token[1:-1].replace("\\'", "'").replace('\\"', '"')


def find_c4_files(model_dir: Path) -> list[Path]:
    files = sorted(
        p
        for ext in ("*.c4", "*.likec4")
        for p in model_dir.rglob(ext)
        if "node_modules" not in p.parts
    )
    return files


def collect_kinds(files: list[Path]) -> set[str]:
    kinds: set[str] = set()
    for f in files:
        for raw in f.read_text(encoding="utf-8").splitlines():
            m = RE_SPEC_ELEMENT.match(strip_comment(raw))
            if m:
                kinds.add(m.group(1))
    return kinds


def parse_elements(files: list[Path], kinds: set[str], base: Path) -> list[Element]:
    """Line-oriented parse of `model { ... }` blocks: element declarations and metadata."""
    elements: list[Element] = []
    for f in files:
        rel = str(f.relative_to(base)) if f.is_relative_to(base) else str(f)
        depth = 0
        model_depth: int | None = None  # depth *inside* the model block
        # (element or None for a non-element block such as a relationship body, depth inside it)
        stack: list[tuple[Element | None, int]] = []
        meta_depth: int | None = None
        for lineno, raw in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            line = strip_comment(raw)
            stripped = line.strip()
            delta = brace_delta(line)

            if model_depth is None:
                if re.match(r"^model\b", stripped) and delta > 0:
                    model_depth = depth + 1
                depth += delta
                continue

            if meta_depth is not None:
                m = RE_META_KV.match(line)
                if m and stack and stack[-1][0] is not None:
                    stack[-1][0].metadata[m.group(1)] = unquote(m.group(2))
            elif re.match(r"^metadata\s*\{", stripped):
                meta_depth = depth + 1
            elif "->" in stripped:
                if delta > 0:
                    stack.append((None, depth + 1))
            else:
                name = kind = None
                m = RE_ASSIGN.match(line)
                if m and m.group(2) in kinds:
                    name, kind = m.group(1), m.group(2)
                else:
                    m = RE_KIND_FIRST.match(line)
                    if m and m.group(1) in kinds:
                        kind, name = m.group(1), m.group(2)
                if name and kind:
                    owner = next((e for e, _ in reversed(stack) if e is not None), None)
                    parent = owner.fqn + "." if owner else ""
                    el = Element(fqn=parent + name, kind=kind, file=rel, line=lineno)
                    elements.append(el)
                    if delta > 0:
                        stack.append((el, depth + 1))

            depth += delta
            if meta_depth is not None and depth < meta_depth:
                meta_depth = None
            while stack and depth < stack[-1][1]:
                stack.pop()
            if depth < model_depth:
                model_depth = None
                stack = []
    return elements


def git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=False
    )


def resolve_source(source: str, repos: dict[str, Path], default: Path) -> tuple[Path, str]:
    if ":" in source and not re.match(r"^[A-Za-z]:[\\/]", source):
        name, _, path = source.partition(":")
        if name in repos:
            return repos[name], path
        raise KeyError(name)
    return default, source


def covered(path: str, sources: list[str]) -> bool:
    norm = path.strip("/")
    for s in sources:
        s = s.strip("/")
        if s in ("", "."):
            continue
        if norm == s or norm.startswith(s + "/") or s.startswith(norm + "/"):
            return True
    return False


def audit(args: argparse.Namespace) -> dict:
    root = Path(args.root).resolve()
    model_dir = (root / args.model).resolve()  # absolute --model ignores root
    if not model_dir.is_dir():
        raise UsageError(f"model directory not found: {model_dir}")
    if not root.is_dir():
        raise UsageError(f"root not found: {root}")
    repos: dict[str, Path] = {}
    for spec in args.repo:
        name, sep, path = spec.partition("=")
        if not sep or not name or not path:
            raise UsageError(f"--repo expects NAME=DIR, got {spec!r}")
        repos[name] = (root / path).resolve() if not Path(path).is_absolute() else Path(path)

    files = find_c4_files(model_dir)
    if not files:
        raise UsageError(f"no .c4 / .likec4 files under {model_dir}")
    kinds = collect_kinds(files)
    if not kinds:
        raise UsageError("no `element <kind>` declarations found in a specification block")
    elements = parse_elements(files, kinds, root)
    anchorless = {k.strip() for k in args.anchorless_kinds.split(",") if k.strip()}

    findings: list[Finding] = []
    head_cache: dict[Path, bool] = {}
    sources_by_repo: dict[Path, list[str]] = {}

    for el in elements:
        src = el.metadata.get(args.source_key)
        base = dict(element=el.fqn, file=el.file, line=el.line)
        if not src:
            if el.kind not in anchorless:
                findings.append(
                    Finding("missing-anchor", "warn", f"{el.kind} has no `{args.source_key}`", **base)
                )
            continue
        try:
            repo, rel = resolve_source(src, repos, root)
        except KeyError as exc:
            findings.append(
                Finding("missing-path", "error", f"unknown repo prefix {exc.args[0]!r}; pass --repo NAME=DIR", source=src, **base)
            )
            continue
        sources_by_repo.setdefault(repo, []).append(rel)
        target = repo / rel
        if not target.exists():
            findings.append(Finding("missing-path", "error", f"{target} does not exist", source=src, **base))
            continue
        if repo not in head_cache:
            head_cache[repo] = git(repo, "rev-parse", "--verify", "-q", "HEAD").returncode == 0
        latest = None
        if head_cache[repo]:
            latest = git(repo, "log", "-1", "--format=%H", "--", rel).stdout.strip() or None
        rev = el.metadata.get(args.rev_key)
        if not rev:
            findings.append(
                Finding("unchecked", "info", f"no `{args.rev_key}` recorded", source=src, latest_rev=latest, **base)
            )
            continue
        if not head_cache[repo]:
            findings.append(Finding("unknown-rev", "error", f"{repo} is not a git repo with commits", source=src, **base))
            continue
        if git(repo, "cat-file", "-e", f"{rev}^{{commit}}").returncode != 0:
            findings.append(Finding("unknown-rev", "error", f"{rev} is not a commit in {repo}", source=src, **base))
            continue
        changed = git(repo, "rev-list", "--count", f"{rev}..HEAD", "--", rel)
        count = int(changed.stdout.strip() or 0)
        if count:
            findings.append(
                Finding("stale", "warn", f"{count} commit(s) touched {rel} since {rev[:12]}",
                        source=src, latest_rev=latest, **base)
            )

    for pattern in args.expect:
        repo_name, sep, glob = pattern.partition(":") if ":" in pattern else ("", "", pattern)
        repo = repos.get(repo_name, root) if sep else root
        if sep and repo_name not in repos:
            raise UsageError(f"--expect uses unknown repo prefix {repo_name!r}")
        srcs = sources_by_repo.get(repo, [])
        for match in sorted(repo.glob(glob)):
            if not match.is_dir() and not match.is_file():
                continue
            relp = match.relative_to(repo).as_posix()
            if any(part.startswith(".") for part in Path(relp).parts) and not glob.startswith("."):
                continue
            if fnmatch.fnmatch(relp, "*node_modules*"):
                continue
            if not covered(relp, srcs):
                findings.append(
                    Finding("unmapped", "warn", f"{relp} matches --expect {pattern!r} but no element anchors it",
                            source=(f"{repo_name}:{relp}" if sep else relp))
                )

    counts = {k: 0 for k in SEVERITY_RANK}
    for f in findings:
        counts[f.severity] += 1
    anchored = sum(1 for e in elements if args.source_key in e.metadata)
    return {
        "model": str(model_dir),
        "root": str(root),
        "files": len(files),
        "elements": len(elements),
        "anchored": anchored,
        "counts": counts,
        "findings": [asdict(f) for f in findings],
    }


def render_text(report: dict) -> str:
    lines = [
        f"model {report['model']}: {report['elements']} elements, {report['anchored']} anchored, "
        f"{report['counts']['error']} error / {report['counts']['warn']} warn / {report['counts']['info']} info"
    ]
    for f in sorted(report["findings"], key=lambda f: (-SEVERITY_RANK[f["severity"]], f["check"])):
        where = f"{f['file']}:{f['line']} " if f.get("file") else ""
        who = f"{f['element']} " if f.get("element") else ""
        hint = f" (latest {f['latest_rev'][:12]})" if f.get("latest_rev") and f["check"] == "stale" else ""
        lines.append(f"  [{f['severity']}] {f['check']}: {where}{who}- {f['detail']}{hint}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="arch_audit.py",
        description="Check LikeC4 model source anchors (metadata source / checked_rev) against git.",
        epilog=(
            "Examples:\n"
            "  arch_audit.py --model architecture\n"
            "  arch_audit.py --model architecture --expect 'skills/*' --expect 'scripts' --json\n"
            "  arch_audit.py --model arch --repo api=services/api --repo web=services/web --fail-on warn\n"
            "Exit codes: 0 clean (below --fail-on), 1 findings at/above --fail-on, 2 usage/input error."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--model", default="architecture", help="directory holding .c4 files, relative to --root (default: architecture)")
    p.add_argument("--root", default=".", help="repo root that plain `source` paths are relative to (default: .)")
    p.add_argument("--repo", action="append", default=[], metavar="NAME=DIR",
                   help="map a `NAME:path` source prefix to a checkout dir (relative to --root); repeatable")
    p.add_argument("--expect", action="append", default=[], metavar="[NAME:]GLOB",
                   help="paths that should each be anchored by some element, e.g. 'services/*'; repeatable")
    p.add_argument("--anchorless-kinds", default=DEFAULT_ANCHORLESS,
                   help=f"element kinds that need no source (default: {DEFAULT_ANCHORLESS})")
    p.add_argument("--source-key", default="source", help="metadata key for the anchor (default: source)")
    p.add_argument("--rev-key", default="checked_rev", help="metadata key for the confirmed revision (default: checked_rev)")
    p.add_argument("--fail-on", choices=list(SEVERITY_RANK), default="error",
                   help="lowest severity that makes the exit code 1 (default: error)")
    p.add_argument("--json", action="store_true", help="print one JSON object instead of text")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = audit(args)
    except UsageError as exc:
        log(f"arch_audit: {exc}")
        return 2
    print(json.dumps(report, indent=2) if args.json else render_text(report))
    threshold = SEVERITY_RANK[args.fail_on]
    failing = any(SEVERITY_RANK[f["severity"]] >= threshold for f in report["findings"])
    return 1 if failing else 0


if __name__ == "__main__":
    sys.exit(main())
