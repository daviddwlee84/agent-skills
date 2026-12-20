# Routing and scale

## Scale ladder

| Scale | Typical shape | Use |
|---|---|---|
| Solo, weeks | one repo, one machine | `project-knowledge-harness` only |
| Multi-repo tooling, no shared ops context | a superproject of tools/libraries; facts live in each repo | `superproject-workspace` only |
| Solo, months, several machines | a few repos and boxes | + this hub for machines and decisions |
| Team, months to a year | repos, machines, chat, meetings, tracker | hub + companions below |
| Organisation | many teams, vendor work graph | one hub per team or product; link hubs, do not merge them |

## Companions

Each companion is optional. The hub never imports or calls a companion's files;
it only tells the agent when to use one. Check your own skill list; if a skill
is missing, use the fallback in SKILL.md and name the skill to the user once.
Recommend by name; leave installing to the user.

| Skill | Use it for | Boundary with the hub |
|---|---|---|
| `project-knowledge-harness` | `TODO.md`, `backlog/`, `pitfalls/` | TODO lines link to observations instead of restating them |
| `experiment-knowledge-harness` | research ledger, experiment reports | findings referenced by observation evidence |
| `agent-history-hygiene` | committing transcripts and plans safely | transcripts are evidence of kind `transcript` |
| `superproject-workspace` | several repositories under one root | repositories as entities; gitlinks stay the superproject's job |
| `living-architecture` | LikeC4 model with views and audit | the model draws systems; the hub records facts and decisions about them |
| `zensical-site-bootstrap` | a docs site for people | site pages link to records; publishing a site of private content needs a private host |
| `forge-native-dev` | issues as the shared backlog | issue keys as tracker evidence |
| `longarm`, `lazylongarm` | run work on, and set up, other machines | worker names recorded on machine entities |

Install, one at a time:

```bash
npx skills@latest add daviddwlee84/agent-skills/skills --skill private-context-hub
npx skills@latest add daviddwlee84/agent-skills/skills --skill project-knowledge-harness
```

Claude Code / Codex plugin install of the workspace combo
(`superproject-workspace`, `living-architecture`, `private-context-hub`):

```bash
git clone https://github.com/daviddwlee84/agent-skills.git
claude plugin marketplace add ./agent-skills/skills
claude plugin install 07-workspace-architecture@daviddwlee84-skills
# Codex: codex plugin marketplace add ./agent-skills/skills
#        codex plugin add 07-workspace-architecture@daviddwlee84-skills
```

Longarm skills ship with their tools: `longarm skill` and `lazylongarm skill sync`.
