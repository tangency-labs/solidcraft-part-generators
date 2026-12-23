// Crush pads for set screws (SEPN, SEPNS, PACK-SEPN, PACK-SEPNS): MISUMI 2019 US catalog p.2410.
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () || value.to_string() == "" {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn spelled(items, prefix) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += prefix + item;
    }
    text
}
fn row_of(typ, size) {                  // the data row: a pack holds the same pad
    let base = typ;
    if typ.starts_with("PACK-") { base = typ.sub_string(5); }
    base + size
}
// Why the page does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, size) {
    let sizes = cell("types", typ, "sizes");
    if listed(sizes, size) { return ""; }
    let text = typ + size + ": " + typ + " is not offered in M" + size;
    text += " (2019 US catalog p.2410); offered: " + spelled(sizes, "M");
    if !typ.ends_with("SEPNS") { return text; }
    let plain = typ.sub_string(0, typ.len() - 1);
    if listed(table("types", plain, "sizes"), size) {
        text += "; the standard thickness pad is " + plain + size;
    }
    text
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string();
    for c in size.split("") {
        if c != "" && !("0123456789".contains(c)) {
            refuse("invalid", "`" + typ + size.to_upper() + "` is not a MISUMI soft tip set screws and crush pads ordering code");
        }
    }
    let wrong = problem(typ, size);
    if wrong != "" { refuse("invalid", wrong); }
    let number = typ + size;
    let desc = "MISUMI " + number + " " + cell("types", typ, "name");
    desc += " for M" + size + " set screws, 2019 US catalog p.2410. d at its printed upper limit (0/-0.3).";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size };
    let props = #{ part_number: number, material: cell("types", typ, "material"), package_quantity: cell("types", typ, "package_qty"), description: desc };
    #{ configuration: row_of(typ, size), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
