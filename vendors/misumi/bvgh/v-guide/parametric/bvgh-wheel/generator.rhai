// MISUMI BVGH, BVGHS and BVGHT 90 degree V-guide wheels: 2019 US catalog p.724, one configuration row per printed size.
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
fn unreadable(code) { refuse("invalid", "`" + code + "` is not a MISUMI BVGH, BVGHS and BVGHT 90 degree V-guide wheels ordering code"); }
fn problem(typ, no) {
    if table("sizes", typ + no, "seal") != () { return ""; }
    not_listed(typ, no, typ + no)
}
fn describe(typ, number) {
    let text = "MISUMI " + number + " 90 degree V-guide wheel, 2019 US catalog p.";
    text += shown("types", typ, "page") + ". ";
    text += "Axis X, the middle of the V groove at x = 0. ";
    text += "Outer ring, inner ring, balls and shields are drawn as one solid with flat sides. ";
    text += "The relief groove (G, H) is a printed reference size. The land K follows from A, MDW Inside and MDW Outside. ";
    text + "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let no = fields.no_code.to_upper();
    if !starts_with_digit(no) { unreadable(typ + no); }
    let wrong = problem(typ, no);
    if wrong != "" { refuse("invalid", wrong); }
    let number = typ + no;
    let props = #{ part_number: number, material: shown("types", typ, "material"), hardness: shown("types", typ, "hardness"), temperature: shown("types", typ, "temperature"),
        seal: shown("sizes", number, "seal"), radial_load: shown("sizes", number, "radial_load") + " N", thrust_load: shown("sizes", number, "thrust_load") + " N", description: describe(typ, number) };
    let params = #{ part_type: typ, no_code: no };
    #{ configuration: number, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, no_code: parameters.no_code }
}
