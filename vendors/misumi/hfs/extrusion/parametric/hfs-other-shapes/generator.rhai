// MISUMI aluminium extrusions, the other shapes of the 2019 US catalogue p.2689 (HFS30A5-20, HFS45A5-20, HFS60A5-20, HFS5-404020, HFSR5-404020, HFSR5-2020) and the 6 series 3030 of the 2014 catalogue p.2-571 (HFS6-3030): the code reader. SolidCraft runs it to turn an ordering code into the configuration row
// and parameter values of the design hfs-extrusion (or a refusal that says why).
// The ordering code names a shape by its type and its size (HFS30A5-20, HFSR5-2020): `size` is the part after the type, and the
// configuration row is the profile that the type and the size name together (30A20, R2020, ...).
// Interface: docs/formats/generator.md (SolidCraft generator interface v2): resolve(fields) -> #{configuration, parameters} or refuse(kind, message).
// Everything numeric comes from tables/*.csv (generated from data/*.csv, each row cites its source id and page); this script only reads them.
// Written in small functions: the documented sandbox allows an expression depth of 16 inside a function.

// ---- helpers -------------------------------------------------------------------------------------
fn g(x) {                         // Python's {:g}
    let f = x.to_float();
    if f == f.floor() && f.abs() < 1000000000.0 { f.to_int().to_string() } else { f.to_string() }
}
fn ktext(x) {                     // a table cell used as a row key, as text: the design tables hand back numeric-looking cells (2020) as numbers
    if x == () { "" } else if type_of(x) == "string" { x } else { g(x) }
}
fn join(a, sep) {
    let s = "";
    for i in 0..a.len() { if i > 0 { s += sep; } s += a[i]; }
    s
}
fn pylist(a) {                    // Python's repr of a list of strings
    let q = [];
    for s in a { q.push(`'${s}'`); }
    "[" + join(q, ", ") + "]"
}
fn strs(a) { let o = []; for x in a { o.push(x.to_string()); } o }
fn ints(a) { let o = []; for x in a { o.push(parse_int(x.to_string())); } o }
fn nonempty(a) { let o = []; for x in a { if x != "" { o.push(x); } } o }
fn lo_of(a) { let m = a[0]; for x in a { if x < m { m = x; } } m }
fn hi_of(a) { let m = a[0]; for x in a { if x > m { m = x; } } m }
fn sorted_list(a) { let b = a; b.sort(); b }
fn split_bar(s) { if s == () { [] } else { s.to_string().split("|") } }
fn num(x) {
    if x == () { refuse("invalid", "internal error: a table value the reader needs is missing"); }
    if type_of(x) == "string" { parse_float(x) } else { x.to_float() }
}
fn tnum(tbl, key, col) {          // a number of a table row, or a refusal that names the missing cell
    let v = table(tbl, key, col);
    if v == () || v == "" { refuse("invalid", `internal error: table ${tbl}, row ${key}, column ${col} has no value`); }
    num(v)
}
fn side_name(side) { if side == "L" { "left" } else { "right" } }
fn mm(x) { g(x) + " mm" }
fn param(name) { table("params", name, "value") }
fn ch(a, i) { a.sub_string(i, 1) }
fn plist(name) { nonempty(split_bar(param(name))) }          // a bar-separated table value as a list, without its empty cell

