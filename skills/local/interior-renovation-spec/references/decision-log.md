# Decision log

The decision log lives in the project's `AGENTS.md` (template:
[`../assets/AGENTS.md`](../assets/AGENTS.md)), so every agent session loads
it automatically. It is the place where design intent survives between
conversations; the YAML spec records *what* was decided, the log records
*why* and *what was rejected*.

## Entry format

```text
- <status> <content> — <reason / note> (<source>, YYYY-MM-DD) → <yaml field pointer>
```

| Part | Rule |
|---|---|
| status | one of the four below |
| content | one idea per line; short, concrete |
| reason | required for ✅ and ❌; for ❓ list the options being compared |
| source | who / where: `conversation`, `site visit`, `contractor`, `ChatGPT reference`, `spec sheet <model>` |
| date | ISO date of the last status change |
| field pointer | where it lives (or will live) in the spec: `runs.RE.modules.E4`, `appliances.dw`, `openings.D1`, `variants/l-shape: RF.F1` |

## Status flow

```text
💡 idea ──▶ ❓ open (options to compare) ──▶ ✅ decided (reason) ─▶ landed in YAML
                                        └─▶ ❌ rejected (reason, kept forever)
```

- 💡 **idea** — mentioned, not yet questioned. Ideas imported from another
  assistant or a reference article stay 💡 until the household agrees;
  do not promote them silently.
- ❓ **open** — has concrete options with trade-offs. Name the options inline.
- ✅ **decided** — write the reason. Then: edit the YAML, add the field
  pointer, re-render, re-run checks. Only then is it done.
- ❌ **rejected** — keep the line and the reason, so the same idea is not
  re-litigated three weeks later.

Accepted check warnings are logged as ✅ with the reason
("accept 50 mm landing beside hob north side — existing shaft, use heat-resistant side panel").

## Sections

Group by topic, not by date. For a whole-house project, one section per
room plus cross-cutting sections:

- Overall direction / style / household (people, heights, pets, cooking habits)
- Per room: Kitchen, Living & Dining, Entrance, Bedrooms, Bathrooms, Balcony, Storage
- Cross-cutting: Storage strategy, Appliances, Lighting, Electrical, Plumbing, Network, HVAC, Budget
- Open site questions (things only a site visit or the property manager can answer)
- To-do (checkboxes)

## Example (fictional)

```markdown
### Kitchen

- ✅ Single-run layout along the east wall — keeps existing drain, cheapest (conversation, 2026-03-02) → spec/kitchen.yaml
- ❓ Dishwasher 45 vs 60 cm — 60 needs either a 300 mm narrower drawer stack or the L variant (2026-03-02) → appliances.dw
- 💡 Mostly drawers in base cabinets, few doors (ChatGPT reference, 2026-03-01) → runs.*.modules[].fronts
- ❌ Island — room is 2200 mm wide; aisle would be < 900 mm (conversation, 2026-03-02)

### Open site questions

- ❓ What is the box in the north-east corner — flue or shaft? Not removable either way (2026-03-01)
```
