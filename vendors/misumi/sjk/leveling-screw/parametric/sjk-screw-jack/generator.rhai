// MISUMI screw jacks: 2019 US catalog p.1714, one row per printed B, with and without the wrench holes in the nut (NR).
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
fn offered(typ, size, length) {
    if !listed(cell("types", typ, "sizes"), size) { return false; }
    listed(cell("sizes", size, "lengths"), length)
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
    let text = name + ": B " + size;
    text += " mm is not listed for " + typ;
    text += " " + page(typ);
    text += "; listed: " + spelled(cell("types", typ, "sizes"));
    let wide = cell("threads", size, "B");
    if wide == "" { return text; }
    text += "; the code has the width B, not the thread M" + size;
    text += ": did you mean " + typ + wide;
    text + "?"
}
fn stroke_problem(typ, size, stroke, name) {
    let listing = cell("sizes", size, "lengths");
    if stroke == "" {
        let text = name + ": S is missing " + page(typ);
        text += "; listed: " + spelled(listing);
        text += ", such as " + typ + size;
        return text + "-" + listing.split("|")[0];
    }
    if listed(listing, stroke) { return ""; }
    let text = name + ": S " + stroke;
    text += " mm is not listed for " + typ + size;
    text += " " + page(typ);
    text + "; listed: " + spelled(listing)
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, size, stroke, alt) {
    let name = typ + size;
    if stroke != "" { name += "-" + stroke; }
    if alt != "" { name += "-" + alt; }
    if !listed(cell("types", typ, "sizes"), size) {
        let found = "";
        if stroke == "" && alt == "" { found = split_sizes(typ, size); }
        if found != "" { return name + ": did you mean " + found + "?"; }
        return unlisted_size(typ, size, name);
    }
    let text = stroke_problem(typ, size, stroke, name);
    if text != "" || alt == "" || alt == "NR" { return text; }
    text = name + ": alteration " + alt;
    text += " is not printed " + page(typ);
    text + "; printed: NR"
}
fn described(number, callout) {
    let text = "MISUMI " + number + " screw jack, " + callout;
    text += " mm, 2019 US catalog p.1714. Drawn at the shortest printed L, the head on the nut. The thread is cosmetic; the length of the screw and the depth and height of the wrench holes are not printed.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn load_of(typ, size) {
    let column = "load_steel";
    if typ == "SJKS" { column = "load_stainless"; }
    cell("sizes", size, column) + " N (printed, theoretical reference value)"
}
fn length_range(stroke) { cell("strokes", stroke, "L_min") + " to " + cell("strokes", stroke, "L_max") + " mm" }
fn refuse_joined(typ, size, stroke, alt) {      // SJKS24-10NR: the hyphen before NR is missing
    let wrong = problem(typ, size, stroke, alt);
    if wrong != "" { refuse("invalid", wrong); }
    let head = typ + size;
    head += "-" + stroke;
    refuse("invalid", head + alt + ": did you mean " + head + "-" + alt + "?");
}
fn not_a_code(text) { refuse("invalid", "`" + text + "` is not a MISUMI SJK, LVW, LVG, LVB, LLVB and LVN leveling part ordering code"); }
fn letters(text) {
    if text == "" { return false; }
    for c in text.to_upper().split("") { if c != "" && !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(c)) { return false; } }
    true
}
fn leading_digits(text) {               // how many digits stand in front
    let count = 0;
    for c in text.split("") {
        if c == "" { continue; }
        if !digits(c) { return count; }
        count += 1;
    }
    count
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string();
    if !digits(size) { not_a_code(typ + size); }
    let stroke = "";
    if fields.length_code != () { stroke = fields.length_code.to_string(); }
    let alt = "";
    if fields.alt_code != () { alt = fields.alt_code.to_string().to_upper(); }
    if fields.joined != () {
        let tail = fields.joined.to_string().to_upper();
        if digits(stroke) && letters(tail) { refuse_joined(typ, size, stroke, tail); }
        if digits(tail) { tail = "." + tail; }      // 12.5: the point was read as a separator
        not_a_code(typ + size + "-" + stroke.to_upper() + tail);
    }
    let whole = typ + size;
    if stroke != "" { whole += "-" + stroke.to_upper(); }
    if alt != "" { whole += "-" + alt; }
    if alt != "" && (!letters(alt) || !digits(stroke)) { not_a_code(whole); }
    if stroke != "" && !digits(stroke) {     // a text field takes letters too: 10NR lacks its hyphen, NR alone lacks the stroke
        let count = leading_digits(stroke);
        alt = stroke.sub_string(count).to_upper();
        stroke = stroke.sub_string(0, count);
        if !letters(alt) { not_a_code(whole); }
        if stroke != "" { refuse_joined(typ, size, stroke, alt); }
    }
    let wrong = problem(typ, size, stroke, alt);
    if wrong != "" { refuse("invalid", wrong); }

    let number = typ + size;
    number += "-" + stroke;
    let key = size;
    let shown = "NONE";
    if alt != "" { number += "-" + alt; key += alt; shown = alt; }
    let callout = "M" + cell("sizes", size, "M");
    callout += " x " + cell("sizes", size, "pitch");
    let params = #{ part_type: typ, size_code: size, length_code: stroke, alt_code: shown, stroke: 1.0 * parse_int(stroke) };
    let props = #{ part_number: number, material: cell("types", typ, "material"), thread_callout: callout };
    props.surface = cell("types", typ, "surface");
    props.applicable_screw = cell("sizes", size, "screw");
    props.length_range = length_range(stroke);
    props.allowable_load = load_of(typ, size);
    props.screw_length_note = "Screw length isn't printed in the catalog; we use stroke + 10 mm. Measure yours before you rely on it.";
    props.description = described(number, callout);
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let alt = ();
    if parameters.alt_code != "NONE" { alt = parameters.alt_code; }
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length_code: parameters.length_code, alt_code: alt }
}
