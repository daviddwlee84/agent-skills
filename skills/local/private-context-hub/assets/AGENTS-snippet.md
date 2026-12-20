<!-- private-context-hub:agent-guidance -->
## Recall project context first

- Start with [context/README.md](context/README.md). Search the catalog
  (`search <term>`, `show <id> --depth 2`) before asking the user to repeat
  machine, repository, deployment, ownership or decision details.
- Confirm changing facts against their authority before acting: `ssh -G <alias>`
  on the machine you are on, `tailscale status`, the running version, the
  tracker. A dated observation is not a live check or an authorisation.
- Capture new durable context in the same task: user statements as `reported`,
  your inferences as `hypothesis`. Chat threads and meetings enter as a pointer
  plus the decision, never as pasted transcripts.
- Reuse stable IDs; add names to aliases. Keep conflicting evidence.
- Never store passwords, tokens, keys, raw environments or unfiltered configs.
- Run `validate` before handing off or committing changes under `context/`.
<!-- /private-context-hub:agent-guidance -->
