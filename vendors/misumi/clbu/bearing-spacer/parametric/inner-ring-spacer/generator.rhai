// CLBU and CLBP bearing spacers for the inner ring: MISUMI 2019 US catalog p.1064, one row per printed d and D.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    // Numeric table cells already carry a number; preserve its runtime type.
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn length_parts(text) {                 // [whole millimeters, tenth] of 33 or 33.5; () when it is not written like that
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) { return (); }
    if parts[0].len() > 1 && parts[0].starts_with("0") { return (); }
    if parts.len() == 1 { return [parts[0], "0"]; }
    if !digits(parts[1]) || parts[1].len() != 1 { return (); }
    parts
}
fn shaped(d, outer, length) {           // the template also takes letters in a text field, so the shape is checked here
    if !digits(d) || !digits(outer) || length == "" || length.starts_with(".") { return false; }
    for c in length.split("") { if c != "" && !("0123456789.".contains(c)) { return false; } }
    true
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, d, outer, length, alt) {
    let page = "(2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    let key = d + "-" + outer;
    let name = typ + key + "-" + length;
    if alt != "" { name += "-" + alt; }
    let outers = table("bores", d, "D_list");
    if outers == () {
        let text = name + ": d " + d + " mm is not listed ";
        text += page + "; listed: ";
        return text + spelled(table("lists", "d", "items"));
    }
    if !listed(outers, outer) {
        let text = name + ": D " + outer + " mm is not listed for d ";
        text += d + " mm " + page;
        return text + "; listed: " + spelled(outers);
    }
    let parts = length_parts(length);
    if parts == () {
        let text = name + ": L " + length;
        return text + " is not a length in 0.1 mm steps, such as 33 or 33.5 " + page;
    }
    let material = table("types", typ, "material");
    let longest = tnum("sizes", key, table("types", typ, "column"));
    if longest == 0.0 {
        let text = name + ": d " + d + " mm with D ";
        text += outer + " mm is not offered in ";
        return text + material + " " + page;
    }
    let tenths = 10.0 * parse_float(parts[0]) + parse_float(parts[1]);
    if tenths < 10.0 * tnum("sizes", key, "l_min") || tenths > 10.0 * tnum("sizes", key, "l_max") {
        let text = name + ": L " + length + " mm is outside the printed range ";
        text += table("sizes", key, "l_min").to_string() + " to ";
        text += table("sizes", key, "l_max").to_string() + " mm ";
        return text + page;
    }
    if tenths > 10.0 * longest {
        let text = name + ": L " + length + " mm is not offered in ";
        text += material + ", only up to ";
        text += table("sizes", key, table("types", typ, "column")).to_string();
        return text + " mm " + page;
    }
    if alt == "" { return ""; }
    let side = table("alterations", alt, "tolerance_side");
    if side == () {
        let text = name + ": alteration " + alt + " is not printed; printed: ";
        return text + spelled(table("lists", "alterations", "items")) + " (2019 US catalog p.1065)";
    }
    if side != table("types", typ, "tolerance_side") {
        let text = name + ": " + alt + " is printed for the ";
        text += side + " tolerance types only (2019 US catalog p.";
        return text + table("alterations", alt, "page").to_string() + ")";
    }
    ""
}
fn is_code(typ, rest) {                 // rest: <d>-<D>-<L> or <d>-<D>-<L>-<alteration>, exactly as printed
    let parts = rest.split("-");
    if parts.len() < 3 || parts.len() > 4 { return false; }
    let alt = "";
    if parts.len() == 4 { alt = parts[3]; if alt == "" { return false; } }
    if !shaped(parts[0], parts[1], parts[2]) { return false; }
    problem(typ, parts[0], parts[1], parts[2], alt) == ""
}
fn suggest(kind, tail) {                // the code lacks a hyphen: names every real code with one more; always refuses
    let typ = kind;
    let rest = tail;
    for letter in ["B", "M", "S"] {     // CLBUS-10-175 reads as CLBU with d "S": the letter belongs to the type
        if kind.len() != 4 || tail.len() < 3 || !tail.starts_with(letter + "-") { continue; }
        let after = tail.sub_string(2);
        if !after.starts_with("-") && !after.starts_with(".") { typ += letter; rest = after; }
    }
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI CLBU and CLBP bearing spacers for the inner ring ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    if fields.outer_type != () {
        let other = fields.outer_type.to_string();
        let text = other + ": spacers for the outer ring are not modeled, only the inner ring types ";
        text += spelled(table("lists", "types", "items"));
        text += " (2019 US catalog p." + table("outer_types", other, "page").to_string() + ")";
        refuse("not_modelled", text);
    }
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let d = fields.d_code.to_string();
    let outer = fields.outer_code.to_string();
    let length = fields.length_code.to_string();
    let alt = "";
    if fields.alt != () { alt = fields.alt.to_upper(); }
    if !shaped(d, outer, length) {
        let rest = d + "-" + outer + "-" + length;
        if alt != "" { rest += "-" + alt; }
        suggest(typ, rest.to_upper());
    }
    let wrong = problem(typ, d, outer, length, alt);
    if wrong != "" { refuse("invalid", wrong); }

    let key = d + "-" + outer;
    let parts = length_parts(length);
    let written = parts[0];
    if parts[1] != "0" { written += "." + parts[1]; }
    let value = parse_float(parts[0]) + parse_float(parts[1]) / 10.0;
    let chamfer = tnum("drawing", "chamfer", "value");
    if value < tnum("drawing", "short_below", "value") { chamfer = tnum("drawing", "chamfer_short", "value"); }
    let number = typ + key + "-" + written;
    let tolerance = table("types", typ, "l_tolerance");
    let shown_alt = "NONE";
    if alt != "" {
        number += "-" + alt;
        tolerance = table("alterations", alt, "l_tolerance");
        shown_alt = alt;
    }
    let desc = "MISUMI " + number + " bearing spacer for the inner ring, 2019 US catalog p.";
    desc += table("types", typ, "page").to_string();
    desc += ". The bore and the outer diameter are drawn at the middle of their printed limits, L at its nominal value; the edge chamfer for L less than 3 mm is the largest printed (C0.2 or less).";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, d_code: d, outer_code: outer, length_code: written, alt_code: shown_alt, length: value, chamfer: chamfer };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), l_tolerance: tolerance, applicable_bearings: table("sizes", key, "bearings"), description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let alt = ();
    if parameters.alt_code != "NONE" { alt = parameters.alt_code; }
    #{ part_type: parameters.part_type, d_code: parameters.d_code, outer_code: parameters.outer_code, length_code: parameters.length_code, alt: alt }
}
