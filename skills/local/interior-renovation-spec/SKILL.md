---
name: interior-renovation-spec
description: "Plan a home or room renovation as design-as-code: a decision log, one YAML spec as the single source of truth for dimensions and layout, precise 2D drawings, rule checks, and a 3D view (Sweet Home 3D, optionally Blender) that is never edited by hand. Use when the user plans a kitchen, bathroom, wardrobe or whole-house renovation, wants to record design ideas and decisions, measure a room, compare layout variants, check ergonomics and clearances, set up Sweet Home 3D or Blender MCP, or prepare drawings and open questions for a contractor or custom-cabinet maker."
---

# interior-renovation-spec

A working method for designing your own home renovation with an agent,
without operating CAD by hand. The conversation produces **decisions**,
decisions land in **one YAML spec**, and everything you look at (2D plans,
elevations, MEP plans, check reports, 3D models, renders) is **generated**
from that spec. Distilled from a real kitchen project and generalized to the
whole house.

```text
conversation ─▶ decision log (AGENTS.md) ─▶ spec/*.yaml  (single source of truth)
                                              ├─▶ render ─▶ 2D plan / elevations / MEP + check report
                                              └─▶ sync   ─▶ 3D viewer (SH3D) ─▶ renders (SH3D or Blender)
                                                                  │
                     contractor handoff ◀── out/<variant>/index.html + open-questions list
```

This skill is **methodology only**: it ships conventions, checklists, rule
tables, and templates — not a renderer. If the user's project has its own
tooling (a `kitchen`/`home` CLI, a Justfile), use it; otherwise the
conventions here still apply to hand-written YAML and to whatever drawing
tool is in use.

## When to use

- "幫我規劃廚房／浴室／衣櫃／全屋裝修", kitchen layout (一字型 / L 型 / U 型), cabinet module sizes.
- Recording renovation ideas, preferences, open questions, and decisions so they are not lost in chat.
- Measuring a room on site, or turning a developer floor plan (戶型圖) into dimensions.
- Comparing layout variants, checking ergonomics (landing space, work triangle, clearances, door swing).
- Setting up Sweet Home 3D (+ MCP) or Blender (+ MCP) for a renovation project.
- Preparing a package for a contractor / 全屋定制 / cabinet maker.

## When NOT to use

- Construction-grade structural, gas, electrical, or waterproofing design — those belong to licensed trades (see the handoff checklist).
- Pure style / mood exploration with no dimensions involved — image generation or a moodboard is enough.
- Commercial interior projects with BIM deliverables — use real BIM tooling.

## Workflow

### 1. Set up the project memory

Copy [`assets/AGENTS.md`](assets/AGENTS.md) into the project root. It is both
the agent's rule set and the **decision log**. From now on, **every**
requirement, preference, doubt, or rejection mentioned in conversation is
written into it — answering in chat alone is not enough. Format and status
flow: [`references/decision-log.md`](references/decision-log.md).

### 2. Gather the geometry — honestly

Start from what exists (developer floor plan, photos), then measure on site
with [`references/measurement-checklist.md`](references/measurement-checklist.md);
raw numbers go to `input/measurements.yaml` ([template](assets/measurements.yaml)).
Every dimension in the spec carries a status:

| status | meaning |
|---|---|
| `measured` | taken on site, or from the appliance's spec sheet |
| `estimated` | scaled from a floor plan / photo, or a typical value |
| `tbd` | unknown — must be resolved before handoff |

**Never invent a dimension.** If it was not measured, it is `estimated` or `tbd`.

### 3. Write the spec

One YAML file per room (kitchen first; that is where precision matters
most), plus a house-level file for shared walls, openings, and whole-house
preferences. Conventions — units, coordinate system, wall naming, offsets,
hinge sides, cabinet runs/modules/fronts, MEP points — are in
[`references/spec-conventions.md`](references/spec-conventions.md). A
fictional minimal example: [`assets/spec-example.yaml`](assets/spec-example.yaml).

### 4. Render and check

