// MISUMI press-fit height adjusting pins (JPAT, JPAM, JPATF, JPAMF): 2019 US catalog p.1639, one row per printed d.
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn numeric(text) {                      // a digit, then digits and periods; the template also takes letters, so the shape is checked here
    if text == "" || text.starts_with(".") { return false; }
    for c in text.split("") { if c != "" && !("0123456789.".contains(c)) { return false; } }
    true
}
fn units(text, places) {                // 12.5 with 2 places is 1250; -1 when it is not a number with that many decimals at most
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) || parts[0].len() > 4 { return -1; }
    if parts[0].len() > 1 && parts[0].starts_with("0") { return -1; }
    let tail = "";
    if parts.len() == 2 {
        tail = parts[1];
        if !digits(tail) || tail.len() > places { return -1; }
    }
    while tail.len() < places { tail += "0"; }
    parse_int(parts[0] + tail)
}
fn written(value, places) {             // 1250 with 2 places is 12.50
    let text = value.to_string();
    if places == 0 { return text; }
    while text.len() <= places { text = "0" + text; }
    let cut = text.len() - places;
    text.sub_string(0, cut) + "." + text.sub_string(cut)
}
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
fn said(code, why, page) {
    let text = code + ": " + why;
    text += " (2019 US catalog p." + page;
    text + ")"
}
fn outside(letter, text, of, low, high, places, step) {
    let why = letter + " " + text + " is not offered" + of;
    why += ": " + written(low, places) + " to ";
    why += written(high, places) + " in " + step;
    why + " mm steps"
}
fn whole(typ, rest) { typ + rest }
fn unprinted(code) {
    said(code, "not written as the catalog prints it, such as JPAT8-15.00 or, with D, JPATF8-15.00-12", "1639")
}
fn read_rest(typ, rest) {               // [d, L] or [d, L, D] as written; () when the code has another shape
    let parts = rest.split("-");
    let count = 2;
    if table("types", typ, "form") == "configurable" { count = 3; }
    if parts.len() != count { return (); }
    for part in parts { if !numeric(part) { return (); } }
    parts
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, rest, read) {
    let code = whole(typ, rest);
    let size = read[0];
    if table("sizes", size, "l_min") == () {
        let why = "d " + size + " is not listed; listed: ";
        why += table("lists", "sizes", "items");
        return said(code, why, "1639");
    }
    let of = " for d " + size;
    let low = num("sizes", size, "l_min").to_int();
    let high = num("sizes", size, "l_max").to_int();
    let length = units(read[1], 2);
    if length < low || length > high { return said(code, outside("L", read[1], of, low, high, 2, "0.01"), "1639"); }
    if read.len() == 2 { return ""; }
    low = num("sizes", size, "D_min").to_int();
    high = num("sizes", size, "D_max").to_int();
    let outer = units(read[2], 0);
    if outer < low || outer > high { return said(code, outside("D", read[2], of, low, high, 0, "1"), "1639"); }
    ""
}
fn is_code(typ, rest) {
    let read = read_rest(typ, rest);
    if read == () { return false; }
    let wrong = problem(typ, rest, read);
    wrong == ""
}
fn suggest(typ, rest) {                 // names every real code that has one more hyphen, or says how a code is written; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = whole(typ, code);
    }
    if last == "" { refuse("invalid", unprinted(whole(typ, rest))); }
    if names != "" { names += " or "; }
    refuse("invalid", whole(typ, rest) + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.joined.to_upper();
    let read = read_rest(typ, rest);
    if read == () { suggest(typ, rest); }
    let wrong = problem(typ, rest, read);
    if wrong != "" { refuse("invalid", wrong); }

    let size = read[0];
    let length = units(read[1], 2);
    let order = size + "-" + written(length, 2);
    let outer = num("sizes", size, "D").to_int();
    if read.len() == 3 {
        outer = units(read[2], 0);
        order += "-" + outer.to_string();
    }
    let cham = num("drawing", "chamfer", "value");
    if outer - parse_int(size) == 1 { cham = num("drawing", "chamfer_small", "value"); }
    let number = typ + order;
    let desc = "MISUMI " + number + " height adjusting pin, press fit, 2019 US catalog p.1639.";
    desc += " All sizes are drawn at their nominal values; the chamfers are printed as C0.5 or less.";
    desc += " The relief groove under the head and the center hole have no printed size and are not drawn.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let limits = table("sizes", size, table("types", typ, "grade"));
    let params = #{ part_type: typ, order_code: order, length: length.to_float() / 100.0, outer_d: outer.to_float(), cham: cham };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), hardness: table("types", typ, "hardness"), d_tolerance: limits, description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.order_code }
}
