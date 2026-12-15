# Spec conventions

Rules for writing the YAML spec. They are the part most likely to be gotten
wrong by default, so follow them exactly.

## Units and coordinates

- **Millimetres everywhere.** No cm, no metres, no inches.
- **Plan coordinates:** x to the right (east), y up (north), as on a printed
  floor plan. Origin = one inside corner of the room at the finished wall
  surface (e.g. the south-west corner).
- **Room corners are listed clockwise.** Wall *i* runs from `corners[i]` to
  `corners[i+1]`; `wall_ids[i]` names it. With clockwise order the room
  interior is always on the right of the wall direction.
- **Standing inside the room facing a wall, its start is on your left.** So
  `offset` (distance from the wall start) reads left → right, exactly as on
  that wall's elevation drawing. This is what makes on-site measuring, the
  spec, and the elevation agree.
- **Heights (`z`, `sill`, `bottom`) are measured from the finished floor.**
  If the floor is not yet finished, record that the reference is the bare
  slab and the planned finish thickness.
- **Wall naming on site:** stand at the room door looking in, name walls A,
  B, C… clockwise starting from the wall that holds the door. Use the same
  letters in the spec.

## Status on every dimension

Every room, opening, appliance, and MEP point has
`status: measured | estimated | tbd` (see SKILL.md). A spec header comment
should state where estimated values came from (floor plan scale, photo,
typical value).

## Data model (single room)

```text
project, revision, is_demo
room:        name, corners[], wall_ids[], ceiling_height, wall_thickness, status, note
openings[]:  id, wall, kind(door|sliding_door|window|opening), offset, width, height,
             sill, hinge(left|right, seen from inside), swing(in|out), status, note
runs[]:      a straight line of cabinets on one wall
             id, wall, level(base|wall), start, depth,
             base: toe_kick, counter_height (finished top), worktop_thickness
             wall: bottom (underside height), height
             modules[]: id, kind, width, fronts[], appliance, height(tall), depth(override), label, note
fronts[]:    listed TOP to BOTTOM; kind(drawer|door|flap|appliance|open|panel),
             height (omit = share remaining height equally),
             hinge(left|right|pair|top|bottom — seen from the FRONT of the cabinet), label
appliances:  key → name, model, width, depth, height, power, water, drain, gas, status
mep[]:       id, kind(water_cold|water_hot|drain|gas|socket|socket_16a|switch|light|vent|data),
             wall, offset, z, serves(module or appliance id), status, note
materials:   colours / finishes for worktop, fronts, carcass, wall, floor, backsplash; notes
```

Module kinds: `drawer, door, sink, cooktop, dishwasher, oven, tall, fridge,
corner, filler, gap, hood, open_shelf, wall`. `filler` and `gap` have no
fronts; `tall` and `fridge` set their own `height`.

Validation the tooling should enforce (or the agent should check by hand):

- `len(wall_ids) == len(corners)`.
- Every `wall` reference exists; every `appliance` key exists; module ids are unique across runs.
- Unknown keys are errors (`extra="forbid"`), so typos fail loudly instead of being ignored.

**YAML trap:** inside an inline `{...}` mapping, an unquoted comma ends the
value, so `{note: in cabinet, not behind}` turns `not behind` into a new key,
and a strict schema rejects it as an unknown field. Quote any note that
contains a comma: `{note: "in cabinet, not behind"}`.

Two hinge conventions coexist on purpose: **room doors** use the side seen
from *inside the room*; **cabinet fronts** use the side seen from the
*front of the cabinet*. Write it in the spec header so nobody mixes them.

## Variants

`spec/variants/<name>.yaml` is a full copy of the room spec with the layout
change applied. Keep ids stable where the element is the same, so
decision-log pointers (`variants/l-shape: RF.F1`) stay meaningful.

## Whole-house structure (recommended)

Precision first goes into the room being built in (usually the kitchen).
For the whole house, the following structure is recommended. It is a
design target, not something any particular tool already implements:

```text
spec/
├── house.yaml          # first-class: shared walls, openings, room ids, levels
├── preferences.yaml    # style, priorities, household, pets, budget — each with status
├── rooms/              # kitchen.yaml, living-dining.yaml, bedroom-*.yaml, bathroom-*.yaml, entrance.yaml, balcony.yaml
├── systems/            # electrical.yaml, plumbing.yaml, lighting.yaml, network.yaml, hvac.yaml
├── catalog/            # furniture.yaml, appliances.yaml, materials.yaml
└── variants/
```

Principles:

- **Each physical wall is defined once** in `house.yaml` with a stable id;
  rooms refer to it (`wall: H-12`) instead of each redrawing their own copy.
  Two rooms describing the same wall with different lengths is a bug.
- **Preferences are whole-house.** Style, cleaning ease, durability, pet
  safety, "keep existing plumbing", "no structural changes", budget — record
  them once with a status, so rooms are not optimized inconsistently.
  Unconfirmed ideas from a reference conversation stay `proposed`.
- **The run / module / front model generalizes.** Wardrobes, shoe cabinets,
  TV units, sideboards, bathroom vanities, and balcony laundry cabinets are
  all runs of modules with fronts. Freestanding furniture (bed, sofa,
  table) needs a second, simpler model: footprint + height + clearance zone.
- **A house-level reference plan may be traced from the floor-plan image** at
  low precision; overlay the precise room spec back on it to catch scale errors.

## Minimal example

See [`../assets/spec-example.yaml`](../assets/spec-example.yaml) (fictional).
