// NPN and NSPN cotter pins: MISUMI 2019 US catalog p.2460, one row per No.
fn page() {
    "2019 US catalog p.2460"
}

fn digits(text) {
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}

// Digits with at most one dot. The size field also takes letters, which parse_float() cannot read.
fn numeric(text) {
    let parts = text.split(".");
    if parts.len() > 2 || parts[0] == "" { return false; }
    for part in parts { if !digits(part) { return false; } }
    true
}

fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    // Numeric table cells already carry a number; preserve its runtime type.
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}

// The number of a listed No. or length.
fn listed_number(kind, item) {
    if kind == "sizes" { return tnum("sizes", item, "value"); }
    tnum("lengths", item, "value")
}

// The listed spellings next to a number: the same number written differently, or the closest below and above.
fn nearest(kind, listed, wanted) {
    let value = parse_float(wanted);
    let below = "";
    let above = "";
    for item in listed {
        let n = listed_number(kind, item);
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

fn unlisted(typ, size) {
    let list = table("types", typ, "sizes_text").to_string();
    let text = typ + size + ": No. " + size + " is not listed for " + typ;
    text += " (" + page() + "); listed: " + list;
    if numeric(size) {
        text += "; did you mean " + either(typ, nearest("sizes", list.split(", "), size)) + "?";
    }
    refuse("invalid", text);
}

fn properties(typ, number) {
    let desc = "MISUMI " + table("types", typ, "name") + " " + number + ", " + page();
    desc += ". Printed sizes; unsized outlines are appearance, approximate. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "finish"), description: desc }
}

fn lengths(size) {
    table("sizes", size, "L_list").to_string().split("|")
}

fn no_length(typ, size) {
    if table("sizes", size, "key") != () {
        let text = typ + size + ": add the length L (" + page() + "): ";
        let stem = typ + size + "-";
        let listed_lengths = lengths(size);
        text += either(stem, listed_lengths);
        refuse("invalid", text);
    }
    for key in table("types", typ, "sizes_text").to_string().split(", ") {
        joined(typ, size, key);
    }
    unlisted(typ, size);
}

fn joined(typ, size, key) {
    for n in lengths(key) {
        if size == key + n { run_in(typ, size, key, n); }
    }
}

fn run_in(typ, size, key, n) {
    let text = typ + size;
    text += ": did you mean " + typ;
    text += key + "-" + n + "?";
    refuse("invalid", text);
}

fn check_length(typ, size, length) {
    let listed = lengths(size);
    for n in listed {
        if n == length { return; }
    }
    let shown = "";
    for n in listed {
        if shown != "" { shown += ", "; }
        shown += n;
    }
    let text = typ + size + "-" + length + ": L " + length + " mm is not listed for No. " + size;
    text += " (" + page() + "); listed: " + shown;
    if !numeric(length) { refuse("invalid", text); }
    refuse("invalid", text + "; did you mean " + either(typ + size + "-", nearest("lengths", listed, length)) + "?");
}

fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let size = fields.size_code.to_string();
    if fields.length_code == () { no_length(typ, size); }
    let length = fields.length_code.to_string();
    if table("sizes", size, "key") == () { unlisted(typ, size); }
    check_length(typ, size, length);
    let params = #{ part_type: typ, size_code: size, L: tnum("lengths", length, "value") };
    #{ configuration: size, parameters: params, properties: properties(typ, typ + size + "-" + length) }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length_code: parameters.L.to_int().to_string() }
}
