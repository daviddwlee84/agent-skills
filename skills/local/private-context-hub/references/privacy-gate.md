# Privacy gate

## Why the hub must be private

The catalog's value is the specific: which machine runs what, who is
responsible, what was decided in a meeting, which customer a deployment serves.
None of that belongs on a public page, and git history keeps it after deletion.

`scripts/check_private.py` reads the checkout's remote and asks the forge:

| Exit | Meaning | Action |
|---|---|---|
| 0 | `private` or `internal` | proceed |
| 3 | `public` | stop; tell the user; suggest a separate private repo |
| 4 | unknown (self-hosted host, no remote, CLI missing/not signed in) | ask the user; rerun with `--assume-private` after they confirm |

It supports GitHub (`gh`) and GitLab (`glab`), is read-only and never changes visibility.

Re-run it when the remote changes or a fork is created. A private repo whose
fork is public is a public repo.

## Never in the catalog

- Passwords, tokens, API keys, private keys, cookies, session IDs.
- Raw environment dumps, full config files, unfiltered logs.
- Personal contact details, HR or performance notes, health information.
- Verbatim meeting transcripts and chat exports.

Store references instead: the secret manager path, the env var name, the config
file path in its own repo, the permalink.

## Denylist for derived outputs

When anything derived from the hub leaves it (a docs site, a bot's team-tier
answer, a public PR in another repo), keep a denylist of private strings and
check the output against it. Build the list from the catalog itself (machine
names and aliases, customer names, internal hostnames). Treat a hit as a blocker.

## Mixed repositories

If the work repo is public, put the hub in a separate private repo (a
superproject or a sibling) and link from it to the public code. Do not place
`context/` in the public repo with a `.gitignore`: ignored files still end up in
archives, screenshots and copied directories.
