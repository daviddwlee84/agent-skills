# Machines across a team

Several developer machines, servers and CI hosts reach each other through SSH
config, a tailnet (Tailscale), a job fleet (Longarm) or jump hosts. Each layer
has its own names, and the same box is often called differently on each
operator's laptop. The hub gives every machine **one stable ID** and records
the names each viewpoint uses; the live systems stay the authority.

## Record shape (starter schema)

```json
{
  "id": "machine.gpu-box",
  "kind": "machine",
  "name": "GPU box",
  "aliases": ["training box"],
  "description": "Shared training machine in the office rack.",
  "properties": {
    "purpose": "GPU training and large builds",
    "os": "Ubuntu 24.04",
    "ssh_aliases": {"machine.alice-laptop": "gpu", "machine.ci-runner": "acme-gpu", "*": "gpu-box"},
    "tailscale_name": "gpu-box",
    "longarm_worker": "gpu"
  }
}
```

- `ssh_aliases` maps a **viewpoint** (the machine whose `~/.ssh/config` defines
  the Host) to the alias used there; `*` is the team convention. All values
  resolve in `show`, so `show gpu` and `show acme-gpu` find the same entity.
- Relations: `machine.gpu-box --accessed_via--> machine.bastion` for jump hosts;
  `repository.billing --checked_out_on--> machine.gpu-box` for where checkouts live
  (put the path in the relation description; paths differ per machine too).
- Deployments and services link with `runs_on`, so "what runs on this box" is
  one `show machine.gpu-box --depth 1`.

## Authority (check before acting)

| Question | Authority | Hub role |
|---|---|---|
| Where does alias `gpu` go from here? | `ssh -G gpu` on the current machine | which viewpoint you are on, expected target |
| Is it on the tailnet / online? | `tailscale status` | name mapping, purpose |
| Is the worker up, what jobs run? | `longarm` / `lazylongarm` (`--json`) | which worker is which machine |
| What is it for, who owns it, what runs there? | — | the hub is the authority |

A recorded alias that `ssh -G` resolves elsewhere is a drift finding: record an
observation, do not "fix" either side silently.

## Names that do not match

- Decide a team convention (`*` key) and keep personal aliases as extra entries.
  Do not rewrite people's SSH configs to match.
- Before running anything remote, resolve on the machine you are on:
  `cat show <name>` → expected `HostName`/user → `ssh -G <alias>` → compare.
- Store host names and aliases only. Never IPs that are secret, keys, passwords
  or `IdentityFile` contents. Prefer MagicDNS names to raw tailnet IPs.

## Companions

- `longarm` / `lazylongarm` skills (install via `longarm skill`,
  `lazylongarm skill sync`): run jobs, sessions and handoffs on workers; set up
  hubs and workers over SSH. The hub records which worker is which machine and
  why it exists; Longarm reports whether it is up.
- `superproject-workspace`: which repositories exist; the hub adds where they are
  checked out.
