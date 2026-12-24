// MISUMI ALB33VS and ALB44VS configurable L blocks: 2019 US catalog pp.1895-1898. One configuration row per hole count and hole selection of both legs.
// The words and the order of every refusal are the checker's (src/catalogue.py).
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
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn num(tbl, key, column) { parse_float(cell(tbl, key, column)) }
fn text_or_blank(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () { return ""; }
    value.to_string()
}
fn listed(items, wanted) {
    let found = false;
    for item in items.split("|") { if item == wanted { found = true; } }
    found
}
fn spelled(items) {
    let text = "";
    for item in items.split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn size(text) {                         // a whole number of millimeters; "" when it is written in another way
    if !digits(text) || text.len() > 4 || text.starts_with("0") { return ""; }
    text
}
fn sized(part, letter) {                // T17 with its letter
    if !part.starts_with(letter) { return ""; }
    size(part.sub_string(1))
}
// W-T-A-B-hole-dowel-hole-dowel; () when the text is not written this way
fn split_code(rest) {
    let parts = rest.split("-");
    if parts.len() != 8 { return (); }
    let code = #{ w: size(parts[0]), t: sized(parts[1], "T"), a: sized(parts[2], "A"), b: sized(parts[3], "B") };
    code.hole = parts[4];
    code.dowel = parts[5];
    code.up = parts[6];
    code.pin = parts[7];
    for text in [code.w, code.t, code.a, code.b, code.hole, code.dowel, code.up, code.pin] {
        if text == "" { return (); }
    }
    code
}
fn outside(name, letter, value, lo, hi, page) {
    let number = parse_float(value);
    if number >= parse_float(lo) && number <= parse_float(hi) { return ""; }
    let text = name + ": " + letter + " " + value;
    text += " mm is outside the printed range " + lo;
    text += " to " + hi;
    text + " mm " + page
}
fn offered(name, item, list, place, page) {
    let items = cell("lists", list, "items");
    if listed(items, item) { return ""; }
    let text = name + ": " + item + " is not a printed ";
    text += place + " " + page;
    text + "; printed: " + spelled(items)
}
fn size_problem(typ, name, code, page) {
    let widths = cell("types", typ, "widths");
    if !listed(widths, code.w) {
        let text = name + ": W " + code.w;
        text += " mm is not printed " + page;
        return text + "; printed: " + spelled(widths);
    }
    let found = outside(name, "T", code.t, cell("types", typ, "t_min"), cell("types", typ, "t_max"), page);
    if found == "" { found = outside(name, "A", code.a, cell("types", typ, "a_min"), cell("types", typ, "a_max"), page); }
    if found != "" { return found; }
    if code.b == text_or_blank("types", typ, "b_open") {
        let text = name + ": B " + code.b;
        text += " mm is printed, but the last hole of the base would lie under the upright leg and the page prints no depth for it ";
        return text + page;
    }
    outside(name, "B", code.b, cell("types", typ, "b_min"), cell("types", typ, "b_max"), page)
}
fn short(value, least) {                // the 44VS types print a longer least B for a through hole
    if least == "" { return false; }
    parse_float(value) < parse_float(least)
}
fn hole_problem(typ, name, code, page) {
    let found = offered(name, code.hole, "hole", "hole of the base", page);
    if found != "" { return found; }
    let least = text_or_blank("types", typ, "n_b_min");
    if code.hole.starts_with("N") && short(code.b, least) {
        let text = name + ": with " + code.hole;
        text += " the page offers B " + least;
        return text + " to " + cell("types", typ, "b_max") + " mm " + page;
    }
    found = offered(name, code.dowel, "dowel", "dowel hole of the base", page);
    if found == "" { found = offered(name, code.up, "up", "hole of the upright leg", page); }
    if found == "" { found = offered(name, code.pin, "pin", "dowel hole of the upright leg", page); }
    found
}
// Why the catalog does not offer the code, or "" when it does.
fn problem(typ, rest) {
    let name = typ + rest;
    let code = split_code(rest);
    if code == () { return "`" + name + "` is not a MISUMI ALB33 and ALB44 L block ordering code"; }
    let page = "(2019 US catalog p." + cell("types", typ, "page") + ")";
    let found = size_problem(typ, name, code, page);
    if found == "" { found = hole_problem(typ, name, code, page); }
    found
}
fn describe(number, typ) {
    let text = "MISUMI " + number + " configurable L block, side holes in the upright leg, 2019 US catalog p." + cell("types", typ, "page");
    text += ". The dowel holes are drawn at the middle of their printed limits. Threads are cosmetic on an approximate tap drill, which is not printed.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.rest.to_string().to_upper();
    let wrong = problem(typ, rest);
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(rest);
    let number = typ + rest;
    let params = #{ part_type: typ, rest: rest, width_w: parse_float(code.w), thick_t: parse_float(code.t), height_a: parse_float(code.a) };
    params.length_b = parse_float(code.b);
    params.base_dowel_d = num("dowels", code.dowel, "drawn");
    params.up_dowel_d = num("dowels", code.pin, "drawn");
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface_treatment: cell("types", typ, "coating") };
    props.base_holes = cell("selection", code.hole, "text");
    props.base_dowel_holes = "2, " + cell("dowels", code.dowel, "text");
    props.upright_holes = cell("selection", code.up, "text");
    props.upright_dowel_holes = "2, " + cell("dowels", code.pin, "text");
    props.description = describe(number, typ);
    let row = cell("types", typ, "holes") + "-" + code.hole + "-" + code.up;
    #{ configuration: row, parameters: params, properties: props }
}
fn fields(configuration, parameters) { #{ part_type: parameters.part_type, rest: parameters.rest } }