// ---- the type and profile -----------------------------------------------------------------------
fn check_type(fields) {           // -> series ("5" or "6"); refuses
    let typ = fields.part_type.to_upper();
    let message = table("not_sold", typ + ":" + ktext(fields.size), "message");
    if message != () && message != "" {
        refuse("invalid", message);
    }
    let last = ch(typ, typ.len() - 1);
    if last != "5" && last != "6" && last != "8" {
        let shown = fields.code;
        refuse("invalid", `'${shown}': expected [K]<type>5-<profile>-<length>[-<alteration>...], e.g. HFS5-2020-800-LTP-RTP`);
    }
    let types_here = plist("types" + last);
    let other = plist("other_types");
    if typ in other {
        let tl = pylist(plist("all_types" + last));
        refuse("not_modelled", `${typ}: valid ${last} series type, but only ${tl} are drawn`);
    }
    if !(typ in types_here) {
        refuse("invalid", `unknown ${last} series type '${typ}'`);
    }
    last
}
fn profile_key(typ, size) {
    if typ in ["EFS6", "EFSB6"] { return "E" + ktext(size); }       // HFS30A5 + 20 -> 30A20, HFSR5 + 2020 -> R2020, anything else is the size itself (HFS6 + 3030 -> 3030)
    if typ.len() == 7 && typ.sub_string(0, 3) == "HFS" && typ.sub_string(5, 2) == "A5" && (typ.sub_string(3, 2) in ["30", "45", "60"]) {
        return typ.sub_string(3, 2) + "A" + size;
    }
    if typ == "HFSR5" { return "R" + size; }
    if typ == "HFSP5" { return "P" + size; }          // the milled sizes (rows of milled.csv)
    if ch(typ, typ.len() - 1) == "8" { return "8" + ktext(size); }
    size
}
fn check_profile(typ, size, prof, series, code) {
    if typ == "HFSP5" {
        let sizes = sorted_list(plist("milled_sizes"));
        if !(size in sizes) {
            if !(size in plist("all_sizes5")) { suggest(code); }
            let sz = pylist(sizes);
            refuse("invalid", `profile '${size}' not available for ${typ} here; modeled sizes of the ${typ}: ${sz}`);
        }
        return;
    }
    let profs = sorted_list(plist("profiles" + series));
    let pl = pylist(plist("all_sizes" + series));
    if prof in plist("not_yet" + series) {
        refuse("not_modelled", `${typ}-${size}: valid profile of the catalog, not modeled yet; modeled: ${pl}`);
    }
    if !(prof in profs) {
        if !(size in plist("all_sizes" + series)) { suggest(code); }
        refuse("invalid", `profile '${size}' not available for ${typ} here; modeled for the ${series} series: ${pl}`);
    }
    let sold = sorted_list(split_bar(param("types_" + prof)));
    if !(typ in sold) {
        let sl = pylist(sold);
        refuse("invalid", `${typ}-${size}: ${typ} is not sold in the ${size} profile (the catalog's type table for ${size} lists ${sl})`);
    }
}
fn check_length(fields, prof) {   // -> length (float); refuses
    if fields.length == () {
        if fields.alts != () && is_number_from(ch(fields.alts, 0), 0) { suggest(fields.code); }     // HFS5-2020-800LTP: the first option starts with the length
        refuse("invalid", "a length is required: the last number before the alterations, in mm");
    }
    let length = fields.length.to_float();
    let gl = g(length);
    if fields.fixed {
        let typ = fields.part_type.to_upper(); let size = ktext(fields.size);
        let sold = param(`fixed_${typ}_${prof}`);
        if sold == () || sold == "" { refuse("invalid", `K${typ}-${size}: ${typ} ${size} is not sold as a fixed-length (K) extrusion`); }
        let fl = ints(split_bar(sold));
        if !(length.to_int() in fl) || length != length.floor() {
            let fs = join(strs(fl), ", ");
            refuse("invalid", `K${typ}-${size} comes only in [${fs}] mm, not ${gl}`);
        }
        return length;
    }
    let pair = fields.part_type.to_upper() + ":" + prof;
    if pair in plist("fixed_only") {
        let typ = fields.part_type.to_upper(); let size = ktext(fields.size);
        let only = param(`fixed_${typ}_${prof}`);
        refuse("invalid", `${typ}-${size} comes only in the fixed length K${typ}-${size}-${only}`);
    }
    let sfx = if fields.part_type.to_upper() == "HFSP5" { "_milled" } else { "" };           // the HFSP5 comes in its own range (S35 p.2690)
    let lo = num(param("l_min" + sfx)); let hi = num(param("l_max" + sfx));
    let gmin = g(lo); let gmax = g(hi);
    if length < lo || length > hi { refuse("invalid", `length ${gl} mm outside ${gmin}-${gmax} mm`); }
    let step = num(param("l_step"));
    let q = length / step;
    if (q - q.round()).abs() > 0.000000001 { refuse("invalid", `length ${gl} mm is not a multiple of ${step} mm`); }
    length
}

