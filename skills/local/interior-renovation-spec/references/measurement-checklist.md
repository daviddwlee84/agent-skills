# Measurement checklist

Raw numbers go to `input/measurements.yaml` ([template](../assets/measurements.yaml)),
photos to `input/photos/`. The agent then moves values into the spec and
flips `status` to `measured`. Units: **mm**.

## Tools

- Laser distance meter (wall lengths, ceiling height) + 5 m tape (short distances, pipe positions)
- Spirit level or phone level app (floor and wall flatness), 2 m straightedge if available
- Phone camera — put a tape or an A4 sheet in every close-up for scale

## Naming (sketch on paper first)

1. Per room: stand in the doorway looking in, name walls **A, B, C… clockwise
   starting from the door wall**.
2. `offset` = from the **left corner** of the wall, seen from inside the room.
3. Heights `z` from the **finished floor**; if unfinished, note "bare slab" and planned finish thickness.

## A. Room body

| # | What | How | Note |
|---|---|---|---|
| A1 | Net length of each wall | at **100 / 900 / 1800 mm** height | use the minimum; > 10 mm spread = wall not straight, record it |
| A2 | Both diagonals | | difference tells whether the room is square |
| A3 | Ceiling height | ≥ 3 spots (corners + centre) | slab-to-slab; planned suspended ceiling separately |
| A4 | Beams | wall, offset, width, underside height | limits wall-cabinet / wardrobe height |
| A5 | Columns, boxed pipes, protrusions | position, width, depth, height | shafts and flues are usually not removable |
| A6 | Wall type | knock test / ask property management | load-bearing walls cannot be removed or chased deeply |

## B. Doors and windows

| # | What | Note |
|---|---|---|
| B1 | Each door opening: wall, offset (left jamb to left corner), width, height | net opening, without trim |
| B2 | Door type and swing | hinged (hinge side, in/out), sliding, trim depth |
| B3 | Each window: wall, offset, width, height, **sill height** | sill decides whether a worktop / desk can run underneath |
| B4 | Window opening type | inward-opening sash vs tap, vs wardrobe door |
| B5 | Sill depth, keep or replace sill stone | |

## C. Water

| # | What | Note |
|---|---|---|
| C1 | Cold inlets: wall, offset, z | photo |
| C2 | Hot inlets; where is the water heater | |
| C3 | Drains: wall or floor, offset, distance from wall, diameter | **floor vs wall drain** decides whether a sink / basin / WC can move |
| C4 | Main valve | must stay accessible |
| C5 | Floor drains (kitchen, bathroom, balcony, washing machine) | |
| C6 | Bathroom: WC drain centre to finished wall, existing waterproofing height | |

## D. Gas and exhaust

| # | What | Note |
|---|---|---|
| D1 | Gas riser: wall, offset, distance from wall, diameter | usually cannot be moved or boxed in |
| D2 | Gas meter: position and size | needs an access panel |
| D3 | Shared flue / exhaust opening: wall, offset, z, diameter | decides hood position |
| D4 | Gas water heater and its flue (if any) | |
| D5 | Bathroom exhaust fan opening | |

## E. Electrical and low voltage

| # | What | Note |
|---|---|---|
| E1 | Every socket: wall, offset, z, 10 A / 16 A | photo |
| E2 | Switches: wall, offset, z | |
| E3 | Ceiling light points | |
| E4 | Distribution board: location, number of circuits per room | oven / dishwasher / induction hob / water heater / AC need dedicated circuits |
| E5 | Network, intercom, video doorbell, weak-current box | |
| E6 | AC units and pipe holes | |

## F. Other

| # | What | Note |
|---|---|---|
| F1 | Floor level differences between rooms | thresholds, toe kicks, bathroom step-down |
| F2 | Floor flatness (max gap under a 2 m straightedge) | |
| F3 | **Delivery path:** narrowest door / corner / lift on the way in | limits fridge, sofa, mattress, wardrobe panel size |
| F4 | Daylight direction and hours | |
| F5 | Radiators, AC pipes, existing built-ins | |
| F6 | Ground floor vs standard floor differences (if plans came from another floor) | slab level, pipes, garden door |

## Photo list

File names like `wall-A-01.jpg`, `water-cold.jpg`, `gas-riser.jpg`, `kitchen-wall-B-01.jpg`:

- [ ] Each wall straight on (shot from the opposite wall, as complete as possible)
- [ ] Each corner
- [ ] Ceiling (beams, light points)
- [ ] Every water, gas, exhaust, and electrical point in close-up, with a tape beside it
- [ ] Windows in open position
- [ ] The delivery path (entrance door, corridor, lift)
