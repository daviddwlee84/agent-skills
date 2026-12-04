"""Offline fixtures for scripts/arch_audit.py: throwaway git repos, no LikeC4 install needed."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "arch_audit.py"

SPEC = """
specification {
  element actor
  element system
  element service
  element datastore
}
"""


def sh(cwd: Path, *args: str) -> str:
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def commit(repo: Path, msg: str) -> str:
    sh(repo, "git", "add", "-A")
    sh(repo, "git", "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", msg)
    return sh(repo, "git", "rev-parse", "HEAD")


def init_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    sh(path, "git", "init", "-q", "-b", "main")
    return path


def run(root: Path, *args: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "--root", str(root), "--json", *args],
        capture_output=True, text=True, check=False,
    )
    payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
    return proc.returncode, payload


def checks(report: dict) -> list[tuple[str, str | None]]:
    return sorted((f["check"], f.get("element")) for f in report["findings"])


class ArchAuditTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = init_repo(Path(self.tmp.name) / "app")
        (self.root / "services" / "api").mkdir(parents=True)
        (self.root / "services" / "api" / "main.py").write_text("print('api')\n")
        (self.root / "services" / "worker").mkdir(parents=True)
        (self.root / "services" / "worker" / "run.py").write_text("print('w')\n")
        (self.root / "arch").mkdir()
        (self.root / "arch" / "spec.c4").write_text(SPEC)
        self.base = commit(self.root, "init")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write_model(self, body: str) -> None:
        (self.root / "arch" / "model.c4").write_text(textwrap.dedent(body))

    def test_clean_model_with_nested_elements_and_relationship_metadata(self) -> None:
        self.write_model(f"""
            model {{
              user = actor 'User'  // actors need no anchor
              shop = system 'Shop' {{
                api = service 'API' {{
                  metadata {{
                    source 'services/api'
                    checked_rev '{self.base}'
                  }}
                }}
                service worker 'Worker' {{
                  metadata {{
                    source 'services/worker'
                    checked_rev '{self.base}'
                  }}
                }}
                metadata {{
                  source 'services'
                  checked_rev '{self.base}'
                }}
              }}
              shop.api -> shop.worker 'enqueues' {{
                metadata {{
                  source 'does/not/matter'
                }}
              }}
            }}
        """)
        code, report = run(self.root, "--model", "arch", "--fail-on", "info")
        self.assertEqual(code, 0, report)
        self.assertEqual(report["elements"], 4)
        self.assertEqual(report["anchored"], 3)
        self.assertEqual(report["findings"], [])

    def test_stale_missing_and_unknown_rev(self) -> None:
        self.write_model(f"""
            model {{
              api = service 'API' {{
                metadata {{
                  source 'services/api'
                  checked_rev '{self.base}'
                }}
              }}
              gone = service 'Gone' {{
                metadata {{
                  source 'services/removed'
                }}
              }}
              bogus = service 'Bogus' {{
                metadata {{
                  source 'services/worker'
                  checked_rev 'deadbeefdeadbeef'
                }}
              }}
              db = datastore 'DB'
            }}
        """)
        (self.root / "services" / "api" / "main.py").write_text("print('api v2')\n")
        latest = commit(self.root, "change api")
        code, report = run(self.root, "--model", "arch")
        self.assertEqual(code, 1)
        self.assertEqual(
            checks(report),
            [("missing-anchor", "db"), ("missing-path", "gone"), ("stale", "api"), ("unknown-rev", "bogus")],
        )
        stale = next(f for f in report["findings"] if f["check"] == "stale")
        self.assertEqual(stale["latest_rev"], latest)

    def test_warn_only_passes_default_fail_on_but_not_warn(self) -> None:
        self.write_model("""
            model {
              api = service 'API' {
                metadata {
                  source 'services/api'
                }
              }
            }
        """)
        code, report = run(self.root, "--model", "arch", "--expect", "services/*")
        self.assertEqual(code, 0)
        self.assertIn(("unmapped", None), checks(report))
        self.assertIn(("unchecked", "api"), checks(report))
        code, _ = run(self.root, "--model", "arch", "--expect", "services/*", "--fail-on", "warn")
        self.assertEqual(code, 1)

    def test_multi_repo_prefix(self) -> None:
        child = init_repo(self.root / "repos" / "lib")
        (child / "pkg").mkdir()
        (child / "pkg" / "x.py").write_text("x = 1\n")
        child_rev = commit(child, "lib init")
        self.write_model(f"""
            model {{
              lib = service 'Lib' {{
                metadata {{
                  source 'lib:pkg'
                  checked_rev '{child_rev}'
                }}
              }}
              other = service 'Other' {{
                metadata {{
                  source 'nope:pkg'
                }}
              }}
            }}
        """)
        code, report = run(self.root, "--model", "arch", "--repo", "lib=repos/lib", "--expect", "lib:pkg")
        self.assertEqual(code, 1)
        self.assertEqual(checks(report), [("missing-path", "other")])

    def test_usage_errors_exit_2(self) -> None:
        code, _ = run(self.root, "--model", "missing-dir")
        self.assertEqual(code, 2)
        code, _ = run(self.root, "--model", "arch", "--repo", "bad")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