// ---- the alterations --------------------------------------------------------------------------------
fn is_wrench(a) {
    a.len() == 3 && (ch(a, 0) in ["L", "R"]) && (ch(a, 1) in ["C", "W", "E"]) && (ch(a, 2) in ["H", "V", "P"])
}
fn is_cut_45(a) {                 // LAT45 to RDT45, S2 p.757
    a.len() == 5 && (ch(a, 0) in ["L", "R"]) && (ch(a, 1) in ["A", "B", "C", "D"]) && a.sub_string(2) == "T45"
}
fn parse_alts(alts, length, fixed, wrench_ok, ctx, code) {     // -> #{tap_l, tap_r, wrench, xdia, tolerance, notes, seen}
    if alts.len() > 0 && fixed {
        refuse("invalid", "alterations apply to configurable-length extrusions only (fixed-length K types have none)");
    }
    let r = #{ tap_l: false, tap_r: false, wrench: #{}, xdia: (), tolerance: 0.5, notes: [], seen: [], wrench_ok: wrench_ok, ctx: ctx, code: code };
    for a in alts {
        if a in r.seen { refuse("invalid", `alteration ${a} given twice`); }
        r.seen.push(a);
        r = parse_one(a, r, length);
    }
    r
}
// p.760 dashes vertical and crisscross cells; HFSB8-80160 keeps the right-hand crisscross
fn wrench_dash_p760(a, part) {
    if ch(a, 2) == "H" { return false; }
    if part in ["HFS6-50100", "EFS6-30300", "HFS8-80160"] { return true; }
    if part != "HFSB8-80160" { return false; }
    if ch(a, 2) != "P" { return true; }
    ch(a, 0) != "R"
}
fn wrench_refused(a, typ, size) {
    if typ in ["HFS30A5", "HFS45A5", "HFS60A5", "HFSR5"] {     // the p.759 table prints a dash in every column of these
        refuse("invalid", `${a}: wrench access holes are not offered on the ${typ}-${size} (S3 p.759)`);
    }
    let part = `${typ}-${size}`;
    if wrench_dash_p760(a, part) {
        refuse("invalid", `${a}: wrench access holes are not offered on the ${part} (S3 p.760)`);
    }
    refuse("not_modelled", `${a}: wrench access holes: valid, but not modeled yet on the ${size} profile (S3 p.759)`);
}
// the alterations of the HFSP5 (S35 p.2690): end tapping, the counterbore Z5 / Z6 with XA to XE, the wrench hole D7 with AV to EV. A number: digits, at most one point
fn is_number_from(a, k) {
    let n = a.len();
    if n <= k { return false; }
    let dots = 0;
    for i in k..n {
        let c = ch(a, i);
        if c == "." {
            dots += 1;
            if i == k || i == n - 1 { return false; }
        } else if !(c >= "0" && c <= "9") { return false; }
    }
    dots <= 1
}
fn is_counterbore(a) {
    if a.len() == 2 && ch(a, 0) == "Z" && (ch(a, 1) in ["5", "6"]) { return true; }
    a.len() >= 3 && ch(a, 0) == "X" && (ch(a, 1) in ["A", "B", "C", "D", "E"]) && is_number_from(a, 2)
}
fn is_wrench_drill(a) {
    if a == "D7" { return true; }
    a.len() >= 3 && (ch(a, 0) in ["A", "B", "C", "D", "E"]) && ch(a, 1) == "V" && is_number_from(a, 2)
}
fn milled_alteration(a, typ, code) {            // always refuses
    if is_counterbore(a) {
        refuse("not_modelled", `${a}: counterboring of the ${typ}: valid (S35 p.2690), not modeled: the page prints the diameters and the position range, not the depth or the walls it passes`);
    }
    if is_wrench_drill(a) {
        refuse("not_modelled", `${a}: wrench hole drilling of the ${typ}: valid (S35 p.2690), not modeled: the page prints the diameter and the position range, not the walls it passes`);
    }
    suggest(code);
    refuse("invalid", `alteration '${a}' is not listed for the ${typ} on p.2690 (it lists LTP, RTP, TPW, Z5 / Z6 with XA to XE, D7 with AV to EV)`);
}
fn parse_one(a, r, length) {              // early returns keep the if-chain flat (sandbox: expression depth 16 per function)
    if r.ctx.typ == "HFSP5" && !(a == "LTP" || a == "RTP" || a == "TPW") { milled_alteration(a, r.ctx.typ, r.code); }
    if a == "LTP" || a == "RTP" || a == "TPW" {
        return tap(a, r);
    }
    if a == "LHP" || a == "RHP" || a == "HPW" { refuse("not_modelled", `${a}: heli-coil end tapping: parsed, not modeled`); }
    if is_wrench(a) {
        if !r.wrench_ok { wrench_refused(a, r.ctx.typ, r.ctx.size); }
        return wrench_option(a, r);
    }
    if a.len() == 2 && ch(a, 0) == "X" && (ch(a, 1) in ["5", "8"]) { r.xdia = parse_float(ch(a, 1)); return r; }
    if a == "FL" || a == "FR" { return r; }
    if is_cut_45(a) { refuse("not_modelled", `${a}: 45 degree cut: valid (S2 p.757), not modeled`); }
    if a == "SC" { return high_precision(r, length); }
    if a == "CW" { refuse("not_modelled", "CW: End face C chamfer (thread chamfer C0.2-0.3): not modeled"); }
    suggest(r.code);
    refuse("invalid", `unknown or unsupported alteration '${a}'`);
}
fn tap(a, r) {
    let wl = a == "LTP" || a == "TPW"; let wr = a == "RTP" || a == "TPW";
    if (wl && r.tap_l) || (wr && r.tap_r) { refuse("invalid", `end tapping given twice for the same end (${a})`); }
    if wl { r.tap_l = true; }
    if wr { r.tap_r = true; }
    r
}
fn wrench_option(a, r) {
    let side = ch(a, 0); let rows = ch(a, 1); let orient = ch(a, 2);
    if orient == "P" { refuse("not_modelled", `${a}: crisscross (P) layout is ambiguous in the catalog text; use H or V`); }
    if side in r.wrench { let sn = side_name(side); refuse("invalid", `two wrench-hole options for the ${sn} end`); }
    r.wrench[side] = #{ rows: if rows == "C" { 1 } else if rows == "W" { 2 } else { 3 }, dir: if orient == "H" { 0 } else { 1 }, shift: 0.0,
                        axis_name: if orient == "H" { "horizontal" } else { "vertical" } };
    r
}
fn high_precision(r, length) {
    if length > 1500.0 { refuse("invalid", "SC (high precision cut) applies to L <= 1500 mm only"); }
    r.tolerance = 0.2;
    r.notes.push("SC: tolerance L+-0.2 (no geometry change)");
    r
}
fn wrench_diameter(r, wrench_d) {        // 5 series: one value; 6 series: -X5 / -X8 must be given
    if r.wrench.len() == 0 {
        if r.xdia != () { refuse("invalid", "X5/X8 sets the wrench hole diameter; there is no wrench hole alteration in this code"); }
        return 0.0;
    }
    if wrench_d.len() == 1 {
        if r.xdia != () { refuse("invalid", "X5/X8 (wrench hole diameter) applies to the 6 series; the 5 series hole is d7.35"); }
        return num(wrench_d[0]);
    }
    if r.xdia == () { refuse("invalid", "the 6 series wrench hole diameter is selectable: add -X5 or -X8 (S3 p.759 footnote)"); }
    r.xdia
}
fn shifts(r) {                           // FL / FR move that end's holes 3 mm toward the end (S3 p.760)
    for a in ["FL", "FR"] {
        if a in r.seen { r = shift_one(a, r); }
    }
    r
}
fn shift_one(a, r) {
    let side = ch(a, 1);
    if !(side in r.wrench) { let sn = side_name(side); refuse("invalid", `${a} shifts a wrench hole on the ${sn} end, but there is none`); }
    r.wrench[side].shift = 3.0;
    r
}
fn hole_positions(w, side, wh, length) {
    let h = wh[0] - w.shift;
    let offs = [h, h + wh[1], h + wh[1] + wh[2]];
    let xs = [];
    for i in 0..w.rows {
        let x = offs[i];
        if side == "R" { x = length - x; }
        xs.push(x);
    }
    xs
}
fn check_fit(r, wh, d, length) {
    for side in r.wrench.keys() {
        let xs = hole_positions(r.wrench[side], side, wh, length);
        let lo = lo_of(xs); let hi = hi_of(xs);
        if lo - d / 2.0 < 0.0 || hi + d / 2.0 > length {
            let xl = join(strs(xs), ", "); let gl = g(length);
            refuse("invalid", `wrench holes at [${xl}] do not fit in a ${gl} mm length`);
        }
    }
}
// the slot-floor groove sentence of the part text: printed depth and angle (from the page that prints them), or a measured groove
fn groove_sentence(prof, milled) {
    let gd = table("sections", prof, "groove_d");
    let ga = table("sections", prof, "groove_angle");
    if ga != () && ga != "" && num(ga) > 0.0 {
        let gp = table("sections", prof, "groove_page");
        let whose = "the page's ";
        if gp != () && gp != "" { whose = `the ${gp} `; }
        let gg = g(num(gd)); let gaa = g(num(ga));
        let drawn = if milled { "" } else { " " + table("sections", prof, "groove_tail") };       // src/ext.py groove_tail, written by tools/tables
        return `; the slot-floor centre groove follows the printed depth ${gg} and ${gaa} degree angle of ${whose}Slot Bottom Details${drawn}`;
    }
    if gd != () && gd != "" && num(gd) > 0.0 { return "; the slot-floor center groove is measured from the drawing, not a printed dimension"; }
    ""
}

