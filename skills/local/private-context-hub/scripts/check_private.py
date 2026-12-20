#!/usr/bin/env python3
"""Refuse to set up or extend a context hub in a repository that is not private.

Reads the `origin` remote (or --remote / --repo), asks the forge CLI for the
repository's visibility, and exits:

  0  private or internal (GitHub `gh`, GitLab `glab`)
  3  public: do not put team context here
  4  unknown: no remote, unsupported host, CLI missing or not signed in;
     pass --assume-private only after a person confirms the hosting is private

The check is read-only. It never changes visibility and never prints tokens.
Standard library only; run with `python3` or `uv run --script`.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

PRIVATE, PUBLIC, UNKNOWN = 0, 3, 4


def run(cmd: list[str], cwd: Path | None = None) -> tuple[int, str]:
    try:
        done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as error:
        return 127, str(error)
    return done.returncode, done.stdout.strip()


def parse_remote(url: str) -> tuple[str, str] | None:
    """Return (host, owner/name) for https, ssh and scp-style remotes."""
    match = re.match(r"^(?:[a-z+]+://)?(?:[^@/]+@)?([^/:]+)[:/](.+?)(?:\.git)?/?$", url.strip())
    if not match:
        return None
    return match.group(1).lower(), match.group(2)


def visibility(host: str, slug: str) -> tuple[str, str]:
    if host == "github.com" or host.startswith("github."):
        if not shutil.which("gh"):
            return "unknown", "gh CLI not installed"
        args = ["gh", "api", f"repos/{slug}", "--jq", ".visibility"]
        if host != "github.com":
            args[2:2] = ["--hostname", host]
        code, out = run(args)
        return (out.lower() or "unknown", "gh api") if code == 0 else ("unknown", "gh api failed (signed in? repo exists?)")
    if "gitlab" in host:
        if not shutil.which("glab"):
            return "unknown", "glab CLI not installed"
        code, out = run(["glab", "api", f"projects/{slug.replace('/', '%2F')}", "--hostname", host])
        if code != 0:
            return "unknown", "glab api failed"
        try:
            return json.loads(out).get("visibility", "unknown"), "glab api"
        except ValueError:
            return "unknown", "unexpected glab output"
    return "unknown", f"unsupported host {host}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", nargs="?", type=Path, default=Path.cwd(), help="repository checkout (default: cwd)")
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--repo", help="check <host>/<owner>/<name> or a remote URL instead of the checkout's remote")
    parser.add_argument("--assume-private", action="store_true", help="accept an unknown result (a person confirmed the hosting)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if args.repo:
        if "://" in args.repo or "@" in args.repo:
            url = args.repo
        elif args.repo.count("/") == 1:
            url = "https://github.com/" + args.repo
        else:
            url = "https://" + args.repo
    else:
        code, url = run(["git", "remote", "get-url", args.remote], cwd=args.path)
        if code != 0 or not url:
            url = ""
    parsed = parse_remote(url) if url else None
    if parsed:
        state, how = visibility(*parsed)
    else:
        state, how = "unknown", f"no '{args.remote}' remote" if not url else "unparseable remote"

    if state in ("private", "internal"):
        code = PRIVATE
    elif state == "public":
        code = PUBLIC
    else:
        code = PRIVATE if args.assume_private else UNKNOWN
    result = {
        "repository": f"{parsed[0]}/{parsed[1]}" if parsed else None,
        "visibility": state,
        "checked_with": how,
        "assumed_private": state not in ("private", "internal", "public") and args.assume_private,
        "ok": code == PRIVATE,
    }
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        verdict = {PRIVATE: "ok", PUBLIC: "REFUSE (public)", UNKNOWN: "UNKNOWN"}[code]
        print(f"{verdict}: {result['repository'] or '-'} visibility={state} ({how})")
        if code == UNKNOWN:
            print("Ask a person to confirm the hosting is private, then rerun with --assume-private.", file=sys.stderr)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
