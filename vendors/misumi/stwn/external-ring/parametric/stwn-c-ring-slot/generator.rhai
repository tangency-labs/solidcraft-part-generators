// MISUMI STWN and STWS external retaining rings, No. 8 and less: MISUMI 2019 US catalog p.2459.
fn page() {
    "2019 US catalog p.2459"
}

fn numeric(text) {
    let parts = text.split(".");
    if parts.len() > 2 { return false; }
    text != "."
}

// The listed spellings next to a number: the same number written differently, or the closest below and above.
fn nearest(listed, wanted) {
    let value = parse_float(wanted);
    let below = "";
    let above = "";
    for item in listed {
        let n = parse_float(item);
        if n == value { return [item]; }
        if n < value { below = item; }
        if n > value && above == "" { above = item; }
    }
    let found = [];
    if below != "" { found.push(below); }
    if above != "" { found.push(above); }
    found
}

fn either(head, items) {
    let text = "";
    for item in items {
        if text != "" { text += " or "; }
        text += head + item;
    }
    text
}

fn sizes(typ) {
    table("types", typ, "sizes_text").to_string().split(", ")
}

fn has(items, wanted) {
    for item in items {
        if item == wanted { return true; }
    }
    false
}

fn unlisted(typ, size) {
    let list = table("types", typ, "sizes_text").to_string();
    let text = typ + size + ": No. " + size + " is not listed for " + typ;
    text += " (" + page() + "); listed: " + list;
    if numeric(size) {
        text += "; did you mean " + either(typ, nearest(sizes(typ), size)) + "?";
        let other = "STWS";
        if typ == "STWS" { other = "STWN"; }
        if has(sizes(other), size) { text += " No. " + size + " is listed for " + other + ": " + other + size + "."; }
    }
    refuse("invalid", text);
}

fn properties(typ, number) {
    let desc = "MISUMI " + table("types", typ, "name") + " " + number + ", " + page();
    desc += ". Printed sizes; unsized outlines are appearance, approximate. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "finish"), description: desc }
}

fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let size = fields.size_code.to_string();
    if !has(sizes(typ), size) { unlisted(typ, size); }
    let row = typ + size;
    if table("sizes", row, "key") == () {
        refuse("invalid", typ + size + ": this ring has another shape and is made by another design of this generator");
    }
    let params = #{ part_type: typ, size_code: size };
    #{ configuration: row, parameters: params, properties: properties(typ, typ + size) }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
