// TNSRL and TNSNL link bar tensioners: MISUMI 2019 US catalog p.1530, one row per printed D.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let name = tbl;
        name += "/" + row;
        name += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value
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
fn whole(text) {                        // 1 to 4 digits without a leading zero
    digits(text) && text.len() <= 4 && !text.starts_with("0")
}
fn page() { "(2019 US catalog p.1530)" }
fn length_problem(name, letter, text, low, high, where_) {
    if !whole(text) {
        let out = name + ": " + letter + " " + text;
        return out + " is not a whole number of mm " + page();
    }
    let value = parse_int(text);
    if value < low || value > high {
        let out = name + ": " + letter + " " + text + " mm is outside the printed range ";
        out += low.to_string() + " to " + high.to_string();
        return out + " mm" + where_ + " " + page();
    }
    ""
}
fn limit(key) { tnum("drawing", key, "value").to_int() }
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, d, y, f, l) {
    let name = typ + d + "-Y" + y;
    name += "-F" + f + "-L" + l;
    if table("sizes", d, "F_min") == () {
        let text = name + ": D " + d + " mm is not listed " + page();
        return text + "; listed: " + spelled(table("lists", "d", "items"));
    }
    let wrong = length_problem(name, "Y", y, limit("y_min"), limit("y_max"), "");
    if wrong != "" { return wrong; }
    let where_ = " for D " + d + " mm";
    let low = tnum("sizes", d, "F_min").to_int();
    wrong = length_problem(name, "F", f, low, tnum("sizes", d, "F_max").to_int(), where_);
    if wrong != "" { return wrong; }
    length_problem(name, "L", l, limit("l_min"), limit("l_max"), "")
}
fn packed(text) {                       // 15Y12F10L50 as [D, Y, F, L]; () when it is not written like that
    let parts = [];
    let rest = text;
    for mark in ["Y", "F", "L"] {
        let split = rest.split(mark);
        if split.len() != 2 || !digits(split[0]) { return (); }
        parts.push(split[0]);
        rest = split[1];
    }
    if !digits(rest) { return (); }
    parts.push(rest);
    parts
}
fn bare(text) {                         // 15-12-10-50 as [D, Y, F, L]
    let split = text.split("-");
    if split.len() != 4 { return (); }
    for part in split { if !digits(part) { return (); } }
    split
}
fn suggest(typ, rest) {                 // not written as printed: names the code it stands for; always refuses
    let joined = "";
    for part in rest.split("-") { joined += part; }
    let parts = packed(joined);
    if parts == () { parts = bare(rest); }
    if parts != () && problem(typ, parts[0], parts[1], parts[2], parts[3]) == "" {
        let text = typ + rest + ": did you mean ";
        text += typ + parts[0] + "-Y" + parts[1];
        refuse("invalid", text + "-F" + parts[2] + "-L" + parts[3] + "?");
    }
    let text = "`" + typ + rest + "` is not a MISUMI chain tensioner link bar ordering code";
    refuse("invalid", text + "; write it like TNSRL15-Y12-F10-L50");
}
fn resolve(fields) {
    if fields.set_type != () {
        let text = "THBS" + fields.joined.to_upper();
        text += ": the chain tensioner idler set THBS (2019 US catalog p.1531) is not modeled: ";
        refuse("not_modelled", text + "the page does not size the diameters or thread of its eccentric pin");
    }
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let d = fields.d_code.to_string();
    let y = fields.y_code.to_string();
    let f = fields.f_code.to_string();
    let l = fields.l_code.to_string();
    let wrong = problem(typ, d, y, f, l);
    if wrong != "" { refuse("invalid", wrong); }

    let number = typ + d + "-Y" + y;
    number += "-F" + f + "-L" + l;
    let desc = "MISUMI " + number + " chain tensioner link bar with its tension pin, 2019 US catalog p.1530.";
    desc += " The ring groove width and the pin end beyond it are scaled from the drawing; the idler, retaining ring, screw, nuts and washers are not modeled.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, d_code: d, y_code: y, f_code: f, l_code: l, y_len: parse_float(y), f_len: parse_float(f), l_len: parse_float(l) };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), accessories: table("types", typ, "accessories"), clamp_screw: table("sizes", d, "screw"), description: desc };
    #{ configuration: d, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, d_code: parameters.d_code, y_code: parameters.y_code, f_code: parameters.f_code, l_code: parameters.l_code }
}