// the part text's sentence about the milling (the same words as ext.milled_sentence)
fn milled_sentence(mk, base) {
    let t = g(tnum("milled", mk, "t")); let a = g(tnum("milled", mk, "a")); let m = g(tnum("milled", mk, "mill"));
    let ax = table("milled", mk, "axis");
    `, milled on the two faces ${t} +-0.05 apart (${m} mm off each; A = ${a}), the section of the HFS5 ${base} with T along the model's ${ax}`
}
fn describe_part(ptype, size, prof, mk, surface, material, length, r, d, tap_thread, tap_depth) {     // prof: the section's key; mk: the milled profile's key, "" when not milled
    let sl = surface.to_lower(); let gl = g(length);
    let desc = `MISUMI aluminium extrusion ${ptype}-${size} ${sl}, ${material}, L=${gl} mm`;
    if r.tap_l || r.tap_r {
        let which = if r.tap_l && r.tap_r { "both ends" } else if r.tap_l { "left end" } else { "right end" };
        let gd = g(tap_depth);
        desc += `, end tapped ${tap_thread} depth ${gd} (${which})`;
    }
    if mk != "" { desc += milled_sentence(mk, prof); }
    for side in ["L", "R"] {
        if side in r.wrench {
            let w = r.wrench[side]; let sn = side_name(side); let gdd = g(d);
            desc += `, ${sn} wrench access holes x${w.rows} ${w.axis_name} d${gdd}`;
        }
    }
    let page = table("sections", prof, "page");
    if mk != "" { page = table("milled", mk, "page"); }
    let groove = groove_sentence(prof, mk != "");
    groove += table("sections", prof, "part_note");        // what is drawn and not printed on this section (src/ext.py free_note, written by tools/tables)
    desc + `. Generated from the published catalogue dimensions (MISUMI FA catalogue ${page})${groove}. Product page: https://us.misumi-ec.com/vona2/result/?Keyword=${ptype}-${size}. Not made, endorsed or checked by MISUMI.`
}

