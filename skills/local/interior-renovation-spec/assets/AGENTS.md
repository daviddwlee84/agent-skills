# AGENTS.md — <project name> renovation

The household iterates on its own renovation design with an agent. When a
room is settled, the generated `out/<variant>/index.html` drawings and
lists go to the contractor or cabinet maker.
This file holds **the agent's working rules and the idea/decision log**.
Keep the log up to date in every conversation.

## Layout

| Path | Purpose |
|---|---|
| `spec/house.yaml` | Whole-house shared walls, openings, room ids (low precision until measured) |
| `spec/preferences.yaml` | Style, priorities, household, pets, budget, each with a status |
| `spec/rooms/<room>.yaml` | Per-room design spec, the single source of truth |
| `spec/variants/<name>.yaml` | Layout alternatives |
| `input/measurements.yaml` | Raw on-site measurements |
| `input/floorplan/` `input/photos/` `input/appliances/` | Floor plans, site photos, appliance spec sheets |
| `docs/ideas/` | Longer research notes (product comparisons, references) |
| `out/` | Generated drawings and reports (gitignored, always regenerable) |
| `models/` | Generated 3D files (viewer only) |

## Agent rules

1. **Every idea goes into the log.** Any requirement, preference, question, or rejection mentioned in conversation goes into the log below, with a date (YYYY-MM-DD) and a status. Answering in chat alone is not enough.
2. **Status flow:** `💡 idea` → `❓ open` (options listed) → `✅ decided` (reason) or `❌ rejected` (reason, never deleted).
3. **Decided items land in YAML.** Edit the spec, add the field pointer (`→ runs.RE.modules.E4`), re-render, and re-run the checks.
4. **Never assume dimensions.** Unmeasured values are `status: estimated` or `tbd`. Appliance sizes come from the model's spec sheet.
5. **Edit only the YAML.** 3D tools are viewers; the next sync overwrites manual edits.
6. **Open a variant before a layout change.** Moving the sink, changing the layout shape, or relocating the fridge starts in `spec/variants/`.
7. **Report check results.** Every ERROR is fixed. Every WARN is fixed, or accepted with a reason recorded here.
8. **Safety and compliance belong to the contractor.** Load-bearing walls, gas, waterproofing, and electrical circuits are confirmed by the trades. These drawings are for communication, not construction.

## Commands

```bash
# fill in with the project's own tooling, e.g.
just check [spec]     # rule checks
just render [spec]    # 2D drawings + index.html
just sync [spec]      # push to the 3D viewer and render
```

---

## Idea / decision log

> Format: `- [status] content — reason / note (source, date) → yaml field`

### Overall direction and household

### Kitchen

### Living and dining

### Entrance

### Bedrooms

### Bathrooms

### Balcony and laundry

### Storage

### Appliances

### Lighting and electrical

### Plumbing and gas

### Budget

### Open site questions

### To-do

- [ ] Measure on site (see the measurement checklist) and fill in `input/measurements.yaml`
- [ ] Obtain the floor plan and record its source and reliability
- [ ] After measuring, set spec values to `measured`
