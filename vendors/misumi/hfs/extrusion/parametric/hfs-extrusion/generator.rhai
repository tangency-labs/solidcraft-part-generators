// MISUMI aluminium extrusions, 5 series 2020, 2040, 4040, 2060, 2080, 4060, 4080, 2525 and 2550: the code reader. SolidCraft runs it to turn an ordering code into the configuration row
// and parameter values of the design hfs-extrusion (or a refusal that says why).
// Interface: docs/formats/generator.md (SolidCraft generator interface v2): resolve(fields) -> #{configuration, parameters} or refuse(kind, message).
// Everything numeric comes from tables/*.csv (generated from data/*.csv, each row cites its source id and page); this script only reads them.
// Written in small functions: the documented sandbox allows an expression depth of 16 inside a function.

// ---- helpers -------------------------------------------------------------------------------------
fn g(x) {                         // Python's {:g}
    let f = x.to_float();
    if f == f.floor() && f.abs() < 1000000000.0 { f.to_int().to_string() } else { f.to_string() }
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
    let last = ch(typ, typ.len() - 1);
    if last != "5" && last != "6" {
        let shown = code_template(fields);
        refuse("invalid", `'${shown}': expected [K]<type>5-<profile>-<length>[-<alteration>...], e.g. HFS5-2020-800-LTP-RTP`);
    }
    let types_here = sorted_list(plist("types" + last));
    let other = plist("other_types");
    if typ in other {
        let tl = pylist(types_here);
        refuse("not_modelled", `${typ}: valid ${last} series type, but only ${tl} are drawn`);
    }
    if !(typ in types_here) {
        let all = plist("types5");
        all += plist("types6");
        all += other;
        let known = pylist(sorted_list(all));
        refuse("invalid", `unknown ${last} series type '${typ}'; known: ${known}`);
    }
    last
}
fn check_profile(typ, prof, series) {
    let profs = sorted_list(plist("profiles" + series));
    let pl = pylist(profs);
    if prof in plist("not_yet" + series) {
        refuse("not_modelled", `${typ}-${prof}: valid profile of the catalogue, not modelled yet; modelled: ${pl}`);
    }
    if !(prof in profs) {
        refuse("invalid", `profile '${prof}' not available for ${typ} here; modelled for the ${series} series: ${pl}`);
    }
    let sold = sorted_list(split_bar(param("types_" + prof)));
    if !(typ in sold) {
        let sl = pylist(sold);
        refuse("invalid", `${typ}-${prof}: ${typ} is not sold in the ${prof} profile (the catalogue's type table for ${prof} lists ${sl})`);
    }
}
fn check_length(fields) {         // -> length (float); refuses
    if fields.length == () { refuse("invalid", "a length is required: the last number before the alterations, in mm"); }
    let length = fields.length.to_float();
    let gl = g(length);
    if fields.fixed {
        let typ = fields.part_type.to_upper(); let prof = fields.profile;
        let sold = param(`fixed_${typ}_${prof}`);
        if sold == () || sold == "" { refuse("invalid", `K${typ}-${prof}: ${typ} ${prof} is not sold as a fixed-length (K) extrusion`); }
        let fl = ints(split_bar(sold));
        if !(length.to_int() in fl) || length != length.floor() {
            let fs = join(strs(fl), ", ");
            refuse("invalid", `K${typ}-${prof} comes only in [${fs}] mm, not ${gl}`);
        }
        return length;
    }
    let gmin = g(num(param("l_min"))); let gmax = g(num(param("l_max")));
    if length < num(param("l_min")) || length > num(param("l_max")) { refuse("invalid", `length ${gl} mm outside ${gmin}-${gmax} mm`); }
    let step = num(param("l_step"));
    let q = length / step;
    if (q - q.round()).abs() > 0.000000001 { refuse("invalid", `length ${gl} mm is not a multiple of ${step} mm`); }
    length
}

