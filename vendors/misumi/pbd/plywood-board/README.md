# MISUMI standard rectangular plywood boards

Draft generator based only on the public 2019 US catalog, printed p.3052 and its continuation.
6 sample codes cover every type and thickness row. A and B use the printed whole millimeter ranges in data/types.csv.
No A/B ordering restriction is added. Only the listed standard rectangular types are offered: PBD, MPBD.
Ordering form: {type}{T}-{A}-{B}, with -S for MPBD. Example: `PBD12-600-400`.

A is the X extent between outer end faces, B the Y extent between outer side faces, and T the Z extent between the bottom and top broad faces.
The datum is the lower left bottom corner. Each supported shape is an unmachined rectangle, so reflection about its own midplanes is identical.
Finishes on a single broad face are metadata only; the catalog does not identify that face relative to a geometric datum.

Rounded, notched and drilled shapes, four-corner cuts and edge chamfer alterations are not modeled.

No scaled dimensions. Material structure, skin layers, coatings, roughness, optical behavior and load ratings are not checked as geometry.
Geometry is authored only as SolidCraft recipe commands. The Python checker reads data/ independently and checks the outer faces, their positions,
the envelope, and the planar rectangular boundary. Offline tests use synthetic measurement fixtures; they do not prove SolidCraft geometry.
