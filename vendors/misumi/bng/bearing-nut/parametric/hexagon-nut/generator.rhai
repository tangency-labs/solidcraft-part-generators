// BNCM (coarse) and BNSC (fine thread) hexagon bearing lock nuts: MISUMI 2019 US catalog p.1063, one row per size with a dot.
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
fn offers(typ, size) {
    let sizes = table("types", typ, "sizes");
    if sizes == () { return false; }        // not a type of this design
    listed(sizes, size)
}
// The real code meant by a size written with the M of the thread or with a letter that belongs to the type; "" when there is none.
fn near(typ, size) {
    let rest = size.sub_string(1);
    if size.starts_with("M") && offers(typ, rest) { return typ + rest; }
    for letter in ["C", "S"] {
        let whole = typ + letter;
        if size.starts_with(letter) && offers(whole, rest) { return whole + rest; }
    }
    ""
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, size) {
    if offers(typ, size) { return ""; }
    let page = "(2019 US catalog p.1063)";
    let text = typ + size + ": ";
    let pair = table("types", typ, "pair");
    if offers(pair, size) {
        text += "M" + size + " is printed with a ";
        text += table("types", pair, "thread") + " thread only ";
        return text + page + "; did you mean " + pair + size + "?";
    }
    let meant = near(typ, size);
    if meant != "" {
        if !size.starts_with("M") { text = typ + "-" + size + ": "; }     // the letter was read apart from the type: a separator stood there
        return text + "did you mean " + meant + "?";
    }
    text += "size " + size + " is not listed for ";
    text += typ + " " + page + "; listed: ";
    text + spelled(table("types", typ, "sizes"))
}
fn resolve(fields) {
    if fields.other_type != () {
        let other = fields.other_type.to_string();
        let text = other + ": " + table("other_types", other, "name");
        text += " are not modeled, only the types ";
        text += spelled(table("lists", "types", "items")) + " (2019 US catalog p.1063)";
        refuse("not_modelled", text);
    }
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_upper();
    let wrong = problem(typ, size);
    if wrong != "" { refuse("invalid", wrong); }
    let number = typ + size;
    let main_thread = table("sizes", size, table("types", typ, "thread"));
    let screw = table("sizes", size, "screw");
    let desc = "MISUMI " + number + " bearing lock nut, hexagon, " + main_thread;
    desc += ", 2019 US catalog p.1063. The main thread and the set-screw thread are plain holes at their major diameters, no helix. The set screw and the copper alloy set piece that come with the nut are not modeled. The 120 degrees between the two set-screw holes are measured from the drawing; not a printed dimension.";
    if typ == "BNSCC" { desc += " The round identification groove in the front of BNSCC is printed without a size and left out."; }
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size };
    let props = #{ part_number: number, main_thread: main_thread, set_screw_thread: screw, set_screw: table("types", typ, "set_screw"), material: table("types", typ, "material"), hardness: table("types", typ, "hardness"), surface: table("types", typ, "surface"), description: desc };
    #{ configuration: "M" + size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
