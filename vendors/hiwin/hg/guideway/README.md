# HIWIN HG guideway

Version 0.1.0 draft port of the HG heavy-load ball guideway. The recipe contains
sample rail, block and assembly configurations, with named parameters and features.
The reader computes supported lengths and block counts; the recipe does not
yet implement the full catalog profiles.
Do not treat this draft as Checked or use it to establish mounting clearance.

Source: HIWIN Linear Guideway, G99TE24-2410 (2024), chapter 2-1,
printed pp.22-43. Model-number rules are on pp.22-23, rail-length rules on p.37,
HGH dimensions on p.38, HGW dimensions on pp.40-42 and bottom-mounted rails on p.43.
Every retained table row cites S7. The checker reads data independently of the recipe.

The workbench data and original sample codes and refusals are retained. Additional
single-block samples cover all eight sizes. No historical checks or review claims
are carried over. No product photographs or appearance references are used.

Modeled from the printed columns: T (the recessed side face starts this far
below the top), T1 (flange thickness, HGW), T2 (boss thickness at the mounting
holes, HGW B and C), the thread depth l (HGH, HGL) and the mounting pattern.
A-type flange holes run through T1; B and C holes run through T2.

Appearance, approximate (measured on the size 25 views, which are drawn to
scale, and scaled for other sizes): the depth of the side step, the body width
below the flange, the end-cap width and the screw clearance under each hole.

Not modeled: ball raceways, chamfers, the sloped flange underside, seals,
screws, detailed end caps, accuracy and preload effects and special options. End
envelopes are appearance, approximate; their overall length follows printed L.
Assembly placement and 10 mm spacing are illustration choices. Printed masses
are recorded for blocks, top-mounted rails and bottom-mounted rails. Mass remains
a GAP because balls, seals, end caps and raceways are omitted. Overlays are
diagnostic: rail end face (p.43) and the block front view of each family and
mounting type (pp.38-42), each with its scale ratio and half-stroke uncertainty.

The independent checker measures T and T1 from the side edges, T1 or T2 from
the hole boundaries, K1 and K2 on separate top and side ports, G as the fitting
projection, and H2/H3 from the top to the fitting and side-port axes. Port
diameters and depths and fitting shape are appearance, approximate. CI must
verify the new geometry; these changes do not establish full drawing compliance.

No public proof or preview is claimed. CI must build and validate this draft.
Not made, endorsed or checked by HIWIN.

The reader accepts the catalog preload, precision and material suffixes for
the existing sample geometries. Interchangeable blocks allow Z0/ZA and C/H/P;
interchangeable rails allow C/H/P, whereas matched assemblies also allow ZB
and SP/UP (p.23). Stainless suffixes are limited by note 5. Special E parts,
matched multi-rail axes and RC are explicitly refused. Other accessory suffixes
carry no geometry guarantee. Supported lengths and counts use shared recipe
configurations. See [GRAMMAR.md](GRAMMAR.md) for the source audit and input
conventions that the printed ordering diagram does not explicitly specify.
