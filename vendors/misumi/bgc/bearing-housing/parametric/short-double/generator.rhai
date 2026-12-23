// Bearings with housings, short double types with a retaining ring: MISUMI 2019 US catalog p.971.
fn cited() { " (2019 US catalog p.971)" }
fn all_types() { ["BGREB", "BGRE", "SBGRE", "BGSEB", "BGSE", "SBGSE", "BGCEB", "BGCE", "SBGCE"] }
fn all_bearings() { table("types", "BGREB", "sizes").to_string().split("|") }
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
fn offered(typ, key, seal) {            // the types of the same shape that the page does offer at this size
    let out = [];
    for t in all_types() {
        if table("types", t, "shape") == table("types", typ, "shape") && sold(t, key) { out.push(t + key + seal); }
    }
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
fn has_seal(brg, seal) { !listed(table("seals", seal, "not_for"), brg) }
fn allowed(typ, brg) {                  // every code of this type and bearing, one per seal
    let out = [];
    for s in ["ZZ", "VV", "DD"] { if has_seal(brg, s) { out.push(typ + brg + s); } }
    words(out, " or ")
}
fn is_seal(text) { text == "ZZ" || text == "VV" || text == "DD" }
fn bad_bearing(typ, brg, more, name) {
    if !listed(table("types", "BGREB", "sizes"), brg) {
        return name + ": the page has no bearing " + brg + "; the bearings are " + words(all_bearings(), " and ") + cited();
    }
    if !sold(typ, brg) {
        let seal = "ZZ";
        if more.len() >= 2 && is_seal(more.sub_string(0, 2)) { seal = more.sub_string(0, 2); }
        let text = name + ": the Available Types table has a dash for " + typ + " at bearing " + brg;
        return text + "; did you mean " + offered(typ, brg, seal) + "?" + cited();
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
fn bad_seal(typ, brg, more, name) {
    if more == "" { return name + ": the seal is missing: did you mean " + allowed(typ, brg) + "?" + cited(); }
    if more.starts_with("-") && more.len() >= 3 && is_seal(more.sub_string(1, 2)) { return dashed_seal(typ, brg, more, name); }
    if more.len() < 2 || !is_seal(more.sub_string(0, 2)) { return form(typ, name); }
    let seal = more.sub_string(0, 2);
    if !has_seal(brg, seal) {
        let text = name + ": bearing " + brg + " is not available with the seal " + seal;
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
fn describe(typ, brg, seal, code, loose) {
    let row = table("sizes", brg);
    let text = "MISUMI " + code + " short double bearings with housing, 2019 US catalog p.971: two " + brg + " bearings (" + table("seals", seal, "name");
    text += ") d " + row.d.to_string() + ", D " + row.D.to_string() + ", B " + row.B.to_string() + " mm; H " + row.H.to_string();
    text += ", T " + row.T.to_string() + ", spigot D1 " + row.D1.to_string() + " mm.";
    if loose == 1 { text += " NA: bearings and retaining ring not assembled, drawn beside the housing (appearance, approximate)."; }
    text += " Retaining ring and groove size: appearance, approximate. Bearings are plain d x D x B rings.";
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
    let params = #{ part_type: typ, bearing: brg, seal: seal, square: square, compact: compact, loose: loose };
    let desc = describe(typ, brg, seal, code, loose);
    let props = #{ part_number: code, material: kind.housing_material, surface: kind.surface, bearing_material: steel, description: desc };
    #{ configuration: "B" + brg, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    let rest = parameters.bearing + parameters.seal;
    if parameters.loose.to_string().starts_with("1") { rest += "-NA"; }
    #{ part_type: parameters.part_type, joined: rest }
}
