// Bearings with housings, standard with pilot, retained: MISUMI 2019 US catalog pp.966-967.
fn cited() { " (2019 US catalog pp.966-967)" }
fn all_types() {
    ["BGRRB", "BGRR", "BARR", "SBARR", "SBGRR", "BGSRB", "BGSR", "BASR", "SBASR", "SBGSR",
     "BGCRB", "BGCR", "BACR", "SBACR", "SBGCR"]
}
fn all_bearings() { table("types", "BGRR", "sizes").to_string().split("|") }
fn digits(text) {                       // digits only, at least one
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn listed(cell, value) {                // is the value one of the cell's `a|b|c`
    for item in cell.to_string().split("|") { if item == value { return true; } }
    false
}
fn words(items, last) {                 // [a, b, c] as "a, b or c"
    let count = items.len();
    let text = "";
    for i in 0..count {
        if i > 0 && i == count - 1 { text += last; } else if i > 0 { text += ", "; }
        text += items[i];
    }
    text
}
fn sold(typ, key) { listed(table("types", typ, "sizes"), key) }
fn has_seal(brg, seal) { !listed(table("seals", seal, "not_for"), brg) }
fn same_shape(typ, other) { table("types", other, "shape") == table("types", typ, "shape") }
fn same_finish(typ, other) {
    let a = table("types", typ);
    let b = table("types", other);
    a.housing_material == b.housing_material && a.surface == b.surface
}
fn shaped(typ, key, tail) {             // codes of the types of the same shape that are sold at this size
    let out = [];
    for t in all_types() { if same_shape(typ, t) && sold(t, key) { out.push(t + key + tail); } }
    out
}
fn finished(typ, key, tail) {           // codes of the types of the same housing and finish
    let out = [];
    for t in all_types() { if same_finish(typ, t) && sold(t, key) { out.push(t + key + tail); } }
    out
}
fn offered(typ, key, seal) {
    let out = shaped(typ, key, seal);
    if out.len() == 0 { out = finished(typ, key, seal); }
    words(out, " or ")
}
fn form(typ, name) {
    let text = name + ": expected a code like " + typ + "6000ZZ: the type, a bearing number, the seal ZZ, VV or DD, then -NA if wanted";
    text + cited()
}
fn lead(rest) {                         // how many digits the rest starts with
    let cut = 0;
    while cut < rest.len() && digits(rest.sub_string(cut, 1)) { cut += 1; }
    cut
}
fn allowed(typ, brg) {                  // every code of this type and bearing, one per seal
    let out = [];
    for s in ["ZZ", "VV", "DD"] { if has_seal(brg, s) { out.push(typ + brg + s); } }
    words(out, " or ")
}
fn is_seal(text) { text == "ZZ" || text == "VV" || text == "DD" }
fn usable_seal(brg, more) {             // the seal to suggest with another type
    if more.len() < 2 { return "ZZ"; }
    let seal = more.sub_string(0, 2);
    if is_seal(seal) && has_seal(brg, seal) { return seal; }
    "ZZ"
}
fn bad_bearing(typ, brg, more, name) {
    if !listed(table("types", "BGRR", "sizes"), brg) {
        return name + ": the page has no bearing " + brg + "; the bearings are " + words(all_bearings(), " and ") + cited();
    }
    if !sold(typ, brg) {
        let text = name + ": the Available Types table has a dash for " + typ + " at bearing " + brg;
        return text + "; did you mean " + offered(typ, brg, usable_seal(brg, more)) + "?" + cited();
    }
    ""
}
fn dashed_seal(typ, brg, more, name) {  // a hyphen between the bearing and the seal
    let joined = more.sub_string(1);
    let seal = joined.sub_string(0, 2);
    let tail = joined.sub_string(2);
    if has_seal(brg, seal) && (tail == "" || tail == "-NA") { return name + ": did you mean " + typ + brg + joined + "?"; }
    form(typ, name)
}
fn seal_reason(brg, seal) {
    if brg == "6010" || brg == "6210" {
        let text = "the size table prints ZZ only for bearing " + brg + " (the Available Types table lists ZZ, VV and DD together), ";
        return text + "so " + seal + " is left out";
    }
    "bearing " + brg + " is not available with the seal " + seal
}
fn bad_seal(typ, brg, more, name) {
    if more == "" { return name + ": the seal is missing: did you mean " + allowed(typ, brg) + "?" + cited(); }
    if more.starts_with("-") && more.len() >= 3 && is_seal(more.sub_string(1, 2)) { return dashed_seal(typ, brg, more, name); }
    if more.len() < 2 || !is_seal(more.sub_string(0, 2)) { return form(typ, name); }
    let seal = more.sub_string(0, 2);
    if !has_seal(brg, seal) {
        let text = name + ": " + seal_reason(brg, seal);
        return text + "; did you mean " + allowed(typ, brg) + "?" + cited();
    }
    ""
}
fn bad_tail(typ, brg, more, name) {
    let code = typ + brg + more.sub_string(0, 2);
    let tail = more.sub_string(2);
    if tail == "NA" { return name + ": did you mean " + code + "-NA?"; }
    if tail != "" && tail != "-NA" { return name + ": the only alteration the page prints is NA: " + code + "-NA" + cited(); }
    ""
}
fn problem(typ, rest) {                 // why <typ><rest> is not a code of the page; "" when it is one
    let name = typ + rest;
    let cut = lead(rest);
    if cut < 3 || cut > 4 { return form(typ, name); }
    let brg = rest.sub_string(0, cut);
    let more = rest.sub_string(cut);
    let why = bad_bearing(typ, brg, more, name);
    if why != "" { return why; }
    why = bad_seal(typ, brg, more, name);
    if why != "" { return why; }
    bad_tail(typ, brg, more, name)
}
fn ring_of(kind, outer) {               // the note under the type table: D 68 to 90
    if outer >= 68 && outer <= 90 { return kind.ring_material_large; }
    kind.ring_material
}
fn describe(typ, brg, seal, code, loose, ring) {
    let row = table("sizes", brg);
    let text = "MISUMI " + code + " bearing with housing, with pilot, retained, 2019 US catalog pp.966-967: one " + brg + " bearing (";
    text += table("seals", seal, "name") + ") d " + row.d.to_string() + ", D " + row.D.to_string() + ", B " + row.B.to_string();
    text += " mm; H " + row.H.to_string() + ", T " + row.T.to_string() + ", pilot D1 " + row.D1.to_string() + " mm.";
    if loose == 1 { text += " NA: bearing and retaining ring not assembled, drawn beside the housing (appearance, approximate)."; }
    text += " Retaining ring and groove size: scaled from the catalog drawing, approximate. The bearing is a plain d x D x B ring.";
    text += " Retaining ring material: " + ring + ".";
    text += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    text
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.joined.to_string().to_upper();
    let why = problem(typ, rest);
    if why != "" { refuse("invalid", why); }
    let cut = lead(rest);
    let brg = rest.sub_string(0, cut);
    let seal = rest.sub_string(cut, 2);
    let loose = 0;
    if rest.ends_with("-NA") { loose = 1; }
    let kind = table("types", typ);
    let square = 0;
    let compact = 0;
    if kind.shape == "square" { square = 1; }
    if kind.shape == "compact" { compact = 1; }
    let code = typ + rest;
    let steel = table("seals", seal, "bearing_material");
    if steel == () { steel = kind.bearing_material; }
    let ring = ring_of(kind, table("sizes", brg, "D"));
    let params = #{ part_type: typ, bearing: brg, seal: seal, square: square, compact: compact, loose: loose };
    let desc = describe(typ, brg, seal, code, loose, ring);
    let props = #{ part_number: code, material: kind.housing_material, surface: kind.surface, bearing_material: steel, description: desc };
    #{ configuration: "B" + brg, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    let rest = parameters.bearing + parameters.seal;
    if parameters.loose.to_string().starts_with("1") { rest += "-NA"; }
    #{ part_type: parameters.part_type, joined: rest }
}
