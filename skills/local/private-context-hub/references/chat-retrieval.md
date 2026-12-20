# Chat retrieval over the hub

Teams increasingly ask questions where they already talk: a Discord or Slack
bot, Microsoft 365 Copilot with Work IQ in Teams. All of them retrieve from a
work graph and answer into a shared channel. The hub can be that graph for a
self-hosted bot. The hard part is not retrieval; it is that **everyone in the
channel reads the answer**.

## Comparison

| | Self-hosted bot over the hub | Slack AI / Slack bot | Microsoft Work IQ (Copilot) |
|---|---|---|---|
| Knowledge | private repo (catalog, docs) + read-only tools | Slack messages, canvases, connected apps | mail, meetings, chats, files, org graph |
| Permissions | you design tiers | per Slack workspace/channel | per-user Microsoft 365 permissions |
| Structure | typed entities/relations/observations | messages and files | inferred graph |
| Fits | small teams, custom data, own models | Slack-centred teams | Microsoft 365 organisations |

A vendor work graph and the hub can coexist: let the vendor search chat and mail;
keep decisions, machines and deployments in the hub, and link between them.

## Pattern for a self-hosted bot

1. **Read-only.** Tools search and show records, read docs and query bounded
   data. No restarts, config edits, deploys or messages on someone's behalf.
2. **Tiers by audience, fixed per session.** For example `team` (channels that
   may include guests or customers), `core` (members who already read the
   underlying systems), `private` (the owner). Decide the tier from where the
   answer will be posted, not from who asked.
3. **Build knowledge from the private repo**, per tier: generate the facts a tier
   may see from a checkout, together with a **denylist** of private strings
   (hosts, customer names, account IDs) that must never appear in lower-tier
   output. Check outputs against the denylist before posting.
4. **Enforce on the server, not in the prompt.** The tools service checks a
   signed tier token on every call; lower tiers get no file, shell or code tools.
   A model instruction is not a boundary.
5. **Cite records.** Answers name observation IDs and dates so readers can tell a
   dated observation from a live check.
6. **Write back through review.** When a thread reaches a decision, the bot drafts
   an intake (see `source-intake.md`) into a review queue; a person merges it.
7. **Evaluate.** Keep golden questions with known answers per tier, including
   questions whose correct answer is a refusal.

## Chat history as a source

Chat platforms keep the full history; the bot can search it through a read-only
connector (an MCP server over the platform API). Do not mirror whole channels into
the repo. Record decisions with permalinks; the platform remains the place to
reread the discussion.

## Gotchas

- Threads get forwarded and channels get new members; a `core` answer pasted into
  a `team` channel leaks. Keep tiers conservative.
- Redaction by regex misses paraphrases. The denylist catches strings; tiered
  knowledge (never giving the lower tier the fact) is what actually prevents leaks.
- Bot tokens and signing keys live in the deployment's secret store, never in the hub.
