// MISUMI BV2GU 90 degree V-guide units with two carriages: 2019 US catalog p.724, one configuration row per printed size.
fn missing(tbl, row, col) {
    let cell = tbl + "/" + row;
    cell += "/" + col + " has no value";
    refuse("invalid", "a table value the reader needs is missing: " + cell);
}
fn shown(tbl, row, col) {               // a printed cell as text
    let value = table(tbl, row, col);
    if value == () { missing(tbl, row, col); }
    value.to_string()
}
fn listed_numbers() {
    let text = "";
    for item in shown("lists", "no", "items").split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn is_listed(no) {
    for item in shown("lists", "no", "items").split("|") { if item == no { return true; } }
    false
}
fn starts_with_digit(text) {
    if text == "" { return false; }
    let first = text.sub_string(0, 1);
    "0123456789".contains(first)
}
fn page_of(typ) { "(2019 US catalog p." + shown("types", typ, "page") + ")" }
fn not_listed(typ, no, name) {
    let text = name + ": No. " + no + " is not listed ";
    text += page_of(typ) + "; listed: ";
    text + listed_numbers()
}
fn unreadable(code) { refuse("invalid", "`" + code + "` is not a MISUMI BV2GU 90 degree V-guide units with two carriages ordering code"); }
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () { missing(tbl, row, col); }
    value.to_float()
}
fn whole(text) {                        // a length as the page prints it: digits only, no leading zero
    if text == "" || text.starts_with("0") { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn alteration_of(text) { if text.starts_with("MTC") { "MTC" } else { "" } }
fn length_of(text) { if text.starts_with("MTC") { text.sub_string(3) } else { text } }
fn off_step(typ, no, text, over) {      // between two printed lengths: names both
    let value = parse_int(length_of(text));
    let low = shown("sizes", no, "l_min");
    let step = shown("drawing", "length_step", "value");
    let stem = typ + no + "-" + alteration_of(text);
    let below = value - over;
    let above = below + parse_int(step);
    let out = typ + no + "-" + text + ": L ";
    out += length_of(text) + " mm is not offered, only " + step;
    out += " mm steps from " + low + " mm ";
    out += page_of(typ) + "; nearest: " + stem;
    out += below.to_string() + " and " + stem;
    out + above.to_string()
}
fn outside(typ, no, text) {
    let out = typ + no + "-" + text + ": L ";
    out += length_of(text) + " mm is outside the printed range ";
    out += shown("sizes", no, "l_min") + " to ";
    out += shown("sizes", no, "l_max") + " mm ";
    out + page_of(typ)
}
fn altered_wrong(name, typ, alt) {      // MTC belongs to one type
    if alt == "" { return ""; }
    let right = shown("alterations", alt, "part_type");
    if right == typ { return ""; }
    let out = name + ": MTC (electroless nickel plating) is printed for ";
    out += right + " only (2019 US catalog p.";
    out + shown("alterations", alt, "page") + ")"
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, no, text) {
    let name = typ + no + "-" + text;
    if !is_listed(no) { return not_listed(typ, no, name); }
    let wrong = altered_wrong(name, typ, alteration_of(text));
    if wrong != "" { return wrong; }
    let length = length_of(text);
    if !whole(length) {
        return name + ": " + text + " is not a length in whole millimeters, such as 640 " + page_of(typ);
    }
    let value = parse_float(length);
    let low = tnum("sizes", no, "l_min");
    if value < low || value > tnum("sizes", no, "l_max") { return outside(typ, no, text); }
    let over = (value - low) % tnum("drawing", "length_step", "value");
    if over != 0.0 { return off_step(typ, no, text, over.to_int()); }
    if value < tnum("two", no, "two_min") { return too_short(typ, no, text); }
    ""
}
fn is_code(typ, rest) {                 // rest: <No.>-<L> or <No.>-MTC<L>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 2 { return false; }
    if !starts_with_digit(parts[0]) || parts[1] == "" { return false; }
    problem(typ, parts[0], parts[1]) == ""
}
fn add_length(typ, no) {
    let low = shown("two", no, "two_min");
    let stem = typ + no;
    let out = stem + ": add the length L, " + stem;
    out += "-" + low + " to " + stem;
    out += "-" + shown("sizes", no, "l_max") + " in ";
    out += shown("drawing", "length_step", "value") + " mm steps ";
    out + page_of(typ)
}
fn hint(typ, rest) {
    if is_listed(rest) { return add_length(typ, rest); }
    ""
}
fn suggest(typ, rest) {                 // a hyphen is missing: names every real code with one more; always refuses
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
    if last == "" {
        let better = hint(typ, rest);
        if better != "" { refuse("invalid", better); }
        unreadable(typ + rest);
    }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn too_short(typ, no, text) {
    let out = typ + no + "-" + text + ": printed " + page_of(typ);
    out += " but not made, because the wheels of two carriages do not all fit on a rail of L ";
    out += text + " mm; L ";
    out += shown("two", no, "two_min") + " mm and longer are made";
    out
}
fn describe(typ, number) {
    let text = "MISUMI " + number + " 90 degree V-guide unit with two carriages, 2019 US catalog p.";
    text += shown("types", typ, "page") + ". ";
    text += "The rail runs along X with its underside at z = 0; fixed bushings at +Y, adjusting bushings at -Y, plate above the rail. ";
    text += "Threads of the plate are plain holes of the nominal diameter. Washers, hexagon sockets and bearing parts are not drawn; screw heads from p.2378. ";
    text += "Every adjusting bushing is turned so that its wheel axis lies on the printed Y2, which moves it along the rail by X. ";
    text += "The places of the carriages on the rail, 5 mm apart, are an illustration. ";
    text + "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let no = fields.no_code.to_upper();
    let text = fields.length_code.to_upper();
    if !starts_with_digit(no) { unreadable(typ + no + "-" + text); }
    let wrong = problem(typ, no, text);
    if wrong != "" { refuse("invalid", wrong); }
    let length = parse_float(length_of(text));
    let holes = (length - 2.0 * tnum("drawing", "hole_end", "value")) / tnum("drawing", "hole_pitch", "value") + 1.0;
    let number = typ + no + "-" + text;
    let params = #{ part_type: typ, no_code: no, length_code: text, rail_length: length, hole_count: holes };
    let props = #{ part_number: number, material: shown("types", typ, "material"), surface: shown("types", typ, "surface"), wheels: shown("sizes", no, "wheel"), fixed_bushings: shown("sizes", no, "fixed_bushing"),
        adjusting_bushings: shown("sizes", no, "adjusting_bushing"), screws: shown("sizes", no, "screw"), mounting_threads: shown("sizes", no, "d1") + " through", description: describe(typ, number) };
    #{ configuration: no, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, no_code: parameters.no_code, length_code: parameters.length_code }
}
