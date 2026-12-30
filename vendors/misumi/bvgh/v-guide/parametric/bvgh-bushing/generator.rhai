// MISUMI BVGBS 90 degree V-guide bushings: 2019 US catalog p.725, one configuration row per printed size.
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
fn unreadable(code) { refuse("invalid", "`" + code + "` is not a MISUMI BVGBS 90 degree V-guide bushings ordering code"); }
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, no, spec) {
    let name = typ + no + "-" + spec;
    if !is_listed(no) { return not_listed(typ, no, name); }
    if spec == "C" || spec == "E" { return ""; }
    let text = name + ": specification " + spec + " is not printed ";
    text + page_of(typ) + "; printed: C (fixed) and E (eccentric)"
}
fn is_code(typ, rest) {
    let parts = rest.split("-");
    if parts.len() != 2 { return false; }
    if !starts_with_digit(parts[0]) || parts[1] == "" { return false; }
    problem(typ, parts[0], parts[1]) == ""
}
fn hint(typ, rest) {
    if !is_listed(rest) { return ""; }
    let stem = typ + rest;
    let text = stem + ": add the specification: " + stem;
    text += "-C (fixed) or " + stem;
    text + "-E (eccentric) " + page_of(typ)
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
fn describe(typ, number) {
    let text = "MISUMI " + number + " 90 degree V-guide bushing, 2019 US catalog p.";
    text += shown("types", typ, "page") + ". ";
    text += "Axis X, the end face of the head at x = 0. ";
    text += "On the eccentric bushing the bore lies X above the shank axis (+Z), toward a corner of the hexagon. ";
    text += "The chamfers of the drawing have no printed size and are left out. ";
    text + "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let no = fields.no_code.to_upper();
    let spec = fields.spec_code.to_upper();
    let key = no + "-" + spec;
    if !starts_with_digit(no) { unreadable(typ + key); }
    let wrong = problem(typ, no, spec);
    if wrong != "" { refuse("invalid", wrong); }
    let offset = "none";
    if spec == "E" { offset = shown("sizes", key, "X") + " mm"; }
    let number = typ + key;
    let props = #{ part_number: number, material: shown("types", typ, "material"), applicable_screw: shown("sizes", key, "screw"), eccentricity: offset,
        wheel_middle_to_plate: shown("sizes", key, "H") + " mm", description: describe(typ, number) };
    let params = #{ part_type: typ, no_code: no, spec_code: spec };
    #{ configuration: key, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, no_code: parameters.no_code, spec_code: parameters.spec_code }
}