Regenerate drawings after every change and run the rule checks
([`references/rule-checks.md`](references/rule-checks.md)). Report the result:
**ERROR must be fixed; WARN is either fixed or accepted with a reason recorded
in the decision log.** A check that cannot be evaluated because a dimension
is `tbd` is reported as such, not as passing.

### 5. Branch before big moves

Layout-level changes (一字型 → L 型, moving the sink, relocating the fridge)
go into `spec/variants/<name>.yaml` first. Compare variants side by side;
only promote a variant into the main spec once the decision is ✅ in the log.

### 6. Look at it in 3D — read-only

Sync the spec to a 3D tool for spatial feel and renders. The 3D model is a
**generated artifact**: never fix the design there. If you try something by
dragging furniture around, write the result back into YAML. Tool choice and
setup: [`references/3d-backends.md`](references/3d-backends.md) — Sweet Home 3D
for layout and walkthroughs, Blender optionally for photoreal material/light
studies.

### 7. Hand off

When the decisions are settled, produce the package in
[`references/handoff.md`](references/handoff.md): drawings, appliance list,
MEP point list, and the **open questions the contractor must confirm**
(load-bearing walls, gas, waterproofing, circuits). The drawings are for
communication, not construction.

## Agent rules (summary)

1. Log every idea in the decision log, dated, with status 💡 → ❓ → ✅ / ❌.
2. A ✅ decision is not done until it is in the YAML, with the field pointer
   recorded in the log (`→ runs.RE.modules.E4`), drawings re-rendered, and
   checks re-run.
3. ❌ rejected items stay in the log with the reason — never delete them.
4. Never assume dimensions; appliance sizes come from the model's spec sheet.
5. Edit only the YAML; 3D tools are viewers.
6. Layout changes start as a variant.
7. Report check output every time.
8. Structural, gas, waterproofing, and electrical-circuit questions are
   flagged for the contractor, never decided by the agent.

## Reference files

- `references/decision-log.md` — read **when** creating or updating the log.
- `references/spec-conventions.md` — read **before** writing or editing any spec YAML.
- `references/measurement-checklist.md` — read **when** the user is about to measure, or asks what to measure.
- `references/rule-checks.md` — read **when** reviewing a layout or interpreting check output.
- `references/3d-backends.md` — read **when** choosing or setting up Sweet Home 3D / Blender / MCP.
- `references/handoff.md` — read **when** preparing material for a contractor.

## Bundled assets

- `assets/AGENTS.md` — project-root template: agent rules + empty decision log by room.
- `assets/measurements.yaml` — raw on-site measurement template (all `null`).
- `assets/spec-example.yaml` — fictional single-room kitchen spec showing every field.

## Gotchas

- **Developer floor plans lie by ±100 mm or more**, and plans published for
  "the same unit type" may come from another floor — a ground-floor unit can
  differ in slab level, pipes, and garden doors. Mark everything derived
  from them `estimated`.
- **Measure wall length at three heights** (100 / 900 / 1800 mm) and use the
  minimum; walls are rarely straight, and cabinets are built to the narrowest point.
- **Cabinets against a wall or a perpendicular run need a filler** (≥ 50 mm),
  or doors, drawers, and handles hit the wall.
- **The 3D sync rebuilds the scene from scratch** — any manual edit in the
  3D tool is lost on the next sync. Checkpoint first.
- **Sweet Home 3D from the Mac App Store blocks the MCP plugin's port** —
  install the Homebrew cask build.
- The SH3D MCP plugin has **no door-swing parameter**; approximate with
  `mirrored` and treat the 2D elevation as the authority for opening direction.
- Parametric cabinet boxes generated from YAML are exact; **catalog
  furniture in 3D tools comes in fixed sizes** (often 600 mm) — do not use it
  to judge fit.
- Corner boxes are simple only for **orthogonal walls**; splayed walls need
  extra geometry work.
- **Unquoted commas in inline YAML `{...}` mappings split the value into a
  bogus key.** Quote notes that contain commas.
- A dishwasher's 16 A socket belongs in the **adjacent** cabinet, not behind
  the appliance, so it stays reachable for service.
