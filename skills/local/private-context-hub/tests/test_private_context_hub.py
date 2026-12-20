"""Offline tests for private-context-hub scripts.

context_catalog.py needs jsonschema, so it runs through `uv run --script`;
the suite skips those cases when uv is absent. check_private.py is stdlib.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
CATALOG = SKILL / "scripts" / "context_catalog.py"
PRIVATE = SKILL / "scripts" / "check_private.py"
SCHEMA = SKILL / "assets" / "schema.starter.json"
UV = shutil.which("uv")
UV_BIN = UV or "uv"
sys.path.insert(0, str(SKILL / "scripts"))
import check_private  # noqa: E402

HEAD = {"$schema": "../schema.json", "schema_version": 1}


def entity(identity, kind, name, aliases=(), properties=None):
    return {**HEAD, "id": identity, "record_type": "entity", "kind": kind, "name": name,
            "aliases": list(aliases), "description": f"{name} (fixture)",
            "properties": properties or {}, "evidence": ["evidence.kickoff-notes"],
            "reviewed_on": "2026-01-05"}


def relation(identity, src, predicate, dst):
    return {**HEAD, "id": identity, "record_type": "relation", "from": src,
            "predicate": predicate, "to": dst, "description": "fixture",
            "evidence": ["evidence.kickoff-notes"], "reviewed_on": "2026-01-05"}


def build_catalog(root: Path) -> Path:
    base = root / "context"
    for name in ("entities", "relations", "observations", "evidence"):
        (base / name).mkdir(parents=True)
    shutil.copy(SCHEMA, base / "schema.json")
    (root / "notes").mkdir()
    (root / "notes" / "kickoff.md").write_text("# Kickoff\n", encoding="utf-8")
    records = {
        "evidence": [{**HEAD, "id": "evidence.kickoff-notes", "record_type": "evidence",
                      "title": "Kickoff notes", "collected_on": "2026-01-05",
                      "source": {"kind": "file", "path": "notes/kickoff.md"}, "data": {}}],
        "entities": [
            entity("organization.acme", "organization", "Acme", ["ACME"]),
            entity("team.platform", "team", "Platform team", ["platform"]),
            entity("project.billing", "project", "Billing", ["billing-api"]),
            entity("role.oncall", "role", "On-call engineer", ["platform"], {"handles": ["@pager"]}),
            entity("machine.gpu-box", "machine", "GPU box", [], {"purpose": "training", "ssh_aliases": {"machine.laptop": "gpu", "*": "acme-gpu"}, "tailscale_name": "gpu-box"}),
            entity("machine.laptop", "machine", "Laptop", [], {"purpose": "operator"}),
            entity("channel.billing-dev", "channel", "#billing-dev", [], {"platform": "slack", "audience": "team"}),
        ],
        "relations": [
            relation("relation.billing-owned-by-platform", "project.billing", "owned_by", "team.platform"),
            relation("relation.platform-member-of-acme", "team.platform", "member_of", "organization.acme"),
            relation("relation.gpu-via-laptop", "machine.gpu-box", "accessed_via", "machine.laptop"),
            relation("relation.billing-discussed-in", "project.billing", "discussed_in", "channel.billing-dev"),
        ],
        "observations": [
            {**HEAD, "id": "observation.billing-freeze-20260110", "record_type": "observation",
             "title": "Release freeze", "topic": "billing-release", "subject_ids": ["project.billing"],
             "status": "hypothesis", "observed_on": "2026-01-10", "summary": "Freeze may slip",
             "values": {}, "evidence": ["evidence.kickoff-notes"]},
        ],
    }
    for folder, items in records.items():
        for item in items:
            (base / folder / f"{item['id']}.json").write_text(json.dumps(item), encoding="utf-8")
    return root


def cli(root: Path, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([UV_BIN, "run", "-q", "--script", str(CATALOG), "--root", str(root), *args],
                          capture_output=True, text=True, input=stdin, timeout=180)


@unittest.skipUnless(UV, "uv is required to run context_catalog.py")
class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = build_catalog(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_valid_fixture(self):
        done = cli(self.root, "validate", "--json")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        result = json.loads(done.stdout)
        self.assertEqual(result["counts"]["entity"], 7)
        self.assertTrue(any("ambiguous alias platform" in w for w in result["warnings"]))

    def test_illegal_endpoint_fails(self):
        bad = relation("relation.bad", "channel.billing-dev", "owned_by", "team.platform")
        (self.root / "context/relations/relation.bad.json").write_text(json.dumps(bad), encoding="utf-8")
        done = cli(self.root, "validate", "--json")
        self.assertEqual(done.returncode, 1)
        self.assertIn("illegal from kind channel", done.stdout)

    def test_missing_evidence_file_fails(self):
        (self.root / "notes/kickoff.md").unlink()
        self.assertEqual(cli(self.root, "validate").returncode, 1)

    def test_ambiguous_name_exits_2(self):
        done = cli(self.root, "show", "platform")
        self.assertEqual(done.returncode, 2)
        self.assertEqual(len(json.loads(done.stdout)["candidates"]), 2)

    def test_alias_property_resolves(self):
        done = cli(self.root, "show", "@pager", "--json")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(json.loads(done.stdout)["root"], "role.oncall")

    def test_viewpoint_ssh_alias_resolves(self):
        for name in ("gpu", "acme-gpu", "gpu-box"):
            done = cli(self.root, "show", name, "--json")
            self.assertEqual(json.loads(done.stdout)["root"], "machine.gpu-box", name)

    def test_show_follows_edges(self):
        done = cli(self.root, "show", "billing-api", "--depth", "1", "--json")
        ids = {e["id"] for e in json.loads(done.stdout)["entities"]}
        self.assertEqual(ids, {"project.billing", "team.platform", "channel.billing-dev"})

    def test_stats_flags_old_hypothesis(self):
        done = cli(self.root, "stats", "--today", "2026-03-01")
        result = json.loads(done.stdout)
        self.assertEqual(result["open_hypotheses_older_than_30d"], ["observation.billing-freeze-20260110"])

    def test_intake_draft_prints_and_writes(self):
        summary = (
            "---\ntitle: Billing sync\ndate: 2026-02-03\n---\n"
            "## Decisions\n- Ship v2 behind a flag\n- Keep v1 until March\n"
            "## Action items\n- [ ] Platform drafts the rollout\n"
        )
        args = ["intake", "-", "--source", "meeting:plaud/abc123", "--subject", "project.billing",
                "--topic", "billing-release"]
        done = cli(self.root, *args, stdin=summary)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        evidence, observation = json.loads(done.stdout)
        self.assertEqual(observation["status"], "reported")
        self.assertEqual(observation["observed_on"], "2026-02-03")
        self.assertEqual(evidence["data"]["decisions"], ["Ship v2 behind a flag", "Keep v1 until March"])
        self.assertNotIn("excerpt", evidence["data"])
        self.assertFalse(list((self.root / "context/observations").glob("*billing-sync*")))
        done = cli(self.root, *args, "--write", stdin=summary)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(cli(self.root, "validate").returncode, 0)

    def test_intake_rejects_unknown_subject(self):
        done = cli(self.root, "intake", "-", "--source", "chat:slack/p123", "--subject", "project.nope",
                   "--topic", "x", stdin="# Note\nbody\n")
        self.assertEqual(done.returncode, 1)
        self.assertIn("unknown subject", done.stdout)

    def test_init_refuses_existing(self):
        done = cli(self.root, "init")
        self.assertEqual(done.returncode, 1)
        with tempfile.TemporaryDirectory() as fresh:
            done = subprocess.run([UV_BIN, "run", "-q", "--script", str(CATALOG), "--root", fresh, "init"],
                                  capture_output=True, text=True, timeout=180)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertTrue((Path(fresh) / "context/schema.json").is_file())
            self.assertEqual(cli(Path(fresh), "validate").returncode, 0)


class PrivateCheckTests(unittest.TestCase):
    def test_parse_remotes(self):
        self.assertEqual(check_private.parse_remote("git@github.com:acme/hub.git"), ("github.com", "acme/hub"))
        self.assertEqual(check_private.parse_remote("https://gitlab.example.com/a/b/c.git"),
                         ("gitlab.example.com", "a/b/c"))
        self.assertEqual(check_private.parse_remote("ssh://git@github.com/acme/hub"), ("github.com", "acme/hub"))

    def test_unknown_host_needs_assumption(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "init", "-q", tmp], check=True)
            subprocess.run(["git", "-C", tmp, "remote", "add", "origin", "https://git.example.org/acme/hub.git"], check=True)
            self.assertEqual(check_private.main([tmp]), check_private.UNKNOWN)
            self.assertEqual(check_private.main([tmp, "--assume-private"]), check_private.PRIVATE)


if __name__ == "__main__":
    unittest.main()
