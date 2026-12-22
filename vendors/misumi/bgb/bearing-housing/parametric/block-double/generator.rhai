// Bottom mount bearings with housing, two bearings, no retaining ring (BGBW, BGBWF, BGBWT types): MISUMI 2019 US catalog p.1005.
fn whole(text) {                        // digits only, no leading zero, at most three
    if text == "" || text.len() > 3 || text.starts_with("0") { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn listed(cell, value) {                // is the value one of the cell's `a|b|c`
    for item in cell.to_string().split("|") { if item == value.to_string() { return true; } }
    false
}
fn words(cell) {                        // `a|b|c` as "a, b, c"
    let text = "";
    for item in cell.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn cited(typ) { " (2019 US catalog p." + table("types", typ, "page").to_string() + ")" }
fn not_sold(typ, brg, seal) {           // the Available Types dots and the seal note
    let name = typ + brg + seal + ": ";
    if !listed(table("types", typ, "bearings"), brg) {
        return name + "the Available Types table has no dot for bearing " + brg + " and type " + typ + cited(typ);
    }
    if table("seals", seal, "not_for") != () && listed(table("seals", seal, "not_for"), brg) {
        return name + "bearing " + brg + " is not available with the seal " + seal + cited(typ);
    }
    ""
}
fn bad_alteration(typ, code, alt, second) {
    if second != "" {
        return code + "-" + alt + "-" + second + ": one alteration per code; the page prints KKC, NA and KCC as alternatives" + cited(typ);
    }
    if alt == "KCC" {
        return code + "-KCC: valid, but not modeled: the page does not show which top edges get the C2 chamfer" + cited(typ);
    }
    if alt != "KKC" { return ""; }
    if table("types", typ, "T_mode") == "configure" {
        let text = code + "-KKC: KKC is printed for the h configurable type only; the page does not say that this includes ";
        return text + typ + " (T and h configurable)" + cited(typ);
    }
    if table("types", typ, "h_mode") != "configure" {
        return code + "-KKC: KKC is printed for the h configurable type only" + cited(typ);
    }
    ""
}
fn within(cell, value) {                // is the value inside the cell's `a:b`
    let ends = cell.split(":");
    value >= ends[0].parse_int() && value <= ends[1].parse_int()
}
fn span(cell) { let ends = cell.split(":"); ends[0] + " to " + ends[1] }
fn bad_thickness(typ, brg, code, thick) {
    let who = " mm for " + typ + brg + cited(typ);
    if table("types", typ, "T_mode") == "select" {
        let list = table("sizes", brg, "T_select");
        if listed(list, thick) { return ""; }
        return code + ": T must be one of " + words(list) + who;
    }
    let first = table("sizes", brg, "T_range_1");
    let second = table("sizes", brg, "T_range_2");
    if within(first, thick) || within(second, thick) { return ""; }
    code + ": T must be " + span(first) + " or " + span(second) + who
}
fn bad_height(typ, brg, code, height) {
    let who = " mm for " + typ + brg + cited(typ);
    if table("types", typ, "h_mode") == "select" {
        let list = table("sizes", brg, "h_select");
        if listed(list, height) { return ""; }
        return code + ": h must be one of " + words(list) + who;
    }
    let low = table("sizes", brg, "h_min");
    let high = table("sizes", brg, "h_max");
    if height >= low && height <= high { return ""; }
    code + ": h must be " + low.to_string() + " to " + high.to_string() + who
}
fn problem(typ, brg, seal, thick, height, alt, second) {      // why the page (or this generator) does not offer the code; "" when it does
    let why = not_sold(typ, brg, seal);
    if why != "" { return why; }
    let code = typ + brg + seal + "-" + thick.to_string() + "-" + height.to_string();
    why = bad_alteration(typ, code, alt, second);
    if why != "" { return why; }
    why = bad_thickness(typ, brg, code, thick);
    if why != "" { return why; }
    bad_height(typ, brg, code, height)
}
fn is_code(kind, rest) {                // rest: <bearing><seal>-<T>-<h>[-<alteration>], exactly as printed
    let parts = rest.split("-");
    let count = parts.len();
    if count < 3 || count > 4 || parts[0].len() < 5 { return false; }
    let cut = parts[0].len() - 2;
    let brg = parts[0].sub_string(0, cut);
    let seal = parts[0].sub_string(cut);
    if table("sizes", brg, "d") == () || table("seals", seal, "name") == () { return false; }
    for i in 1..3 { if !whole(parts[i]) { return false; } }
    let alt = "";
    if count == 4 { alt = parts[3]; }
    if alt != "" && alt != "KKC" && alt != "NA" { return false; }
    if count == 4 && alt == "" { return false; }
    problem(kind, brg, seal, parts[1].parse_int(), parts[2].parse_int(), alt, "") == ""
}
fn suggest(kind, rest) {                // not written as the page prints it: names every real code with one more hyphen; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(kind, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = kind + code;
    }
    if last == "" {
        let text = kind + rest + ": expected a code like " + kind + "6000ZZ-25-30: type, a bearing number of the page, the seal ZZ, VV or DD, then -T-h";
        refuse("invalid", text + " in whole millimeters" + cited(kind));
    }
    if names != "" { names += " or "; }
    refuse("invalid", kind + rest + ": did you mean " + names + last + "?");
}
fn describe(typ, brg, seal, code, thick, height, alt) {
    let row = table("sizes", brg);
    let text = "MISUMI " + code + " bottom mount double bearings with housing, 2019 US catalog p." + table("types", typ, "page").to_string();
    text += ": bearing " + brg + " (" + table("seals", seal, "name") + ") d " + row.d.to_string() + ", D " + row.D.to_string();
    text += ", B " + row.B.to_string() + " mm; shaft height h " + height.to_string() + ", housing L " + row.L.to_string();
    text += ", T " + thick.to_string() + " mm.";
    if alt == "KKC" { text += " KKC: C" + row.kkc.to_string() + " chamfer on both top corners."; }
    if alt == "NA" { text += " NA: bearings not assembled, drawn beside the housing (appearance, approximate)."; }
    text += " Threads are plain holes at the nominal size. Bearings are plain d x D x B rings (appearance, approximate). https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    text
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let brg = fields.bearing.to_string();
    let seal = fields.seal.to_string();
    let height = fields.height;
    let thick = fields.thickness;
    let alt = "";
    let second = "";
    if fields.alteration != () { alt = fields.alteration.to_string(); }
    if fields.second != () { second = fields.second.to_string(); }
    let why = problem(typ, brg, seal, thick, height, alt, second);
    if why != "" && alt == "KCC" && why.contains("not modeled") { refuse("not_modelled", why); }
    if why != "" { refuse("invalid", why); }
    let code = typ + brg + seal + "-" + thick.to_string() + "-" + height.to_string();
    if alt != "" { code += "-" + alt; }
    let chamfered = 0;
    let loose = 0;
    if alt == "KKC" { chamfered = 1; }
    if alt == "NA" { loose = 1; }
    let steel = table("seals", seal, "bearing_material");
    if steel == () { steel = table("types", typ, "bearing_material"); }
    let kind = table("types", typ);
    let desc = describe(typ, brg, seal, code, thick, height, alt);
    let params = #{ part_type: typ, bearing: brg, seal: seal, thickness: thick, height: height, chamfered: chamfered, loose: loose };
    let props = #{ part_number: code, material: kind.housing_material, surface: kind.surface, bearing_material: steel, description: desc };
    #{ configuration: "B" + brg, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let out = #{ part_type: parameters.part_type, bearing: parameters.bearing, seal: parameters.seal, thickness: parameters.thickness, height: parameters.height };
    if parameters.chamfered.to_string().starts_with("1") { out.alteration = "KKC"; }
    if parameters.loose.to_string().starts_with("1") { out.alteration = "NA"; }
    out
}
