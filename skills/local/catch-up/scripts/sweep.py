#!/usr/bin/env python3
"""Inventory every open line of work, read-only, for a catch-up sweep.

Collects checkouts from git (repositories under --root and their worktrees)
and, from whatever is installed: open sessions (Herdr agents, tmux panes,
zellij session names, agent CLI processes in any terminal), recent sessions
from Claude Code / Codex local stores (metadata only unless --prompts),
`dev` tasks, td issues and GitHub pull requests. Joins them by checkout path and prints
one row per checkout with signals and a provisional hint.

A hint is not a verdict: rows that matter still get a per-task catch-up
against the live base. The script never fetches, writes, switches, closes or
sends anything; Git reads use --no-optional-locks so no index refresh is
written. Remote-tracking refs are whatever the last fetch left (`cached`).

Exit codes: 0 ok (even when some sources are unavailable), 2 usage error.
Standard library only; Python 3.9+.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

SKIP_DIRS = {"node_modules", ".venv", "venv", "__pycache__", ".cache", "target", "dist", "build", ".tox"}
GIT = ["git", "--no-optional-locks"]
HINT_ORDER = ["local-work", "pr-open", "agent-busy", "likely-done", "stale", "idle"]


def run(cmd: list[str], cwd: str | None = None, timeout: int = 30) -> tuple[int, str]:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GH_PROMPT_DISABLED="1", GIT_NO_LAZY_FETCH="1")
    try:
        done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
    except (OSError, subprocess.TimeoutExpired) as error:
        return 127, str(error)
    return done.returncode, done.stdout


def git(path: str, *args: str) -> str | None:
    code, out = run([*GIT, "-C", path, *args])
    return out.strip() if code == 0 else None


# --------------------------------------------------------------- discovery
def find_repos(roots: list[Path], depth: int) -> list[str]:
    found: list[str] = []
    for root in roots:
        root = root.expanduser().resolve()
        stack = [(root, 0)]
        while stack:
            current, level = stack.pop()
            if (current / ".git").exists():
                found.append(str(current))
                if level > 0:
                    continue  # nested repos are reached through their own parent only if asked
            if level >= depth:
                continue
            try:
                children = sorted(p for p in current.iterdir() if p.is_dir() and not p.is_symlink())
            except OSError:
                continue
            for child in children:
                if child.name in SKIP_DIRS or child.name == ".git" or child.name.startswith(".") and child.name != ".worktrees":
                    continue
                stack.append((child, level + 1))
    return found


def worktrees(repo: str) -> list[str]:
    out = git(repo, "worktree", "list", "--porcelain")
    if out is None:
        return [repo]
    return [line[len("worktree "):] for line in out.splitlines() if line.startswith("worktree ")]


def toplevel(path: str) -> str | None:
    if not path or not Path(path).expanduser().is_dir():
        return None
    return git(str(Path(path).expanduser()), "rev-parse", "--show-toplevel")


# ---------------------------------------------------------------- git state
def remote_slug(url: str) -> str | None:
    match = re.match(r"^(?:[a-z+]+://)?(?:[^@/]+@)?github\.com[:/](.+?)(?:\.git)?/?$", url.strip())
    return match.group(1) if match else None


def checkout_state(path: str, now: float) -> dict:
    state: dict = {"path": path}
    status = git(path, "status", "--porcelain=v2", "--branch", "--untracked-files=normal")
    if status is None:
        state["error"] = "not a readable git checkout"
        return state
    counts = {"staged": 0, "unstaged": 0, "untracked": 0, "conflicted": 0}
    for line in status.splitlines():
        if line.startswith("# branch.head "):
            head = line.split(" ", 2)[2]
            state["branch"] = None if head == "(detached)" else head
        elif line.startswith("# branch.upstream "):
            state["upstream"] = line.split(" ", 2)[2]
        elif line.startswith("# branch.ab "):
            ahead, behind = line.split(" ")[2:4]
            state["ahead"], state["behind"] = int(ahead), -int(behind)
        elif line.startswith(("1 ", "2 ")):
            xy = line.split(" ")[1]
            counts["staged"] += xy[0] != "."
            counts["unstaged"] += xy[1] != "."
        elif line.startswith("u "):
            counts["conflicted"] += 1
        elif line.startswith("? "):
            counts["untracked"] += 1
    state.update(counts)
    state["dirty"] = any(counts.values())
    if "upstream" in state and git(path, "rev-parse", "--verify", "-q", state["upstream"]) is None:
        state["upstream_gone"] = True
    last = git(path, "log", "-1", "--format=%ct")
    if last:
        state["last_commit_days"] = round((now - int(last)) / 86400, 1)
    default = git(path, "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD")
    if default:
        state["default"] = default
        unique = git(path, "rev-list", "--count", f"{default}..HEAD")
        if unique is not None:
            state["commits_not_in_default"] = int(unique)
    url = git(path, "remote", "get-url", "origin")
    if url:
        state["repo"] = remote_slug(url) or url
    return state


# ------------------------------------------------------------ other sources
def load_json(cmd: list[str], cwd: str | None = None, timeout: int = 30):
    if not shutil.which(cmd[0]):
        return "missing", None
    code, out = run(cmd, cwd=cwd, timeout=timeout)
    if code != 0:
        return "error", None
    try:
        return "ok", json.loads(out)
    except ValueError:
        return "error", None


def herdr_agents() -> tuple[str, list[dict]]:
    status, data = load_json(["herdr", "agent", "list"], timeout=10)
    if status != "ok":
        return status, []
    agents = data.get("result", {}).get("agents", []) if isinstance(data, dict) else []
    return "ok", [
        {
            "agent": a.get("agent"),
            "status": a.get("agent_status"),
            "cwd": a.get("foreground_cwd") or a.get("cwd"),
            "title": a.get("terminal_title_stripped") or a.get("terminal_title"),
            "pane": a.get("pane_id"),
        }
        for a in agents
    ]


def dev_tasks() -> tuple[str, list[dict]]:
    exe = shutil.which("dev")
    if not exe:
        return "missing", []
    status, data = load_json([exe, "ls", "--json"], timeout=60)
    if status != "ok" or not isinstance(data, list):
        return status if status != "ok" else "error", []
    return "ok", [
        {
            "id": t.get("id"),
            "name": t.get("name"),
            "state": t.get("state"),
            "milestone": t.get("milestone"),
            "next": t.get("next") or t.get("next_action"),
            "checkout": t.get("checkout") or t.get("worktree_path") or t.get("repo_path"),
            "checkout_exists": t.get("checkout_exists"),
        }
        for t in data
    ]


def td_issues(repo_roots: list[str]) -> tuple[str, dict[str, list[dict]]]:
    if not shutil.which("td"):
        return "missing", {}
    result: dict[str, list[dict]] = {}
    for root in repo_roots:
        if not (Path(root) / ".todos").exists():
            continue
        status, data = load_json(["td", "list", "--status", "in_progress", "--status", "in_review", "--json"], cwd=root)
        if status == "ok" and isinstance(data, list) and data:
            result[root] = [{"id": i.get("id"), "title": i.get("title"), "status": i.get("status")} for i in data]
    return "ok", result


def github_prs(slugs: set[str], limit: int) -> tuple[str, dict[tuple[str, str], dict]]:
    if not shutil.which("gh"):
        return "missing", {}
    prs: dict[tuple[str, str], dict] = {}
    for slug in sorted(slugs):
        status, data = load_json(
            ["gh", "pr", "list", "--repo", slug, "--author", "@me", "--state", "all", "--limit", str(limit),
             "--json", "number,headRefName,state,isDraft,url,updatedAt,statusCheckRollup"],
            timeout=30,
        )
        if status != "ok":
            return status, prs
        for pr in data or []:
            key = (slug, pr["headRefName"])
            if key in prs and prs[key]["state"] == "OPEN":
                continue  # an open PR outranks older closed ones on the same branch
            checks = pr.get("statusCheckRollup") or []
            conclusions = {(c.get("conclusion") or c.get("state") or "PENDING").upper() for c in checks}
            ci = "none" if not checks else "failing" if conclusions & {"FAILURE", "ERROR", "TIMED_OUT", "CANCELLED"} \
                else "pending" if conclusions & {"PENDING", "IN_PROGRESS", "QUEUED", ""} else "passing"
            prs[key] = {"number": pr["number"], "state": pr["state"], "draft": pr.get("isDraft"),
                        "url": pr["url"], "ci": ci, "updated": pr.get("updatedAt")}
    return "ok", prs


# Agent CLIs recognised by executable or script name; extend with --agent-name.
AGENT_COMMANDS = {
    "claude", "codex", "opencode", "gemini", "copilot", "cursor-agent", "pi", "omp", "grok", "aider",
    "amp", "crush", "qwen", "kimi", "goose", "droid", "kiro-cli", "auggie", "cline", "cn", "antigravity",
}


def tmux_panes() -> tuple[str, list[dict]]:
    if not shutil.which("tmux"):
        return "missing", []
    code, out = run(["tmux", "list-panes", "-a", "-F",
                     "#{session_name}:#{window_index}.#{pane_index}\t#{pane_current_command}\t#{pane_current_path}"], timeout=10)
    if code != 0:
        return "no server", []
    panes = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) == 3:
            panes.append({"agent": parts[1] if parts[1] in AGENT_COMMANDS else None, "command": parts[1],
                          "status": "running", "cwd": parts[2], "pane": f"tmux:{parts[0]}", "via": "tmux"})
    return "ok", panes


def zellij_sessions() -> tuple[str, list[str]]:
    """Zellij does not expose pane working directories without attaching; list names only."""
    if not shutil.which("zellij"):
        return "missing", []
    code, out = run(["zellij", "list-sessions", "--no-formatting"], timeout=10)
    if code != 0 or "No active zellij sessions" in out:
        return "none", []
    return "ok", [line.split()[0] for line in out.splitlines() if line.strip()]


LAUNCHERS = {"node", "bun", "deno", "python", "python3"}


def agent_name(args: str) -> str | None:
    """Agent CLI name from a command line; for node/bun/python launchers, the script that follows."""
    words = args.split()
    names = [Path(w).name.removesuffix(".js").removesuffix(".mjs").removesuffix(".py") for w in words[:2]]
    if not names:
        return None
    name = names[1] if names[0] in LAUNCHERS and len(names) > 1 else names[0]
    return name if name in AGENT_COMMANDS else None


def agent_processes() -> tuple[str, list[dict]]:
    """Agent CLIs running in any terminal (with or without a multiplexer), by process name."""
    code, out = run(["ps", "-axo", "pid=,args="], timeout=10)
    if code != 0:
        return "error", []
    found = []
    for line in out.splitlines():
        pid, _, args = line.strip().partition(" ")
        name = agent_name(args)
        if not name:
            continue
        cwd = None
        proc = Path(f"/proc/{pid}/cwd")
        if proc.exists():
            try:
                cwd = os.readlink(proc)
            except OSError:
                cwd = None
        elif shutil.which("lsof"):
            code, lsof = run(["lsof", "-a", "-d", "cwd", "-p", pid, "-Fn"], timeout=10)
            cwd = next((l[1:] for l in lsof.splitlines() if l.startswith("n")), None) if code == 0 else None
        found.append({"agent": name, "status": "running", "cwd": cwd, "pane": f"pid:{pid}", "via": "process"})
    return "ok", found


def read_edges(path: Path, size: int = 65536) -> tuple[list[str], list[str]]:
    with path.open("rb") as stream:
        head = stream.read(size).decode("utf-8", "ignore").splitlines()
        stream.seek(0, os.SEEK_END)
        end = stream.tell()
        stream.seek(max(0, end - size))
        tail = stream.read().decode("utf-8", "ignore").splitlines()
    return head[:-1] if len(head) > 1 else head, tail[1:] if end > size else tail


def recent_files(base: Path, pattern: str, days: float, now: float) -> list[Path]:
    if not base.is_dir():
        return []
    cutoff = now - days * 86400
    out = []
    for path in base.glob(pattern):
        try:
            if path.stat().st_mtime >= cutoff:
                out.append(path)
        except OSError:
            continue
    return out


def _days(now: float, mtime: float) -> float:
    return round((now - mtime) / 86400, 1)


def history_claude(days: float, now: float, prompts: bool, checkouts: list[str]) -> list[dict] | None:
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")) / "projects"
    if not base.is_dir():
        return None
    sessions = []
    for path in recent_files(base, "*/*.jsonl", days, now):
        head, tail = read_edges(path)
        info: dict = {"agent": "claude", "session": path.stem}
        for line in head + tail:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            for key, field in (("cwd", "cwd"), ("gitBranch", "branch"), ("slug", "title")):
                if record.get(key):
                    info[field] = record[key]
            if prompts and record.get("lastPrompt"):
                info["last_prompt"] = str(record["lastPrompt"])[:120]
        if info.get("cwd"):
            sessions.append(info | {"updated_days": _days(now, path.stat().st_mtime)})
    return sessions


def history_codex(days: float, now: float, prompts: bool, checkouts: list[str]) -> list[dict] | None:
    base = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "sessions"
    if not base.is_dir():
        return None
    sessions = []
    for path in recent_files(base, "*/*/*/*.jsonl", days, now):
        with path.open("rb") as stream:  # session_meta is the first line and can exceed tens of KB
            head = [stream.readline(4 << 20).decode("utf-8", "ignore") for _ in range(3)]
        for line in head:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if record.get("type") == "session_meta":
                payload = record.get("payload", {})
                git_info = payload.get("git") or {}
                sessions.append({"agent": "codex", "session": payload.get("id") or path.stem, "cwd": payload.get("cwd"),
                                 "branch": git_info.get("branch"), "updated_days": _days(now, path.stat().st_mtime)})
                break
    return sessions


def history_opencode(days: float, now: float, prompts: bool, checkouts: list[str]) -> list[dict] | None:
    base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "opencode" / "opencode.db"
    if not base.is_file():
        return None
    import sqlite3

    try:
        db = sqlite3.connect(f"file:{base}?mode=ro", uri=True, timeout=2)
        rows = db.execute(
            "select id, directory, title, time_updated from session where time_updated >= ? and parent_id is null",
            (int((now - days * 86400) * 1000),),
        ).fetchall()
        db.close()
    except sqlite3.Error:
        return []
    return [{"agent": "opencode", "session": sid, "cwd": cwd, "title": title,
             "updated_days": _days(now, updated / 1000)} for sid, cwd, title, updated in rows if cwd]


def _path_keys(checkouts: list[str]) -> list[str]:
    """Checkouts plus their parents: an agent may have been started one level up."""
    keys = set()
    for path in checkouts:
        current = Path(path)
        for _ in range(3):
            keys.add(str(current))
            current = current.parent
    return sorted(keys)


def history_gemini(days: float, now: float, prompts: bool, checkouts: list[str]) -> list[dict] | None:
    """Gemini CLI keys project dirs by sha256(cwd): match by hashing known checkouts."""
    import hashlib

    base = Path.home() / ".gemini" / "tmp"
    if not base.is_dir():
        return None
    by_hash = {hashlib.sha256(p.encode()).hexdigest(): p for p in _path_keys(checkouts)}
    sessions = []
    for chat in recent_files(base, "*/chats/*.json", days, now):
        cwd = by_hash.get(chat.parent.parent.name)
        if cwd:
            sessions.append({"agent": "gemini", "session": chat.stem, "cwd": cwd,
                             "updated_days": _days(now, chat.stat().st_mtime)})
    return sessions


def history_pi(days: float, now: float, prompts: bool, checkouts: list[str]) -> list[dict] | None:
    """Pi keys session dirs by '--' + path with '/' as '-' + '--': match by encoding known checkouts."""
    base = Path(os.environ.get("PI_CODING_AGENT_DIR", Path.home() / ".pi" / "agent")) / "sessions"
    if not base.is_dir():
        return None
    by_key = {"--" + p.strip("/").replace("/", "-") + "--": p for p in _path_keys(checkouts)}
    sessions = []
    for path in recent_files(base, "*/*.jsonl", days, now):
        cwd = by_key.get(path.parent.name)
        if cwd:
            sessions.append({"agent": "pi", "session": path.stem, "cwd": cwd,
                             "updated_days": _days(now, path.stat().st_mtime)})
    return sessions


# Stores whose sessions record their own cwd, then stores keyed by an encoding of it.
HISTORY_DIRECT = {"claude": history_claude, "codex": history_codex, "opencode": history_opencode}
HISTORY_KEYED = {"gemini": history_gemini, "pi": history_pi}


def agent_history(adapters: dict, days: float, now: float, prompts: bool, checkouts: list[str]) -> tuple[str, list[dict]]:
    found, sessions = [], []
    for name, adapter in adapters.items():
        try:
            result = adapter(days, now, prompts, checkouts)
        except (OSError, ValueError):
            result = []
        if result is not None:
            found.append(name)
            sessions.extend(result)
    return ("ok (" + ", ".join(found) + ")") if found else "missing", sessions


# -------------------------------------------------------------------- hints
def hints(row: dict, stale_days: float) -> list[str]:
    out = []
    pr = row.get("pr") or {}
    agent_busy = any(a.get("status") not in (None, "idle", "done", "unknown") for a in row.get("agents", []))
    # A merged PR whose branch was deleted leaves "upstream gone" plus squashed commits; that alone is not unique work.
    unpushed_gone = row.get("upstream_gone") and row.get("commits_not_in_default", 0) > 0 and pr.get("state") != "MERGED"
    if row.get("dirty") or row.get("ahead", 0) > 0 or unpushed_gone:
        out.append("local-work")
    if pr.get("state") == "OPEN":
        out.append("pr-open")
    if agent_busy:
        out.append("agent-busy")
    if not row.get("dirty") and row.get("ahead", 0) == 0 and (
        pr.get("state") in ("MERGED", "CLOSED") or (row.get("branch") and row.get("commits_not_in_default") == 0
                                                     and row.get("default", "").split("/", 1)[-1] != row.get("branch"))
    ):
        out.append("likely-done")
    if row.get("last_commit_days", 0) >= stale_days and "pr-open" not in out:
        out.append("stale")
    return out or ["idle"]


def collect(args: argparse.Namespace) -> dict:
    now = time.time()
    sources: dict[str, str] = {}
    repos = find_repos(args.root, args.depth)
    checkouts: dict[str, dict] = {}

    def add(path: str | None, origin: str) -> str | None:
        top = toplevel(path) if path else None
        if top and top not in checkouts:
            checkouts[top] = {"found_by": origin}
        return top

    for repo in repos:
        for tree in worktrees(repo):
            add(tree, "git")
    sources["git"] = f"ok ({len(repos)} repositories)"

    agents: list[dict] = []
    tasks: list[dict] = []
    history: list[dict] = []
    zellij: list[str] = []
    if "herdr" not in args.skip:
        sources["herdr"], found = herdr_agents()
        agents += [a | {"via": "herdr"} for a in found]
    if "tmux" not in args.skip:
        sources["tmux"], found = tmux_panes()
        agents += [a for a in found if a["agent"]]
    if "zellij" not in args.skip:
        sources["zellij"], zellij = zellij_sessions()
    if "proc" not in args.skip:
        sources["proc"], found = agent_processes()
        # A process already seen through a multiplexer pane in the same cwd is the same session.
        seen = {(a.get("agent"), a.get("cwd")) for a in agents}
        agents += [a for a in found if (a["agent"], a["cwd"]) not in seen]
    if "history" not in args.skip:
        sources["history"], history = agent_history(HISTORY_DIRECT, args.history_days, now, args.prompts, [])
    if "dev" not in args.skip:
        sources["dev"], tasks = dev_tasks()
    for agent in agents:
        agent["checkout"] = add(agent["cwd"], "herdr")
    for item in history:
        item["checkout"] = add(item.get("cwd"), "history")
    for task in tasks:
        task["checkout_resolved"] = add(task["checkout"], "dev") if task.get("checkout_exists", True) else None
    if "history" not in args.skip:
        status, keyed = agent_history(HISTORY_KEYED, args.history_days, now, args.prompts, list(checkouts))
        if status != "missing":
            sources["history_keyed"] = status
        for item in keyed:
            item["checkout"] = add(item["cwd"], "history")
        history += keyed

    rows = []
    for path, meta in sorted(checkouts.items()):
        row = {**meta, **checkout_state(path, now)}
        row["agents"] = [a for a in agents if a.get("checkout") == path]
        row["tasks"] = [t for t in tasks if t.get("checkout_resolved") == path]
        row["sessions"] = sorted((h for h in history if h.get("checkout") == path), key=lambda h: h["updated_days"])
        rows.append(row)
    orphan_tasks = [t for t in tasks if not t.get("checkout_resolved")]
    sessions_outside = sorted((h for h in history if not h.get("checkout")), key=lambda h: h["updated_days"])
    homeless_agents = [a for a in agents if not a.get("checkout")]

    if "td" not in args.skip:
        sources["td"], issues = td_issues([r["path"] for r in rows])
        for row in rows:
            row["td"] = issues.get(row["path"], [])
    if "gh" not in args.skip:
        slugs = {r["repo"] for r in rows if r.get("repo") and "/" in r["repo"] and not r["repo"].startswith(("http", "git@", "/"))
                 and r.get("branch") and r.get("branch") != r.get("default", "").split("/", 1)[-1]}
        sources["gh"], prs = github_prs(slugs, args.pr_limit)
        for row in rows:
            if row.get("repo") and row.get("branch"):
                row["pr"] = prs.get((row["repo"], row["branch"]))

    for row in rows:
        row["hints"] = hints(row, args.stale_days)
    rows.sort(key=lambda r: (min(HINT_ORDER.index(h) for h in r["hints"]), r.get("last_commit_days") or 0))
    if not args.all:
        rows = [r for r in rows if r["hints"] != ["idle"] or r["agents"] or r["tasks"] or r["sessions"]]
    return {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "note": "hints are provisional; remote-tracking refs are cached from the last fetch",
        "sources": sources,
        "rows": rows,
        "tasks_without_checkout": orphan_tasks,
        "agents_outside_git": homeless_agents,
        "zellij_sessions": zellij,
        "sessions_outside_git": sessions_outside,
    }


def short(path: str) -> str:
    home = str(Path.home())
    return "~" + path[len(home):] if path.startswith(home) else path


def text(report: dict) -> str:
    lines = [f"sources: {', '.join(f'{k}={v}' for k, v in report['sources'].items())}"]
    for row in report["rows"]:
        bits = []
        if row.get("dirty"):
            bits.append(f"dirty s{row['staged']}/u{row['unstaged']}/?{row['untracked']}")
        if row.get("ahead"):
            bits.append(f"ahead {row['ahead']}")
        if row.get("upstream_gone"):
            bits.append("upstream gone")
        if row.get("pr"):
            pr = row["pr"]
            bits.append(f"PR #{pr['number']} {pr['state'].lower()}{' draft' if pr.get('draft') else ''} ci={pr['ci']}")
            if pr["state"] == "MERGED" and row.get("upstream_gone"):
                bits.append("branch deleted after merge")
        grouped: dict[str, int] = {}
        for agent in row["agents"]:
            key = f"{agent['agent']}:{agent['status']}@{agent.get('via', '?')}"
            grouped[key] = grouped.get(key, 0) + 1
        bits.extend(key + (f"×{n}" if n > 1 else "") for key, n in grouped.items())
        for task in row["tasks"]:
            bits.append(f"dev {task['state']}" + (f" next: {task['next']}" if task.get("next") else ""))
        if row["sessions"]:
            latest = row["sessions"][0]
            bits.append(f"{len(row['sessions'])} recent session(s), last {latest['agent']} {latest['updated_days']:g}d"
                        + (f" \"{latest['title']}\"" if latest.get("title") else ""))
        if row.get("td"):
            states: dict[str, int] = {}
            for issue in row["td"]:
                states[issue["status"]] = states.get(issue["status"], 0) + 1
            bits.append("td " + ", ".join(f"{n} {s}" for s, n in sorted(states.items())))
        if "last_commit_days" in row:
            bits.append(f"{row['last_commit_days']:g}d")
        lines.append(f"[{','.join(row['hints'])}] {short(row['path'])} ({row.get('branch') or 'detached'}) " + "; ".join(bits))
    for task in report["tasks_without_checkout"]:
        lines.append(f"[task-no-checkout] dev {task['id']} {task['state']}")
    if report["sessions_outside_git"]:
        per: dict[str, int] = {}
        for item in report["sessions_outside_git"]:
            per[item["agent"]] = per.get(item["agent"], 0) + 1
        newest = report["sessions_outside_git"][0]
        lines.append(f"[sessions-outside-git] {', '.join(f'{a}×{n}' for a, n in sorted(per.items()))}; newest {newest['agent']} "
                     f"{newest['updated_days']:g}d in {short(newest.get('cwd') or '?')}")
    if report["zellij_sessions"]:
        lines.append(f"[zellij] sessions (pane cwd not exposed): {', '.join(report['zellij_sessions'])}")
    for agent in report["agents_outside_git"]:
        lines.append(f"[agent-outside-git] {agent['agent']}:{agent['status']} {short(agent['cwd'] or '?')} {agent.get('title') or ''}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, action="append", help="directory to scan for repositories (repeatable; default: cwd)")
    parser.add_argument("--depth", type=int, default=3, help="directory depth below each root (default 3)")
    parser.add_argument("--skip", action="append", default=[], choices=["herdr", "tmux", "zellij", "proc", "history", "dev", "td", "gh"], help="skip a source (repeatable)")
    parser.add_argument("--stale-days", type=float, default=14)
    parser.add_argument("--history-days", type=float, default=3, help="agent session stores: look back N days (default 3)")
    parser.add_argument("--prompts", action="store_true", help="include each checkout's last prompt (first 120 chars)")
    parser.add_argument("--pr-limit", type=int, default=50, help="PRs per repository to read (default 50)")
    parser.add_argument("--all", action="store_true", help="include idle checkouts with no agent or task")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--agent-name", action="append", default=[], help="extra agent CLI name to detect in processes and tmux panes")
    args = parser.parse_args(argv)
    args.root = args.root or [Path.cwd()]
    AGENT_COMMANDS.update(args.agent_name)
    if not shutil.which("git"):
        print("git is required", file=sys.stderr)
        return 2
    report = collect(args)
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else text(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
