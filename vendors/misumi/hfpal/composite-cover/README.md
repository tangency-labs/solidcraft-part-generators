# MISUMI standard composite cover panels

Draft generator based only on the public 2019 US catalog, printed p.3036 and its continuation.
5 sample codes cover every type and thickness row. A and B use the printed whole millimeter ranges in data/types.csv.
A must be at least B. Only the listed standard rectangular types are offered: HFPAL, HFPALT, HFPSTW, HFPSTB, HFPSLW.
Ordering form: {type}-{T}-{A}-{B}. Example: `HFPAL-3-600-400`.

A is the X extent between outer end faces, B the Y extent between outer side faces, and T the Z extent between the bottom and top broad faces.
The datum is the lower left bottom corner. Each supported shape is an unmachined rectangle, so reflection about its own midplanes is identical.
Finishes on a single broad face are metadata only; the catalog does not identify that face relative to a geometric datum.

HFPSLW is offered at nominal 5 mm thickness. The accuracy panel on p.3036 prints +/-0.3 mm and the characteristic table on p.3037 prints +/-0.5 mm; both are disclosed, and neither thickness tolerance is checked. HFPAPA and HFPAPB perforated types, pre-drilled types and hole-position alterations are not modeled.

No scaled dimensions. Material structure, skin layers, coatings, roughness, optical behavior and load ratings are not checked as geometry.
Geometry is authored only as SolidCraft recipe commands. The Python checker reads data/ independently and checks the outer faces, their positions,
the envelope, and the planar rectangular boundary. Offline tests use synthetic measurement fixtures; they do not prove SolidCraft geometry.
