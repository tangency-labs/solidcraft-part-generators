// MISUMI leveling bolts, hexagon end: 2019 US catalog p.3181, one row per printed thread size.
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
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn cell(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () { return ""; }
    value.to_string()
}
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let gap = tbl;
        gap += "/" + row;
        gap += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + gap);
    }
    // Numeric table cells already carry a number; preserve its runtime type.
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn row_key(typ, size) {                 // the M24 and M30 of the fine thread type FJKBB have their own rows
    if typ == "FJKBB" && size != "20" { return size + "F"; }
    size
}
fn valid(typ, size, length) {
    if !listed(cell("types", typ, "sizes"), size) { return false; }
    if cell("types", typ, "selectable") != "yes" { return length == ""; }
    let lengths = cell("lengths", typ + size, "lengths");
    lengths != "" && listed(lengths, length)
}
fn split_sizes(typ, run) {              // every real code that has one hyphen more than a run of digits
    let names = "";
    let last = "";
    for i in 1..run.len() {
        let size = run.sub_string(0, i);
        let rest = run.sub_string(i);
        if !valid(typ, size, rest) { continue; }
        if names != "" { names += " or "; }
        names += last;
        last = typ + size;
        last += "-" + rest;
    }
    if names != "" && last != "" { names += " or "; }
    names + last
}
fn unlisted_size(typ, size, name) {
    let text = name + ": M" + size;
    text += " is not listed for " + typ;
    text += " (2019 US catalog p.3181); listed: ";
    text += spelled(cell("types", typ, "sizes"));
    if (typ == "FJKB" || typ == "FJKBS") && size == "30" {
        return text + "; M30 is made with fine thread only: FJKBB30";
    }
    if typ == "FJKBB" && (size == "12" || size == "16") {
        let hint = "; did you mean FJKB" + size;
        return text + hint + " (coarse thread)?";
    }
    if typ == "FJKBF" && size == "24" {
        return text + "; M24 is made with the fixed L of 112 mm: FJKB24";
    }
    text
}
fn selectable_problem(typ, size, length, name) {
    let lengths = cell("lengths", typ + size, "lengths");
    if length == "" {
        let text = name + ": L is missing (2019 US catalog p.3181); listed: ";
        text += spelled(lengths);
        text += ", such as " + typ + size;
        return text + "-" + lengths.split("|")[0];
    }
    if listed(lengths, length) { return ""; }
    let text = name + ": L " + length;
    text += " mm is not listed for " + typ + size;
    text += " (2019 US catalog p.3181); listed: " + spelled(lengths);
    let other = cell("types", typ, "fixed_type");
    if other == "" || !listed(cell("types", other, "sizes"), size) { return text; }
    if length != cell("sizes", row_key(other, size), "L") { return text; }
    text += "; did you mean " + other + size;
    text + " (L " + length + ")?"
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, size, length) {
    let name = typ + size;
    if length != "" { name += "-" + length; }
    if !listed(cell("types", typ, "sizes"), size) {
        let found = "";
        if length == "" { found = split_sizes(typ, size); }
        if found != "" { return name + ": did you mean " + found + "?"; }
        return unlisted_size(typ, size, name);
    }
    if cell("types", typ, "selectable") == "yes" { return selectable_problem(typ, size, length, name); }
    if length == "" { return ""; }
    fixed_problem(typ, size, length, name)
}
fn fixed_problem(typ, size, length, name) {
    let fixed = cell("sizes", row_key(typ, size), "L");
    let text = name + ": L of " + typ + size;
    text += " is fixed at " + fixed + " mm and is not part of the code (2019 US catalog p.3181)";
    if length == fixed { return text + "; did you mean " + typ + size + "?"; }
    let sibling = cell("types", typ, "sibling");
    if sibling == "" { return text; }
    let lengths = cell("lengths", sibling + size, "lengths");
    if lengths == "" || !listed(lengths, length) { return text; }
    text += "; did you mean " + sibling + size;
    text + "-" + length + "?"
}
fn described(number, typ, callout) {
    let text = "MISUMI " + number + " leveling bolt, " + callout;
    text += " mm, 2019 US catalog p.3181. The threads are cosmetic; the two thread end chamfers are scaled from the drawing, and the place of the loose nut and its chamfers are not dimensioned on the page.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string();
    let length = "";
    if fields.length_code != () { length = fields.length_code.to_string(); }
    if !digits(size) { refuse("invalid", "`" + typ + size + "` is not a MISUMI FJKB, FJKC and FJKF leveling bolts ordering code"); }
    let wrong = problem(typ, size, length);
    if wrong != "" { refuse("invalid", wrong); }

    let key = row_key(typ, size);
    let number = typ + size;
    let written = "NONE";
    let value = 0.0;
    if length == "" {
        value = tnum("sizes", key, "L");
    } else {
        number += "-" + length;
        written = length;
        value = 1.0 * parse_int(length);
    }
    let callout = "M" + size;
    callout += " x " + cell("sizes", key, "pitch");
    let params = #{ part_type: typ, size_code: size, length_code: written, length: value };
    let props = #{ part_number: number, material: cell("types", typ, "material"), thread_callout: callout };
    props.hardness = cell("types", typ, "hardness");
    props.surface = cell("types", typ, "surface");
    props.load_capacity = cell("sizes", key, "load_kn") + " kN (printed)";
    props.mass = cell("sizes", key, "mass_g") + " g (printed)";
    props.description = described(number, typ, callout);
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let length = ();
    if parameters.length_code != "NONE" { length = parameters.length_code; }
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length_code: length }
}
