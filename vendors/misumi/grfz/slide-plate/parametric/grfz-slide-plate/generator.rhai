// MISUMI multi-layer slide plates: 2019 US catalog p.736. The words and the order of every refusal are the checker's (src/catalogue.py).
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn num(tbl, key, column) { parse_float(cell(tbl, key, column)) }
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
fn number_shaped(text) {                 // 0, 15, 12.5: no leading zero, at most three decimals
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) { return false; }
    if parts[0].len() > 4 || (parts[0].len() > 1 && parts[0].starts_with("0")) { return false; }
    parts.len() == 1 || (digits(parts[1]) && parts[1].len() <= 3)
}
fn shown(text) {                         // 50 for 50, 50.0 and 50.00
    let value = parse_float(text).to_string();
    if value.ends_with(".0") { value = value.sub_string(0, value.len() - 2); }
    value
}
fn not_listed(name, letter, value, place, items) {
    let text = name + ": " + letter + " " + value;
    text += " mm is not listed" + place;
    text + "; listed: " + spelled(items)
}
// A-B-T, and -X<mm>-Y<mm>-<screw> for a type with holes; () when the text is not written this way
fn split_code(typ, rest) {
    let parts = rest.split("-");
    let count = 3;
    if num("types", typ, "columns") > 0.0 { count = 6; }
    if parts.len() != count { return (); }
    for i in 0..3 { if !number_shaped(parts[i]) { return (); } }
    if count == 3 { return #{ length: parts[0], width: parts[1], thick: parts[2], x: "", y: "", screw: "" }; }
    if !parts[3].starts_with("X") || !number_shaped(parts[3].sub_string(1)) { return (); }
    if !parts[4].starts_with("Y") || !number_shaped(parts[4].sub_string(1)) { return (); }
    if !(parts[5].starts_with("N") || parts[5].starts_with("P")) || !digits(parts[5].sub_string(1)) { return (); }
    #{ length: parts[0], width: parts[1], thick: parts[2], x: parts[3].sub_string(1), y: parts[4].sub_string(1), screw: parts[5] }
}
// "" when the value is a whole number from low to high
fn range_problem(name, letter, value, low, high, page) {
    let v = parse_float(value);
    if !shown(value).contains(".") && v >= low && v <= high { return ""; }
    let text = name + ": " + letter + " must be " + shown(low.to_string());
    text + " to " + shown(high.to_string()) + " mm in 1 mm steps " + page
}
fn size_problem(name, code, page) {
    let all = cell("lists", "T", "items");
    let thick = shown(code.thick);
    if !listed(all, thick) { return not_listed(name, "T", code.thick, " " + page, all); }
    let found = range_problem(name, "A", code.length, num("thick", thick, "A_min"), num("thick", thick, "A_max"), page);
    if found != "" { return found; }
    found = range_problem(name, "B", code.width, num("thick", thick, "B_min"), num("thick", thick, "B_max"), "for T " + thick + " " + page);
    if found != "" { return found; }
    if parse_float(code.length) < parse_float(code.width) { return name + ": A must be B or more " + page; }
    ""
}
fn rule_problem(name, letter, value, least, most, page) {
    let v = parse_float(value);
    if v >= least && v <= most { return ""; }
    let text = name + ": " + letter + " must be " + shown(least.to_string());
    text + " to " + shown(most.to_string()) + " mm for this plate and screw " + page
}
fn hole_problem(typ, name, code, page) {
    let screws = cell("thick", shown(code.thick), "screws");
    if !listed(screws, code.screw) {
        let text = name + ": the screw hole " + code.screw + " is not listed for T " + shown(code.thick);
        return text + " " + page + "; listed: " + spelled(screws);
    }
    let found = range_problem(name, "X", code.x, num("types", typ, "X_min"), num("types", typ, "X_max"), page);
    if found == "" { found = range_problem(name, "Y", code.y, num("types", typ, "Y_min"), num("types", typ, "Y_max"), page); }
    if found != "" { return found; }
    let wall = num("drawing", "wall", "value");
    let head = num("holes", code.screw, "d");
    if table("holes", code.screw, "d1") != () { head = num("holes", code.screw, "d1"); }
    let a = parse_float(code.length);
    let b = parse_float(code.width);
    let apart = head + 2.0 * wall;
    let edge = head / 2.0 + wall;
    let most = a - apart;
    if num("types", typ, "columns") == 3.0 { most = a / 2.0 - edge; }
    found = rule_problem(name, "X", code.x, apart, most, page);
    if found != "" { return found; }
    if num("types", typ, "rows") == 1.0 { return rule_problem(name, "Y", code.y, edge, b - edge, page); }
    rule_problem(name, "Y", code.y, apart, b - apart, page)
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(typ, rest);
    if code == () { return (); }
    let page = "(2019 US catalog p." + cell("types", typ, "page") + ")";
    let name = typ + "-" + rest;
    let found = size_problem(name, code, page);
    if found == "" && code.screw != "" { found = hole_problem(typ, name, code, page); }
    found
}
fn suggest(typ, rest) {                  // one hyphen is missing: names every real code with one more; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        if rest.sub_string(i - 1, 1) == "-" || rest.sub_string(i, 1) == "-" { continue; }
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if problem(typ, code) != "" { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + "-" + code;
    }
    if last == "" { refuse("invalid", "`" + typ + "-" + rest + "` is not a MISUMI multi-layer slide plate ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + "-" + rest + ": did you mean " + names + last + "?");
}
fn hole_text(typ, screw) {
    if screw == "" { return ""; }
    let count = num("types", typ, "columns") * num("types", typ, "rows");
    let text = " " + shown(count.to_string()) + " holes d " + cell("holes", screw, "d") + " mm";
    if table("holes", screw, "d1") != () { text += " with a countersink d1 " + cell("holes", screw, "d1") + " x " + cell("holes", screw, "h") + " deep in the front face"; }
    text + ", centered on the plate as drawn."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.tail.to_string().to_upper();
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(typ, rest);
    let plain = shown(code.length) + "-" + shown(code.width) + "-" + shown(code.thick);
    let row = "PLAIN";
    let middle = (num("drawing", "t_lower", "value") + num("drawing", "t_upper", "value")) / 2.0;
    let a = parse_float(code.length);
    let b = parse_float(code.width);
    let params = #{ part_type: typ, a_len: a, b_w: b, thick: parse_float(code.thick) + middle };
    if code.screw != "" {
        plain += "-X" + shown(code.x) + "-Y" + shown(code.y) + "-" + code.screw;
        row = typ.sub_string(4) + "-" + code.screw;
        let x = parse_float(code.x);
        let y = parse_float(code.y);
        params.pitch_x = x;
        params.x_first = (a - x * (num("types", typ, "columns") - 1.0)) / 2.0;
        params.pitch_y = y;
        params.y_first = (b - y) / 2.0;
        if num("types", typ, "rows") == 1.0 { params.y_first = y; }
    }
    params.rest = plain;
    let number = typ + "-" + plain;
    let desc = "MISUMI " + number + " multi-layer slide plate, 2019 US catalog p." + cell("types", typ, "page");
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI." + hole_text(typ, code.screw);
    desc += " T is drawn at the middle of its printed limits -0.13/-0.03. The layers are one body.";
    #{ configuration: row, parameters: params, properties: #{ part_number: number, material: cell("types", typ, "material"), description: desc } }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, tail: parameters.rest }
}
