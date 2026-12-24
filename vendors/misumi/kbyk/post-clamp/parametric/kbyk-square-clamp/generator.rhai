// BLQD to SLQD (square and round bore) and BLQQD to SLQQD (two square bores) post clamps: MISUMI 2019 US catalog p.2271.
fn cell(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let name = tbl + "/" + row;
        name += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value
}
fn listed(items, wanted) {
    for item in items.to_string().split("|") { if item == wanted { return true; } }
    false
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
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let d = fields.d_code.to_string().to_upper();
    let number = typ + d;
    if !digits(d) { refuse("invalid", "`" + number + "` is not a MISUMI BLQD to SLQQD square-bore post clamps ordering code"); }
    let page = cell("types", typ, "page").to_string();
    let items = cell("lists", "d", "items");
    if !listed(items, d) {
        let text = number + ": D " + d + " mm is not listed ";
        text += "(2019 US catalog p." + page + "); listed: ";
        refuse("invalid", text + spelled(items));
    }
    let round = cell("types", typ, "right_bore") == "round";
    let desc = "MISUMI " + number + " post clamp, ";
    if round { desc += "square bore and round bore"; } else { desc += "two square bores"; }
    desc += " at right angles, 2019 US catalog p." + page + ".";
    desc += " The square bore is drawn at the middle of its printed D8 limits.";
    desc += " The slit at the second bore has no printed width: " + cell("sizes", d, "W").to_string() + " mm is scaled from the drawing.";
    desc += " Not modeled: the loose cap screws, edge breaks. Tapped holes are cosmetic threads.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let row = "QQD" + d;
    if round { row = "QD" + d; }
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: table("types", typ, "surface") };
    props.accessories = cell("types", typ, "accessories");
    props.description = desc;
    #{ configuration: row, parameters: #{ part_type: typ, d_code: d }, properties: props }
}

fn fields(configuration, parameters) { #{ part_type: parameters.part_type, d_code: parameters.d_code } }
