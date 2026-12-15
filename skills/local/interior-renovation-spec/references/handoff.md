# Handoff to contractor / cabinet maker

The output of this workflow is a **communication package**: it tells the
contractor or custom-cabinet maker (全屋定制) exactly what the household wants
and which questions remain open. It is **not a construction drawing**. The
trades produce those, after their own site measurement.

## Package contents (per room or variant)

- [ ] Plan with dimension chains and door swing arcs
- [ ] One elevation per wall: every front split, hinge side, toe kick, worktop, wall cabinets, MEP heights
- [ ] MEP plan, and a point list (id, kind, wall, offset, z, what it serves, status)
- [ ] Appliance list: model, W × D × H, power, water, drain, gas, cut-out drawing reference (spec sheets in `input/appliances/`)
- [ ] Materials and finishes: worktop, fronts, carcass, handles or handle-less, backsplash, floor
- [ ] 3D renders, labeled "for spatial reference only"
- [ ] Check report, with accepted warnings and their reasons
- [ ] Status summary: which dimensions are `measured`, `estimated`, or `tbd`. Nothing `tbd` should remain in an item you ask them to quote.
- [ ] Variant comparison, if a layout decision is still open and you want quotes for both

A single `index.html` per variant that links all of the above works well.
Print it to PDF for messaging apps.

## Must be confirmed by the trades (never decided by the agent)

| Topic | Question to ask |
|---|---|
| Structure | Is this wall load-bearing? Can it be chased, opened, or removed? Are beams or columns affected? |
| Gas | Can the riser or meter be moved or boxed in? Access-panel requirements? Hob type allowed? |
| Exhaust | Where is the shared flue connection? Is a check valve needed? Duct route and length for the hood? |
| Water and drains | Floor or wall drain, slope, whether the sink, basin, or WC can move, main valve access |
| Waterproofing | Extent and height in the bathroom, kitchen, and balcony; flood test |
| Electrical | Number of circuits, dedicated 16 A lines (oven, dishwasher, induction, water heater, AC), RCD, board capacity |
| Regulations and property rules | Building or estate rules on facade, windows, AC units, working hours |
| Delivery and installation | Can the fridge, sofa, and full-height panels get in? Lift size? Installation order? |

## Before sending

1. Re-render every view from the current spec. Stale drawings are the most common handoff error.
2. Re-run the checks; no ERROR may remain.
3. Make sure the decision log is current, and that open ❓ items are listed as questions in the package.
4. Strip private details from anything that will be shared beyond the contractor.
