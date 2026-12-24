// MISUMI lock nuts: 2019 US catalog p.1715, one row per printed thread size.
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
fn row_key(typ, size) { size + cell("types", typ, "suffix") }      // the thick bolts and the stainless washers have their own rows
fn misprinted(typ, size, length, name) {        // the size table is headed LNV and LNVM, the type table and the example say LVN
    let meant = cell("misprints", typ, "meant");
    let text = name + ": the type is " + meant;
    text += " " + page(meant);
    text += "; only the head of the size table reads " + typ;
    if length != "" || !listed(cell("types", meant, "sizes"), size) { return text; }
    text += "; did you mean " + meant + size;
    text + "?"
}
fn unlisted_size(typ, size, name) {
    let text = name + ": M" + size;
    text += " is not listed for " + typ;
    text += " " + page(typ);
    text + "; listed: " + spelled(cell("types", typ, "sizes"))
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, size, length) {
    let name = typ + size;
    if length != "" { name += "-" + length; }
    if cell("misprints", typ, "meant") != "" { return misprinted(typ, size, length, name); }
    if !listed(cell("types", typ, "sizes"), size) { return unlisted_size(typ, size, name); }
    if length == "" { return ""; }
    let text = name + ": a lock nut has no length in its code " + page(typ);
    text += "; did you mean " + typ + size;
    text + "?"
}
fn described(number, callout) {
    let text = "MISUMI " + number + " lock nut, " + callout;
    text += " mm, 2019 US catalog p.1715. The thread is cosmetic.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn callout_of(key, size) { "M" + size + " x " + cell("sizes", key, "pitch") }
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string();
    let length = "";
    if fields.length_code != () { length = fields.length_code.to_string(); }
    if !digits(size) { refuse("invalid", "`" + typ + size + "` is not a MISUMI SJK, LVW, LVG, LVB, LLVB and LVN leveling part ordering code"); }
    for c in length.split("") {              // a text field takes letters too: LVW12-20NR is no code of this page
        if c == "" || c == "." || digits(c) { continue; }
        refuse("invalid", "`" + typ + size + "-" + length.to_upper() + "` is not a MISUMI SJK, LVW, LVG, LVB, LLVB and LVN leveling part ordering code");
    }
    let wrong = problem(typ, size, length);
    if wrong != "" { refuse("invalid", wrong); }

    let number = typ + size;
    let callout = callout_of(size, size);
    let params = #{ part_type: typ, size_code: size };
    let props = #{ part_number: number, material: cell("types", typ, "material"), thread_callout: callout };
    props.surface = cell("types", typ, "surface");
    props.description = described(number, callout);
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
