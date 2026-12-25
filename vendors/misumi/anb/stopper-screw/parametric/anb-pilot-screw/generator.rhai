// MISUMI HANS and HANB adjusting stopper screws: 2019 US catalog p.1695, one row per printed size for the fine (F) and the coarse (C) thread.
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
fn whole(text) { digits(text) && !text.starts_with("0") }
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
fn page(typ) { "(2019 US catalog p." + cell("types", typ, "page") + ")" }
fn row_key(typ, size) { size + cell("types", typ, "thread") }               // 8F is M8 fine thread, 8C is M8 coarse thread
fn list_key(typ, size) { cell("types", typ, "list") + "-" + size }          // the lengths of a type; several types share one list
fn in_range(key, length) {
    let value = 1.0 * parse_int(length);
    value >= tnum("lengths", key, "l_min") && value <= tnum("lengths", key, "l_max")
}
fn offered(typ, size, length) {
    if !listed(cell("types", typ, "sizes"), size) { return false; }
    let key = list_key(typ, size);
    if cell("types", typ, "mode") == "selectable" { return listed(cell("lengths", key, "lengths"), length); }
    whole(length) && in_range(key, length)
}
fn split_sizes(typ, run) {              // every real code that has one hyphen more than a run of digits
    let names = "";
    let last = "";
    for i in 1..run.len() {
        let size = run.sub_string(0, i);
        let rest = run.sub_string(i);
        if !offered(typ, size, rest) { continue; }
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
    text += " " + page(typ);
    text += "; listed: " + spelled(cell("types", typ, "sizes"));
    let other = cell("types", typ, "coarse");
    if other == "" { return text; }
    if !listed(cell("types", other, "sizes"), size) { return text; }
    text += "; M" + size;
    text += " is printed with coarse thread only: " + other;
    text + size
}
fn range_text(key) { cell("lengths", key, "l_min") + " to " + cell("lengths", key, "l_max") + " mm" }
fn no_length(typ, size, name) {
    let key = list_key(typ, size);
    let text = name + ": L is missing " + page(typ);
    if cell("types", typ, "mode") == "configurable" {
        text += "; " + range_text(key);
        text += " in 1 mm steps, such as " + typ + size;
        return text + "-" + cell("lengths", key, "l_min");
    }
    let lengths = cell("lengths", key, "lengths");
    text += "; listed: " + spelled(lengths);
    text += ", such as " + typ + size;
    text + "-" + lengths.split("|")[0]
}
fn selectable_problem(typ, size, length, name) {
    let lengths = cell("lengths", list_key(typ, size), "lengths");
    if listed(lengths, length) { return ""; }
    let text = name + ": L " + length;
    text += " mm is not listed for " + typ + size;
    text += " " + page(typ);
    text += "; listed: " + spelled(lengths);
    let other = cell("types", typ, "sibling");
    if other == "" { return text; }
    if !offered(other, size, length) { return text; }
    text += "; did you mean " + other + size;
    text + "-" + length + "?"
}
fn configurable_problem(typ, size, length, name) {
    if !whole(length) { return name + ": L " + length + " is not a whole number of millimeters " + page(typ); }
    let key = list_key(typ, size);
    if in_range(key, length) { return ""; }
    let text = name + ": L " + length;
    text += " mm is outside the printed range " + range_text(key);
    text += " of " + typ + size;
    text + " " + page(typ)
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
    if length == "" { return no_length(typ, size, name); }
    if cell("types", typ, "mode") == "selectable" { return selectable_problem(typ, size, length, name); }
    configurable_problem(typ, size, length, name)
}
fn described(number, callout) {
    let text = "MISUMI " + number + " adjusting stopper screw with a hexagon socket and flats at the tip with a spherical tip and one nut, " + callout;
    text += " mm, 2019 US catalog p.1695. The threads are cosmetic; the place of the loose nut is not on the page. The drill point of the socket and the end chamfers have no printed size and are left out.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn callout_of(size, key) { "M" + size + " x " + cell("sizes", key, "pitch") }
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string();
    let length = "";
    if fields.length_code != () { length = fields.length_code.to_string(); }
    if !digits(size) { refuse("invalid", "`" + typ + size + "` is not a MISUMI ANB, ANS, HANS, ANH and ANK adjusting stopper screw ordering code"); }
    let wrong = problem(typ, size, length);
    if wrong != "" { refuse("invalid", wrong); }

    let key = row_key(typ, size);
    let number = typ + size;
    number += "-" + length;
    let callout = callout_of(size, key);
    let params = #{ part_type: typ, size_code: size, length_code: length, length: 1.0 * parse_int(length) };
    let props = #{ part_number: number, material: cell("types", typ, "material"), thread_callout: callout };
    props.hardness = cell("types", typ, "hardness");
    props.surface = cell("types", typ, "surface");
    props.included_nut = cell("types", typ, "nut");
    props.description = described(number, callout);
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length_code: parameters.length_code }
}