// ---- the alterations --------------------------------------------------------------------------------
fn is_wrench(a) {
    a.len() == 3 && (ch(a, 0) in ["L", "R"]) && (ch(a, 1) in ["C", "W", "E"]) && (ch(a, 2) in ["H", "V", "P"])
}
fn parse_alts(alts, length, fixed, wrench_ok, prof) {     // -> #{tap_l, tap_r, wrench, xdia, tolerance, notes, seen}
    if alts.len() > 0 && fixed {
        refuse("invalid", "alterations apply to configurable-length extrusions only (fixed-length K types have none)");
    }
    let r = #{ tap_l: false, tap_r: false, wrench: #{}, xdia: (), tolerance: 0.5, notes: [], seen: [], wrench_ok: wrench_ok, prof: prof };
    for a in alts {
        if a in r.seen { refuse("invalid", `alteration ${a} given twice`); }
        r.seen.push(a);
        r = parse_one(a, r, length);
    }
    r
}
fn wrench_refused(a, prof) {
    refuse("not_modelled", `${a}: wrench access holes: valid, but not modelled yet on the ${prof} profile (S3 p.759)`);
}
fn parse_one(a, r, length) {              // early returns keep the if-chain flat (sandbox: expression depth 16 per function)
    if a == "LTP" || a == "RTP" || a == "TPW" { return tap(a, r); }
    if a == "LHP" || a == "RHP" || a == "HPW" { refuse("not_modelled", `${a}: heli-coil end tapping: parsed, not modelled`); }
    if is_wrench(a) {
        if !r.wrench_ok { wrench_refused(a, r.prof); }
        return wrench_option(a, r);
    }
    if a.len() == 2 && ch(a, 0) == "X" && (ch(a, 1) in ["5", "8"]) { r.xdia = parse_float(ch(a, 1)); return r; }
    if a == "FL" || a == "FR" { return r; }
    if a == "SC" { return high_precision(r, length); }
    if a == "CW" { refuse("not_modelled", "CW: End face C chamfer (thread chamfer C0.2-0.3): not modelled"); }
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
    if orient == "P" { refuse("not_modelled", `${a}: crisscross (P) layout is ambiguous in the catalogue text; use H or V`); }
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
    r.notes.push(`${a}: the p.760 table lists 6 and 8 series only; availability on the 5 series is unverified`);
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
fn groove_sentence(prof) {
    let gd = table("sections", prof, "groove_d");
    let ga = table("sections", prof, "groove_angle");
    if ga != () && ga != "" && num(ga) > 0.0 {
        let gp = table("sections", prof, "groove_page");
        let whose = "the page's ";
        if gp != () && gp != "" { whose = `the ${gp} `; }
        let gg = g(num(gd)); let gaa = g(num(ga));
        return `; the slot-floor centre groove follows the printed depth ${gg} and ${gaa} degree angle of ${whose}Slot Bottom Details (this page's section drawing shows it smaller)`;
    }
    if gd != () && gd != "" && num(gd) > 0.0 { return "; the slot-floor centre groove is measured from the drawing, not a printed dimension"; }
    ""
}

fn describe_part(ptype, prof, surface, material, length, r, d, tap_thread, tap_depth) {
    let sl = surface.to_lower(); let gl = g(length);
    let desc = `MISUMI aluminium extrusion ${ptype}-${prof} ${sl}, ${material}, L=${gl} mm`;
    if r.tap_l || r.tap_r {
        let which = if r.tap_l && r.tap_r { "both ends" } else if r.tap_l { "left end" } else { "right end" };
        let gd = g(tap_depth);
        desc += `, end tapped ${tap_thread} depth ${gd} (${which})`;
    }
    for side in ["L", "R"] {
        if side in r.wrench {
            let w = r.wrench[side]; let sn = side_name(side); let gdd = g(d);
            desc += `, ${sn} wrench access holes x${w.rows} ${w.axis_name} d${gdd}`;
        }
    }
    let page = table("sections", prof, "page");
    let groove = groove_sentence(prof);
    let vh = table("sections", prof, "void_hw");
    let vp = table("sections", prof, "void_hw_printed");
    if vh != () && vh != "" {
        if vp == "1" { groove += "; the central cavities (their shoulder height and rounds) are measured from the drawing, not a printed dimension"; }
        else if table("sections", prof, "void_r") != () && table("sections", prof, "void_r") != "" && num(table("sections", prof, "void_r")) == 0.0 {
            groove += "; the central cavity (its width, its shoulder height, back-solved from the printed sectional area, and its chamfers) is measured from the drawing, not a printed dimension";
        }
        else { groove += "; the central cavity (its width, shoulder height and rounds) is measured from the drawing, not a printed dimension"; }
    }
    let pk = table("lobed", prof, "pk_skin");
    if pk != () && pk != "" { groove += "; the four corner hollows (their skin, wing line, arm and rounds) and the four lobes of each bore are measured from the drawing, not a printed dimension"; }
    let cw = table("sections", prof, "cross_web");
    if cw != () && cw != "" { groove += "; the central cavity (its arm width, the opening of each bore, and rounds) is measured from the drawing, not a printed dimension"; }
    let hol = table("sections", prof, "hollow");
    if hol == "two" { groove += "; the two cavities (their rounds and the chamfered web ends) are drawn, not printed"; }
    else if hol == "three" { groove += "; the three cavities (their rounds, the keyhole openings of the middle bores and the web between them) are drawn, not printed"; }
    let sc = table("sections", prof, "source_conflict");
    if sc == "2" { groove += "; the catalogue's printed sectional area and mass disagree with its own printed dimensions, and its moments only just agree with them, so this part follows the dimensions (a declared source conflict, see the generator's PROVENANCE)"; }
    if sc == "1" { groove += "; the catalogue's printed sectional area disagrees with its own printed dimensions, so this part follows the dimensions (a declared source conflict, see the generator's PROVENANCE)"; }
    desc + `. Generated from the published catalogue dimensions (MISUMI FA catalogue ${page})${groove}. Product page: https://us.misumi-ec.com/vona2/result/?Keyword=${ptype}-${prof}. Not made, endorsed or checked by MISUMI.`
}

// a code of the other design is refused with the host's own no-match text, so that design's verdict is the one shown (the Python checker and the host
// route a code to the one design that does not refuse it: tables other_pairs / other_only_types)
fn has_letter(s) {
    for i in 0..s.len() { let c = ch(s, i); if c >= "A" && c <= "Z" { return true; } }
    false
}
fn foreign(fields) {
    let typ = fields.part_type.to_upper();
    let tok = if fields.profile == () { "" } else { fields.profile.to_string() };
    if typ in split_bar(param("other_only_types")) { return true; }
    let last = ch(typ, typ.len() - 1);              // a design that draws no profile of a series (the first design: the 6 series) is not asked about its codes
    if (last == "5" || last == "6") && plist("profiles" + last).len() == 0 { return true; }
    if `${typ}:${tok}` in split_bar(param("other_pairs")) { return true; }
    has_letter(tok)
}

// ---- resolve: fields -> the configuration row and the parameter values -----------------------------------------
fn resolve(fields) {
    if foreign(fields) {
        let shown = code_template(fields);
        refuse("invalid", "`" + shown + "` is not a MISUMI aluminium extrusions, 5 series 2020, 2040, 4040, 2060, 2080, 4060 and 4080 ordering code");
    }
    let typ = fields.part_type.to_upper();
    let prof = fields.profile;
    let series = check_type(fields);
    check_profile(typ, prof, series);
    let length = check_length(fields);
    // material and surface: a (type, profile) row where the catalogue differs by profile (NFS), else the type's row
    let material = table("types", `${typ}:${prof}`, "material");
    let surface = table("types", `${typ}:${prof}`, "surface");
    if material == () { material = table("types", typ, "material"); surface = table("types", typ, "surface"); }
    let tap_thread = table("sections", prof, "tap_thread");
    let tap_depth = num(table("sections", prof, "tap_depth"));
    let wrench_d = split_bar(table("sections", prof, "wrench_d"));
    let wh = [num(table("sections", prof, "wrench_h")), num(table("sections", prof, "wrench_j")), num(table("sections", prof, "wrench_k"))];

    let alts = [];
    if fields.alts != () { let raw_alts = fields.alts.to_upper(); alts = nonempty(raw_alts.split("-")); }
    let wrench_ok = num(table("sections", prof, "wrench_modelled")) > 0.5;
    let r = parse_alts(alts, length, fields.fixed, wrench_ok, prof);
    let d = wrench_diameter(r, wrench_d);
    r = shifts(r);
    if (r.tap_l || r.tap_r) && 2.0 * tap_depth > length { refuse("invalid", "tapped holes overlap"); }
    check_fit(r, wh, d, length);

    let params = make_parameters(typ, prof, length, fields.fixed, r, d);
    let ptype = (if fields.fixed { "K" } else { "" }) + typ;
    let desc = describe_part(ptype, prof, surface, material, length, r, d, tap_thread, tap_depth);
    let pn = code_template(fields);
    #{ configuration: prof, parameters: params,
       properties: #{ part_number: pn, description: desc, material: material, surface: surface, tolerance: r.tolerance, notes: r.notes, type_name: ptype } }
}
fn end_values(r, side) {
    if side in r.wrench { return r.wrench[side]; }
    #{ rows: 0, dir: 0, shift: 0.0 }
}
fn make_parameters(typ, prof, length, fixed, r, d) {    // the values the configuration row needs beyond what the row holds
    let wl = end_values(r, "L"); let wr = end_values(r, "R");
    let p = #{ part_type: typ, profile: prof, length: mm(length), fixed: if fixed { "1" } else { "0" } };
    p.tap_l = if r.tap_l { "1" } else { "0" };
    p.tap_r = if r.tap_r { "1" } else { "0" };
    p.wl_rows = wl.rows.to_string(); p.wl_dir = wl.dir.to_string(); p.wl_shift = mm(wl.shift);
    p.wr_rows = wr.rows.to_string(); p.wr_dir = wr.dir.to_string(); p.wr_shift = mm(wr.shift);
    if r.wrench.len() > 0 { p.wh_d = mm(d); }
    p
}

// parameters -> fields (generator.code, bill of materials): canonical order of the alterations
fn wrench_letters(parameters, s) {
    let p = "wl"; if s == "R" { p = "wr"; }
    let rows = parse_int(parameters[p + "_rows"]);
    if rows == 0 { return ""; }
    let n = "E"; if rows == 1 { n = "C"; } if rows == 2 { n = "W"; }
    let o = "H"; if parameters[p + "_dir"] != "0" { o = "V"; }
    s + n + o
}
fn fields(configuration, parameters) {
    let alts = [];
    let tl = parameters.tap_l == "1"; let tr = parameters.tap_r == "1";
    if tl && tr { alts.push("TPW"); }
    if tl && !tr { alts.push("LTP"); }
    if tr && !tl { alts.push("RTP"); }
    for s in ["L", "R"] { let w = wrench_letters(parameters, s); if w != "" { alts.push(w); } }
    if parameters.wl_shift != "0 mm" { alts.push("FL"); }
    if parameters.wr_shift != "0 mm" { alts.push("FR"); }
    let f = #{ fixed: parameters.fixed == "1", part_type: parameters.part_type, profile: configuration, length: parse_float(parameters.length.split(" ")[0]), alts: () };
    if alts.len() > 0 { f.alts = join(alts, "-"); }
    f
}
