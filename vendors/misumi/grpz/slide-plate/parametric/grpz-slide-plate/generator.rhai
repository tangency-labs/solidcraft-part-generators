// MISUMI configurable slide plates: 2019 US catalog p.734. The words and the order of every refusal are the checker's (src/catalogue.py).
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
// A-B-T-<screw>; () when the text is not written this way
fn split_code(rest) {
    let parts = rest.split("-");
    if parts.len() != 4 { return (); }
    for i in 0..3 { if !number_shaped(parts[i]) { return (); } }
    if !(parts[3].starts_with("P") || parts[3].starts_with("Z")) || !digits(parts[3].sub_string(1)) { return (); }
    #{ length: parts[0], width: parts[1], thick: parts[2], screw: parts[3] }
}
// The value of a column of the line whose range holds `value`; "" when there is none
fn stepped(tbl, typ, value, low, high, column) {
    let v = parse_float(value);
    if shown(value).contains(".") { return ""; }
    for i in 1..6 {
        let key = typ + "-" + i.to_string();
        if table(tbl, key, column) != () { if v >= num(tbl, key, low) && v <= num(tbl, key, high) { return cell(tbl, key, column); } }
    }
    ""
}
fn length_problem(typ, name, code, page) {
    if stepped("x_pitch", typ, code.length, "A_min", "A_max", "X") != "" { return ""; }
    let least = cell("x_pitch", typ + "-1", "A_min");
    let most = least;
    for i in 1..6 { if table("x_pitch", typ + "-" + i.to_string(), "A_max") != () { most = cell("x_pitch", typ + "-" + i.to_string(), "A_max"); } }
    let text = name + ": A must be " + least + " to " + most;
    text + " mm in 1 mm steps for " + typ + " " + page
}
fn width_problem(typ, name, code, page) {
    let b = parse_float(code.width);
    if shown(code.width).contains(".") || b < num("types", typ, "B_min") || b > num("types", typ, "B_max") {
        let text = name + ": B must be ";
        text += cell("types", typ, "B_min") + " to ";
        text += cell("types", typ, "B_max");
        let said = text + " mm in 1 mm steps for ";
        said += typ + " ";
        said += page;
        return said;
    }
    if table("types", typ, "B_clear") != () {
        if b > num("types", typ, "B_clear") {
            let text = name + ": ";
            text += typ + " with B over ";
            text += cell("types", typ, "B_clear") + " mm is not modeled ";
            text += page;
            let said = text + ": ";
            said += cell("types", typ, "reason");
            return said;
        }
    }
    if parse_float(code.length) < b {
        let said = name + ": A must be B or more ";
        said += page;
        return said;
    }
    ""
}
// Why the code is not made here, or "" when it is; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(rest);
    if code == () { return (); }
    let page = "(2019 US catalog p." + cell("types", typ, "page") + ")";
    let name = typ + "-" + rest;
    let all = cell("lists", "T", "items");
    let thick = shown(code.thick);
    if !listed(all, thick) { return not_listed(name, "T", code.thick, " " + page, all); }
    let found = length_problem(typ, name, code, page);
    if found == "" { found = width_problem(typ, name, code, page); }
    if found != "" { return found; }
    let screws = cell("types", typ, "screws_" + thick);
    if listed(screws, code.screw) { return ""; }
    let text = name + ": the screw hole " + code.screw + " is not listed for " + typ + " with T " + thick;
    text + " " + page + "; listed: " + spelled(screws)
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
    if last == "" { refuse("invalid", "`" + typ + "-" + rest + "` is not a MISUMI configurable slide plate ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + "-" + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.tail.to_string().to_upper();
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" && wrong.contains(" is not modeled ") { refuse("not_modelled", wrong); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(rest);
    let plain = shown(code.length) + "-" + shown(code.width) + "-" + shown(code.thick) + "-" + code.screw;
    let a = parse_float(code.length);
    let b = parse_float(code.width);
    let places = cell("types", typ, "places");
    let columns = 2.0;
    if listed(places, "A3") { columns = 3.0; }
    let step = parse_float(stepped("x_pitch", typ, code.length, "A_min", "A_max", "X"));
    let params = #{ part_type: typ, rest: plain, a_len: a, b_w: b, thick: parse_float(code.thick), pitch_x: step, x_first: (a - step * (columns - 1.0)) / 2.0 };
    let across = stepped("y_pitch", typ, code.width, "B_min", "B_max", "Y");
    params.y_first = b / 2.0;
    params.pitch_y = 0.0;
    if across != "" { params.pitch_y = parse_float(across); params.y_first = (b - parse_float(across)) / 2.0; }
    let number = typ + "-" + plain;
    let desc = "MISUMI " + number + " oil free slide plate, 2019 US catalog p." + cell("types", typ, "page");
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI. " + places.split("|").len().to_string() + " holes d ";
    desc += cell("holes", code.screw, "d") + " mm, " + cell("holes", code.screw, "head") + " d1 " + cell("holes", code.screw, "d1");
    desc += " x " + cell("holes", code.screw, "h") + " deep in the front face, centered on the plate as drawn.";
    desc += " The solid lubricant plugs, the edge chamfers C1 and C0.5 of the two faces and the included screws are not drawn.";
    let props = #{ part_number: number, material: cell("types", typ, "material"), description: desc };
    #{ configuration: typ.sub_string(4) + "-" + code.screw, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, tail: parameters.rest }
}