// a code of the other design is refused with the host's own no-match text, so that design's verdict is the one shown (the Python checker and the host
// route a code to the one design that does not refuse it: tables other_pair_types, other_pairs_<type> / other_only_types)
fn has_letter(s) {
    for i in 0..s.len() { let c = ch(s, i); if c >= "A" && c <= "Z" { return true; } }
    false
}
fn foreign(fields) {
    let typ = fields.part_type.to_upper();
    let tok = if fields.size == () { "" } else { fields.size.to_string() };
    if typ in split_bar(param("other_only_types")) { return true; }
    let last = ch(typ, typ.len() - 1);              // a design that draws no profile of a series (the first design: the 6 series) is not asked about its codes
    if (last == "5" || last == "6" || last == "8") && plist("profiles" + last).len() == 0 { return true; }
    if typ != "HFSP5" && (last == "5" || last == "6" || last == "8") && tok in plist("other_sizes" + last) { return true; }
    if typ in split_bar(param("other_pair_types")) && tok in split_bar(ktext(param("other_pairs_" + typ))) { return true; }
    has_letter(tok)
}

// the code reads the fixed-length K and the type as one choice (so every code starts with a listed prefix);
// split them here, and keep the code as written for the part number and the messages
fn split_k(f) {
    let t = f.part_type.to_upper();
    f.code = code_template(f);
    f.fixed = t.starts_with("K");
    f.part_type = if f.fixed { t.sub_string(1) } else { t };
    f
}

