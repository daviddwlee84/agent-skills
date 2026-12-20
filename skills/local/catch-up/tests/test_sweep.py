"""Offline tests for catch-up's sweep.py: throwaway git repos and stub CLIs."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import sys
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sweep.py"
GIT = shutil.which("git") or "git"


def sh(*args: str, cwd: Path) -> str:
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout


class SweepTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.home = base / "home"
        self.bin = base / "bin"
        self.root = base / "work"
        for path in (self.home, self.bin, self.root):
            path.mkdir()
        tools = base / "tools"
        tools.mkdir()
        # Only these tools are visible: runners ship gh/tmux in /usr/bin, which must stay hidden.
        for name in ("git", "cat", "sh"):
            (tools / name).symlink_to(shutil.which(name) or f"/bin/{name}")
        self.env = {
            "PATH": f"{self.bin}{os.pathsep}{tools}",
            "HOME": str(self.home),
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
        }
        os.environ.update({k: v for k, v in self.env.items() if k.startswith("GIT_")})
        # remote + clone with a default branch
        remote = base / "remote.git"
        sh(GIT, "init", "-q", "--bare", "-b", "main", str(remote), cwd=base)
        self.repo = self.root / "app"
        sh(GIT, "clone", "-q", str(remote), str(self.repo), cwd=base)
        sh(GIT, "checkout", "-q", "-b", "main", cwd=self.repo)
        (self.repo / "README.md").write_text("hi\n")
        sh(GIT, "add", ".", cwd=self.repo)
        sh(GIT, "commit", "-q", "-m", "init", cwd=self.repo)
        sh(GIT, "push", "-q", "-u", "origin", "main", cwd=self.repo)
        sh(GIT, "remote", "set-head", "origin", "main", cwd=self.repo)
        # feature worktree: pushed, then one unpushed commit
        self.feature = self.root / "app-feature"
        sh(GIT, "worktree", "add", "-q", "-b", "feat/x", str(self.feature), cwd=self.repo)
        (self.feature / "x.txt").write_text("x\n")
        sh(GIT, "add", ".", cwd=self.feature)
        sh(GIT, "commit", "-q", "-m", "x", cwd=self.feature)
        sh(GIT, "push", "-q", "-u", "origin", "feat/x", cwd=self.feature)
        (self.feature / "x.txt").write_text("x2\n")
        sh(GIT, "commit", "-q", "-am", "x2", cwd=self.feature)
        # finished worktree: branch at main, nothing unique
        self.done = self.root / "app-done"
        sh(GIT, "worktree", "add", "-q", "-b", "chore/done", str(self.done), cwd=self.repo)
        # dirty file on main
        (self.repo / "notes.txt").write_text("wip\n")

    def tearDown(self):
        self.tmp.cleanup()

    def stub(self, name: str, body: str) -> None:
        path = self.bin / name
        path.write_text("#!/bin/sh\n" + textwrap.dedent(body))
        path.chmod(0o755)

    def sweep(self, *args: str) -> dict:
        done = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root), "--json", "--skip", "proc", *args],
            capture_output=True, text=True, env=self.env, timeout=120,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def row(self, report: dict, path: Path) -> dict:
        real = str(path.resolve())
        return next(r for r in report["rows"] if str(Path(r["path"]).resolve()) == real)

    def test_git_only_hints(self):
        report = self.sweep("--all")
        self.assertEqual(report["sources"]["herdr"], "missing")
        self.assertEqual(report["sources"]["gh"], "missing")
        self.assertIn("local-work", self.row(report, self.repo)["hints"])
        feature = self.row(report, self.feature)
        self.assertEqual(feature["ahead"], 1)
        self.assertIn("local-work", feature["hints"])
        self.assertIn("likely-done", self.row(report, self.done)["hints"])

    def test_idle_rows_hidden_without_all(self):
        (self.repo / "notes.txt").unlink()
        sh(GIT, "worktree", "remove", str(self.done), cwd=self.repo)
        paths = {str(Path(r["path"]).resolve()) for r in self.sweep()["rows"]}
        self.assertNotIn(str(self.repo.resolve()), paths)
        self.assertIn(str(self.feature.resolve()), paths)

    def test_herdr_and_tmux_agents_join_by_cwd(self):
        herdr = {"result": {"agents": [
            {"agent": "claude", "agent_status": "working", "cwd": str(self.feature / "sub"), "pane_id": "w:p1"},
            {"agent": "codex", "agent_status": "idle", "cwd": "/nowhere", "pane_id": "w:p2"},
        ]}}
        (self.feature / "sub").mkdir()
        self.stub("herdr", f"cat <<'EOF'\n{json.dumps(herdr)}\nEOF\n")
        self.stub("tmux", f"printf 'dev:1.0\\tcodex\\t{self.done}\\ndev:1.1\\tzsh\\t{self.repo}\\n'\n")
        report = self.sweep("--all")
        feature = self.row(report, self.feature)
        self.assertEqual([a["agent"] for a in feature["agents"]], ["claude"])
        self.assertIn("agent-busy", feature["hints"])
        self.assertEqual([a["via"] for a in self.row(report, self.done)["agents"]], ["tmux"])
        self.assertEqual(self.row(report, self.repo)["agents"], [])  # a shell pane is not an agent
        self.assertEqual([a["agent"] for a in report["agents_outside_git"]], ["codex"])

    def test_agent_history_metadata_only(self):
        project = self.home / ".claude" / "projects" / "-work-app"
        project.mkdir(parents=True)
        lines = [{"type": "mode", "sessionId": "s1"},
                 {"type": "user", "cwd": str(self.feature), "gitBranch": "feat/x", "slug": "fix-x"},
                 {"type": "last-prompt", "lastPrompt": "secret plan text"}]
        (project / "s1.jsonl").write_text("\n".join(json.dumps(l) for l in lines) + "\n")
        codex = self.home / ".codex" / "sessions" / "2026" / "01" / "02"
        codex.mkdir(parents=True)
        (codex / "rollout-a.jsonl").write_text(json.dumps(  # real session_meta lines carry ~20 KB of instructions
            {"type": "session_meta", "payload": {"id": "c1", "cwd": str(self.done), "git": {"branch": "chore/done"},
                                                 "instructions": "x" * 40000}}) + "\n")
        report = self.sweep("--all")
        sessions = self.row(report, self.feature)["sessions"]
        self.assertEqual(sessions[0]["title"], "fix-x")
        self.assertNotIn("last_prompt", sessions[0])
        self.assertNotIn("secret", json.dumps(report))
        self.assertEqual(self.row(report, self.done)["sessions"][0]["agent"], "codex")
        with_prompts = self.sweep("--all", "--prompts")
        self.assertEqual(self.row(with_prompts, self.feature)["sessions"][0]["last_prompt"], "secret plan text")

    def test_keyed_and_database_stores(self):
        import hashlib
        gemini = self.home / ".gemini" / "tmp" / hashlib.sha256(str(self.feature.resolve()).encode()).hexdigest() / "chats"
        gemini.mkdir(parents=True)
        (gemini / "session-1.json").write_text("{}")
        encoded = "--" + str(self.done.resolve()).strip("/").replace("/", "-") + "--"
        pi = self.home / ".pi" / "agent" / "sessions" / encoded
        pi.mkdir(parents=True)
        (pi / "s.jsonl").write_text("{}\n")
        db_dir = self.home / ".local" / "share" / "opencode"
        db_dir.mkdir(parents=True)
        db = sqlite3.connect(db_dir / "opencode.db")
        db.execute("create table session (id text, parent_id text, directory text, title text, time_updated integer)")
        import time
        db.execute("insert into session values ('o1', null, ?, 'Fix login', ?)", (str(self.repo), int(time.time() * 1000)))
        db.commit()
        db.close()
        report = self.sweep("--all")
        self.assertIn("opencode", report["sources"]["history"])
        self.assertEqual(report["sources"]["history_keyed"], "ok (gemini, pi)")
        self.assertEqual([s["agent"] for s in self.row(report, self.feature)["sessions"]], ["gemini"])
        self.assertEqual([s["agent"] for s in self.row(report, self.done)["sessions"]], ["pi"])
        self.assertEqual(self.row(report, self.repo)["sessions"][0]["title"], "Fix login")
        self.assertEqual(report["sessions_outside_git"], [])

    def test_agent_name_from_command_line(self):
        sys.path.insert(0, str(SCRIPT.parent))
        import sweep
        self.assertEqual(sweep.agent_name("/opt/bin/claude --resume"), "claude")
        self.assertEqual(sweep.agent_name("node /usr/lib/node_modules/@google/gemini-cli/dist/gemini.js"), "gemini")
        self.assertIsNone(sweep.agent_name("node server.js"))
        self.assertIsNone(sweep.agent_name("zsh"))

    def test_merged_pr_with_deleted_branch_is_not_local_work(self):
        sh(GIT, "push", "-q", "origin", "feat/x", cwd=self.feature)
        sh(GIT, "push", "-q", "origin", "--delete", "feat/x", cwd=self.feature)
        sh(GIT, "fetch", "-q", "--prune", cwd=self.repo)
        sh(GIT, "remote", "set-url", "origin", "https://github.com/acme/app.git", cwd=self.repo)
        prs = [{"number": 7, "headRefName": "feat/x", "state": "MERGED", "isDraft": False,
                "url": "https://github.com/acme/app/pull/7", "updatedAt": "2026-01-01T00:00:00Z", "statusCheckRollup": []}]
        self.stub("gh", f"cat <<'EOF'\n{json.dumps(prs)}\nEOF\n")
        feature = self.row(self.sweep("--all"), self.feature)
        self.assertTrue(feature.get("upstream_gone"))
        self.assertEqual(feature["pr"]["number"], 7)
        self.assertNotIn("local-work", feature["hints"])
        self.assertIn("likely-done", feature["hints"])

    def test_sweep_writes_nothing(self):
        before = sh(GIT, "status", "--porcelain=v2", "--branch", cwd=self.feature)
        index = (self.repo / ".git" / "index").stat().st_mtime_ns
        self.sweep("--all")
        self.assertEqual(before, sh(GIT, "status", "--porcelain=v2", "--branch", cwd=self.feature))
        self.assertEqual(index, (self.repo / ".git" / "index").stat().st_mtime_ns)


if __name__ == "__main__":
    unittest.main()
