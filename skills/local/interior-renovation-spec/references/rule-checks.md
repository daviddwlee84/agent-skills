# Rule checks

Run after every spec change. Levels: **ERROR** must be fixed; **WARN** is
fixed or accepted with a reason in the decision log; **INFO** is reported.

Thresholds are common planning guidance, not law. Appliance manuals and
local building codes override them; say so when you cite one.

## Kitchen (implemented in the reference tooling)

| Rule | Level | Condition |
|---|---|---|
| run-fit | ERROR | a run extends beyond its wall's length |
| run-overlap | ERROR | two base runs collide at a corner — one must give up its depth (blind corner / filler) |
| fronts-fit | ERROR | fixed front heights of a module exceed the available front zone (counter − worktop − toe kick) |
| window-sill | ERROR | a base cabinet's top is higher than the sill of a window above it |
| window-wallcab | WARN | a wall cabinet overlaps a window opening |
| door-swing | WARN | an inward room door's swing square (width × width) hits a base run |
| cooktop-landing | WARN | worktop on either side of the hob < 300 mm (prefer ≥ 400); counts around a corner, stops at tall units and fridges |
| sink-landing | WARN | sink side worktop: need one side ≥ 600 and the other ≥ 300 |
| dw-near-sink | WARN | dishwasher centre > 1000 mm from the nearest sink centre |
| work-triangle | INFO / WARN | sink–hob–fridge front centres: each leg 900–2700, total ≤ 7900 |
| hood | WARN | no hood above the hob centre; hood underside not 650–750 above the worktop (manual wins); hood narrower than hob |
| filler | WARN | a module with fronts (or fridge / dishwasher) touches a wall or perpendicular run with < 50 mm filler |
| mep-missing | WARN | an appliance needs power / water / drain / gas but no MEP point `serves` it |
| socket-sink | WARN | worktop-height socket < 600 mm from the sink edge (or use a splash cover) |
| status | INFO | how many items are still `estimated` / `tbd`, listing the tbd ones |

Ergonomics that are decisions, not checks — record them in the log:

- **Worktop height** — rule of thumb `height / 2 + 50…100 mm`; with two cooks of different height, pick one or split heights between prep and hob zones.
- **Wall-cabinet underside** — typically 600–700 mm above the worktop. Decide whether to go to the ceiling (less dust) or use open shelves.
- **Aisle** between parallel runs ≥ 900 mm (one cook), ≥ 1200 mm (two cooks).
- **Fridge door** needs its opening angle against walls; dishwasher and oven doors must not collide with each other at a corner.

## Bathroom (checklist — no tooling)

- [ ] Clear space in front of the WC ≥ 600 mm (typical); side clearance from WC centre to wall/fixture ≥ 400 mm
- [ ] Clear space in front of the basin ≥ 700 mm; basin top 800–850 mm
- [ ] Shower area ≥ 900 × 900 mm; screen door does not hit the WC or basin
- [ ] Wet / dry separation; floor slope toward the drain; threshold or linear drain
- [ ] Waterproofing height (floor + walls; full height in the shower) — contractor confirms
- [ ] Socket positions away from water; IP-rated fittings; exhaust fan to the outside
- [ ] Access panels for valves, traps, and the concealed cistern

## Wardrobes and storage (checklist — no tooling)

- [ ] Depth: 550–600 mm for hanging; 350–400 mm for shelves only
- [ ] Hinged doors need their swing clear of the bed / desk (often ~450–600 mm); otherwise sliding doors
- [ ] Hanging heights: long ~1400–1600 mm, short ~900–1000 mm per rail
- [ ] Drawers must clear door frames and handles of adjacent fronts
- [ ] Shoe cabinet depth ≥ 300–350 mm; entrance bench and mirror

## Whole house (checklist — no tooling yet)

| Category | Examples |
|---|---|
| Collision | furniture overlap, doors hitting each other, drawers that cannot open fully |
| Clearance | main walkways ≥ 800–900 mm, bedside ≥ 500–600 mm, chair pull-back behind a dining chair ≥ 700–800 mm |
| Access | sockets hidden behind furniture, valves / meters / boards / traps not reachable |
| Delivery path | can the fridge, sofa, mattress, and wardrobe panels get in (cf. measurement F3) |
| Lighting | every use scenario has light; switches at the handle side of doors and at both ends of corridors |
| Electrical | every appliance has a matching socket / circuit; no 16 A load on a 10 A point |
| Cleaning | robot vacuum clearance under sofa / bed / cabinets (or fully closed plinths); no dust traps |
| Pet safety | no gaps a cat can squeeze into, hob lock, bins inside cabinets, window protection |
| Budget | total vs budget, cost difference between variants |
| Consistency | materials, colours, front styles, handle types, and heights consistent across rooms |
| Measurement | what is still estimated / tbd, room by room |

Report format suggestion (one line each, sorted ERROR → WARN → INFO):

```text
ERROR run-fit     RE: cabinets 0–2410 exceed wall E length 2320
WARN  hood        hood H2 underside 600 above worktop (common 650–750; check manual)
INFO  status      estimated 14, tbd 6: W1, dw, M3, M4, M8, M11
```