fn other_design(shown) {
    refuse("invalid", "`" + shown + "` is not a MISUMI aluminum extrusions, other shapes (2019 p.2689) and 6 series 3030 to 100100 and 606030 (2014 p.2-571 to p.2-579) ordering code");
}

// ---- a missing hyphen: HFS52020-800 is refused with "did you mean HFS5-2020-800?" ------------------------------
// table readings holds every type and size of the generator, so a code that can also mean a size of the other design names both
fn is_length(typ, row, text) {
    if text == "" || ch(text, 0) == "0" || !is_number_from(text, 0) { return false; }
    let length = parse_float(text);
    if typ.starts_with("K") { return g(length) in split_bar(row.fixed); }
    let sfx = if typ == "HFSP5" { "_milled" } else { "" };
    let low = num(param("l_min" + sfx)); let high = num(param("l_max" + sfx));
    if row.free != 1 || length < low || length > high { return false; }
    let steps = length / num(param("l_step"));
    let off = steps - steps.round();
    off.abs() < 0.000000001
}
fn is_tap(a, s, row, length) {
    let l = a != "RTP"; let r = a != "LTP";
    let twice = (l && s.l) || (r && s.r);
    s.ok = row.tap_depth != () && !twice;
    if s.ok && 2.0 * num(row.tap_depth) > length { s.ok = false; }
    s.l = s.l || l; s.r = s.r || r;
    s
}
fn is_alteration(a, s, row, typ, length) {         // reads one alteration into s; s.ok: the generator makes it
    s.ok = false;
    if a == "LTP" || a == "RTP" || a == "TPW" {
        return is_tap(a, s, row, length);
    }
    if typ == "HFSP5" { return s; }
    if is_wrench(a) {
        let side = ch(a, 0); let n = ch(a, 1);
        s.ok = row.wrench_d != () && !(side in s.wrench);
        let rows = if n == "C" { 1 } else if n == "W" { 2 } else { 3 };
        s.wrench[side] = #{ rows: rows, shift: 0.0 };
        return s;
    }
    if a == "X5" || a == "X8" { s.xdia = parse_float(ch(a, 1)); s.ok = true; }
    if a == "FL" || a == "FR" { s.ok = true; }
    if a == "SC" { s.ok = length <= 1500.0; }
    s
}
fn holes_fit(s, row, length) {
    for a in ["FL", "FR"] {
        if a in s.seen {
            if !(ch(a, 1) in s.wrench) { return false; }
            s.wrench[ch(a, 1)].shift = 3.0;
        }
    }
    if s.wrench.len() == 0 { return s.xdia == (); }
    let ds = split_bar(row.wrench_d);
    if (ds.len() == 1) != (s.xdia == ()) { return false; }
    let d = if ds.len() == 1 { parse_float(ds[0]) } else { s.xdia };
    let wh = [num(row.wrench_h), num(row.wrench_j), num(row.wrench_k)];
    for side in s.wrench.keys() {
        let xs = hole_positions(s.wrench[side], side, wh, length);
        if lo_of(xs) - d / 2.0 < 0.0 || hi_of(xs) + d / 2.0 > length { return false; }
    }
    true
}
fn is_code(typ, rest) {                             // rest: <size>-<length>[-<alteration>...]
    let parts = rest.split("-");
    let base = if typ.starts_with("K") { typ.sub_string(1) } else { typ };
    let row = table("readings", base + ":" + parts[0]);
    if row == () || parts.len() < 2 || !is_length(typ, row, parts[1]) { return false; }
    if typ != base { return parts.len() == 2; }
    let length = parse_float(parts[1]);
    let s = #{ ok: true, l: false, r: false, wrench: #{}, xdia: (), seen: [] };
    for i in 2..parts.len() {
        if parts[i] in s.seen { return false; }
        s.seen.push(parts[i]);
        s = is_alteration(parts[i], s, row, typ, length);
        if !s.ok { return false; }
    }
    holes_fit(s, row, length)
}
fn is_own(typ, rest) {                              // a size this design draws
    let base = if typ.starts_with("K") { typ.sub_string(1) } else { typ };
    table("readings", base + ":" + rest.split("-")[0], "own") == 1
}
fn one_more_hyphen(typ, rest) {                     // rest: what follows <type>-; -> every real <size>-<length>... with one more hyphen
    let found = [];
    for i in 1..rest.len() {
        if ch(rest, i - 1) == "-" || ch(rest, i) == "-" { continue; }
        let split = rest.sub_string(0, i) + "-" + rest.sub_string(i);
        if is_code(typ, split) { found.push(split); }
    }
    found
}
fn did_you_mean(shown, typ, found) {
    let names = typ + "-" + found[0];
    for i in 1..found.len() { names += (if i + 1 == found.len() { " or " } else { ", " }) + typ + "-" + found[i]; }
    refuse("invalid", shown + ": did you mean " + names + "?");
}
fn suggest(code) {                                  // a code with its first hyphen in place; returns when no real code is one hyphen away
    let shown = code.to_upper();
    let typ = shown.split("-")[0];
    let found = one_more_hyphen(typ, shown.sub_string(typ.len() + 1));
    if found.len() > 0 { did_you_mean(shown, typ, found); }
}
fn missing_hyphen(fields) {                         // the fallback templates: `tail` follows the type directly, `joined` its hyphen; always refuses
    let typ = fields.part_type.to_upper();
    let shown = typ; let found = [];
    if fields.tail != () {
        let tail = fields.tail.to_upper();
        shown += tail;
        if is_code(typ, tail) { found.push(tail); }
    } else {
        let joined = fields.joined.to_upper();
        shown += "-" + joined;
        found = one_more_hyphen(typ, joined);
    }
    let own = false;
    for rest in found { if is_own(typ, rest) { own = true; } }
    if !own { other_design(shown); }
    did_you_mean(shown, typ, found);
}

