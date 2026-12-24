# HIWIN HG guideway

Coverage: HGR top- and bottom-mounted rails, HGH and HGL square blocks, HGW
flange blocks and single-rail assemblies. Version 0.2.0.

Source: HIWIN Linear Guideway, G99TE24-2410 (2024), chapter 2-1,
printed pp.22-43. Model-number rules are on pp.22-23, rail-length rules on p.37,
HGH dimensions on p.38, HGL dimensions on p.39, HGW dimensions on pp.40-42 and bottom-mounted rails on p.43.
Every retained table row cites S7. The checker reads data independently of the recipe.

Modeled from the printed columns: T (the recessed left side face, seen from the
grease nipple end, starts this far below the top; the right face is not stepped), T1 (flange thickness, HGW), T2 (boss thickness at the mounting
holes, HGW B and C), the thread depth l (HGH, HGL) and the mounting pattern.
A-type flange holes run through T1; B and C holes run through T2.

Appearance, approximate (measured on the size 25 views, which are drawn to
scale, and scaled for other sizes): the depth of the side step, the body width
below the flange, the end-cap width and the screw clearance under each hole.

Limits (end views, size 25): the side step leaves the face on a 45-degree slope, 0.3 mm on `HGH` and `HGL` (pp.38-39) and 0.7 mm
on `HGW` (pp.40-42), where the model has a square step; the shallow recesses in the top face have 45-degree walls 0.5 mm deep
(pp.38-42), which the model does not slope.

Not modeled: block ball raceways, block chamfers, the sloped flange underside, seals,
screws, detailed end caps, accuracy and preload effects and special options. End
envelopes are appearance, approximate; their overall length follows printed L.
Assembly placement is an illustration choice: neighboring blocks are drawn with a gap of the grease fitting length
G plus 5 mm where the rail has room, otherwise with the room there is, down to touching. Printed masses
are recorded for blocks, top-mounted rails and bottom-mounted rails. Mass remains
a GAP because balls, seals, end caps and block raceways are omitted. Overlays are
diagnostic: rail end face (p.43) and the block front view of each family and
mounting type (pp.38-42), each with its scale ratio and half-stroke uncertainty.

The independent checker measures T and T1 from the side edges, left and right as
seen from the nipple end (a step on the right fails); it takes T1 or T2 from
the hole boundaries, K1 and K2 on separate top and side ports, G as the fitting
projection, and H2/H3 from the top to the fitting and side-port axes. Port
diameters and depths and fitting shape are appearance, approximate. Checks cover the retained catalog tables and static recipe contracts. Geometry
validation runs in CI; no full drawing compliance is claimed.

The two end-face lube ports, under the grease nipple and the end plug, are not cut as bores. Side lube ports are cut on one side face only, the one the page draws.
Drawn on pp.38-43 without a size and not modeled: the two shallow recesses along the top face of HGW blocks (HGH and HGL blocks have theirs), the tap drill with its point below the threads of HGH and HGL blocks and of HGR-T rails, the chamfers at the mouths of the threads and the rail holes, the two screws in each end face and the plug opposite the grease nipple.

## Shape revisions

A part saved in a design keeps the shape it was inserted with, also after a link update; insert the code again for the
newest shape (`docs/designs.md`, "Shape revisions"). `hg-guideway`:

- 1: as first released; the blocks step in below T on both sides.
- 2 (0.2.0): the blocks step in on the left side only, seen from the grease nipple end, as pp.38-42 draw them.

No public proof or preview is claimed. Mass and omitted geometry remain declared gaps.
Not made, endorsed or checked by HIWIN.

The reader accepts the catalog preload, precision and material suffixes for
the existing sample geometries. Interchangeable blocks allow Z0/ZA and C/H/P;
interchangeable rails allow C/H/P, whereas matched assemblies also allow ZB
and SP/UP (p.23). Stainless suffixes are limited by note 5. Special E parts,
matched multi-rail axes, high-dust codes (SH, ZH, DH, KH, SW, ZW) and RC are explicitly refused. Other accessory suffixes
carry no geometry guarantee. Supported lengths and counts use shared recipe
configurations. See [GRAMMAR.md](GRAMMAR.md) for the source audit and input
conventions that the printed ordering diagram does not explicitly specify.

Rails are 100 to 4000 mm long (p.24 Table 2-1-1). The blocks of a set must fit the rail at their ordered length
(ZZ, DD, KK and E2 make a block longer, p.34 Table 2-1-20 and p.213). The grease fitting does not limit a set: p.29 also
allows it at the other end or on the side of the block.
The block is still drawn at its standard length L.

The supported rail-length policy uses equal end distances and Es as a lower
bound. Es is the printed standard distance, not a catalog minimum; the
printed recommendation for nonstandard ends is E <= P/2 (p.37).

The rail profile is measured from the p.43 size-25 end view; other sizes scale that outline to their printed WR and HR (appearance, approximate; half-stroke reading accuracy 0.1174 mm at size 25).