// ---- resolve: fields -> the configuration row and the parameter values -----------------------------------------
fn resolve(fields) {
    if fields.tail != () || fields.joined != () { missing_hyphen(fields); }
    let fields = split_k(fields);
    if foreign(fields) {
        other_design(fields.code);
    }
    if fields.alts != () && "" in fields.alts.split("-") {      // an empty alteration: HFS5-2020-800-LTP- or 800--LTP
        let shown = fields.code;
        refuse("invalid", `'${shown}': expected [K]<type>5-<profile>-<length>[-<alteration>...], e.g. HFS5-2020-800-LTP-RTP`);
    }
    let typ = fields.part_type.to_upper();
    let size = ktext(fields.size);
    let prof = profile_key(typ, size);
    let series = check_type(fields);
    check_profile(typ, size, prof, series, fields.code);
    let length = check_length(fields, prof);
    // material and surface: a (type, profile) row where the catalogue differs by profile, else the type's row
    let material = table("types", `${typ}:${prof}`, "material");
    let surface = table("types", `${typ}:${prof}`, "surface");
    if material == () { material = table("types", typ, "material"); surface = table("types", typ, "surface"); }
    let mk = if typ == "HFSP5" { prof } else { "" };            // the milled profile's key (a row of milled.csv), "" when the code is not an HFSP5
    let sec = if mk != "" { ktext(table("milled", mk, "base")) } else { prof };      // the section's own data: an HFSP5 size is cut from the section it names
    if sec == () || sec == "" { refuse("invalid", `internal error: table milled, row ${prof} has no base section`); }
    let tap_thread = table("sections", sec, "tap_thread");
    let tap_depth = tnum("sections", sec, "tap_depth");
    let wrench_d = split_bar(table("sections", sec, "wrench_d"));
    let wrench_ok = tnum("sections", sec, "wrench_modelled") > 0.5;
    let wh = [0.0, 0.0, 0.0];          // the wrench hole distances exist only for a section that models wrench holes (none of these does yet)
    if wrench_ok { wh = [tnum("sections", sec, "wrench_h"), tnum("sections", sec, "wrench_j"), tnum("sections", sec, "wrench_k")]; }

    let alts = [];
    if fields.alts != () { let raw_alts = fields.alts.to_upper(); alts = nonempty(raw_alts.split("-")); }
    let r = parse_alts(alts, length, fields.fixed, wrench_ok, #{ typ: typ, size: size }, fields.code);
    let d = wrench_diameter(r, wrench_d);
    r = shifts(r);
    if (r.tap_l || r.tap_r) && 2.0 * tap_depth > length { refuse("invalid", "tapped holes overlap"); }
    check_fit(r, wh, d, length);

    let params = make_parameters(typ, size, mk, length, fields.fixed, r);
    let ptype = (if fields.fixed { "K" } else { "" }) + typ;
    let desc = describe_part(ptype, size, sec, mk, surface, material, length, r, d, tap_thread, tap_depth);
    let pn = fields.code;
    #{ configuration: sec, parameters: params,
       properties: #{ part_number: pn, description: desc, material: material, surface: surface, tolerance: r.tolerance, notes: r.notes, type_name: ptype } }
}
fn make_parameters(typ, size, mk, length, fixed, r) {    // the values the configuration row needs beyond what the row holds
    let p = #{ part_type: typ, size: size, length: mm(length), fixed: if fixed { "1" } else { "0" } };
    p.mill_z = if mk != "" { "1" } else { "0" };              // the only milled shape here, the 404020, is milled on its Z faces (milled.csv axis Z)
    p.shape_revision = "2";              // the newest shape (docs/designs.md "Shape revisions"); a part saved before it has none and keeps the recipe's 1
    p.tap_l = if r.tap_l { "1" } else { "0" };
    p.tap_r = if r.tap_r { "1" } else { "0" };
    p
}

// parameters -> fields (generator.code, bill of materials): canonical order of the alterations
fn fields(configuration, parameters) {
    let alts = [];
    let tl = parameters.tap_l == "1"; let tr = parameters.tap_r == "1";
    if tl && tr { alts.push("TPW"); }
    if tl && !tr { alts.push("LTP"); }
    if tr && !tl { alts.push("RTP"); }
    let f = #{ part_type: (if parameters.fixed == "1" { "K" } else { "" }) + parameters.part_type, size: parameters.size, length: parse_float(parameters.length.split(" ")[0]), alts: () };
    if alts.len() > 0 { f.alts = join(alts, "-"); }
    f
}
