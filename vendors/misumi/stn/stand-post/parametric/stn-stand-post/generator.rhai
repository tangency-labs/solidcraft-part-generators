// MISUMI posts for stands, solid and hollow: 2019 US catalog p.2230.
// The words and the order of every refusal are the checker's (src/catalogue.py).
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn num(tbl, key, column) { parse_float(cell(tbl, key, column)) }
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
fn number_shaped(text) {                 // 0, 15, 210.5: no leading zero, at most three decimals
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) { return false; }
    if parts[0].len() > 4 || (parts[0].len() > 1 && parts[0].starts_with("0")) { return false; }
    parts.len() == 1 || (digits(parts[1]) && parts[1].len() <= 3)
}
fn word_shaped(text) {                   // letters first, then letters, digits and points
    if text == "" { return false; }
    if !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(text.sub_string(0, 1))) { return false; }
    for c in text.split("") { if c != "" && !("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.".contains(c)) { return false; } }
    true
}
fn shown(value) {
    let text = value.to_string();
    if text.ends_with(".0") { text = text.sub_string(0, text.len() - 2); }
    text
}
fn on_step(value, step) {
    let q = value / step;
    (q - q.round()).abs() < 0.000001
}
fn text_or_blank(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () { return ""; }
    value.to_string()
}
fn page_note() { "(2019 US catalog p.2230)" }
// D-L[-alterations]; () when the text is not written this way
fn split_code(rest) {
    let parts = rest.split("-");
    if parts.len() < 2 { return (); }
    if !number_shaped(parts[0]) || !number_shaped(parts[1]) { return (); }
    let alt = "";
    for i in 2..parts.len() {
        if !word_shaped(parts[i]) { return (); }
        if alt != "" { alt += "-"; }
        alt += parts[i];
    }
    #{ d: parts[0], length: parts[1], alt: alt }
}
fn size_problem(typ, name, code) {
    let all = cell("lists", "d", "items");
    if !listed(all, code.d) {
        let text = name + ": D " + code.d;
        return text + " mm is not listed " + page_note() + "; listed: " + spelled(all);
    }
    let types = cell("sizes", code.d, "types");
    if !listed(types, typ) {
        let text = name + ": " + typ + " is not offered with D ";
        text += code.d + " mm " + page_note();
        return text + "; offered: " + spelled(types);
    }
    let low = num("sizes", code.d, "l_min");
    let high = num("sizes", code.d, "l_max");
    let value = parse_float(code.length);
    if value >= low && value <= high && on_step(value, 1.0) { return ""; }
    let text = name + ": L must be " + shown(low);
    text += " to " + shown(high) + " mm in 1 mm steps for D ";
    text + code.d + " " + page_note()
}
fn tap_size(alt) {                       // the M of MTC8, "" when it is another word
    if !alt.starts_with("MTC") { return ""; }
    let size = alt.sub_string(3);
    if !number_shaped(size) { return ""; }
    size
}
fn alteration_problem(typ, name, code) {
    let alt = code.alt;
    if alt == "" || alt == "MN" { return ""; }
    if alt.contains("-") { return name + ": the page shows a code with one alteration only, not " + alt + " " + page_note(); }
    if alt == "MTC" { return name + ": MTC is written with the thread size, as in MTC8 " + page_note(); }
    let size = tap_size(alt);
    if size == "" {
        let text = name + ": the alteration " + alt;
        return text + " is not printed " + page_note() + "; printed: MN, MTC";
    }
    if cell("types", typ, "form") == "hollow" {
        let text = name + ": MTC is for the solid types only " + page_note();
        return text + "; the solid type is " + cell("types", typ, "other");
    }
    let taps = text_or_blank("sizes", code.d, "taps");
    if taps == "" { return name + ": MTC is not offered with D " + code.d + " mm " + page_note(); }
    if listed(taps, size) { return ""; }
    let text = name + ": M " + size;
    text += " is not listed for MTC with D " + code.d;
    text + " mm " + page_note() + "; listed: " + spelled(taps)
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(rest);
    if code == () { return (); }
    let found = size_problem(typ, typ + rest, code);
    if found == "" { found = alteration_problem(typ, typ + rest, code); }
    found
}
fn separated(rest) {                     // one separator between the type and the rest is not part of the code
    for mark in [" ", "-", "_", "/", "."] {
        if rest.starts_with(mark) { return rest.sub_string(1); }
    }
    rest
}
fn suggest(typ, rest) {                  // one hyphen is missing: names every real code with one more; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        if rest.sub_string(i - 1, 1) == "-" || rest.sub_string(i, 1) == "-" { continue; }
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if problem(typ, code) != "" { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI post for stands ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn summary(number, code, size) {
    let desc = "MISUMI " + number + " post for stands, 2019 US catalog p.2230. D is drawn at its nominal size; the printed fit is g6. ";
    if code.alt != "MN" { desc += "The slope of the groove flanks is measured from the drawing. "; }
    if size != "" { desc += "The thread is cosmetic on an approximate tap drill bore that ends at the printed thread depth; the real drill goes deeper. "; }
    desc + "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = separated(fields.rest.to_string().to_upper());
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(rest);
    let length = parse_float(code.length);
    let tail = code.d + "-" + shown(length);
    let row = code.d + "-" + cell("types", typ, "form");
    let size = tap_size(code.alt);
    if code.alt != "" { tail += "-" + code.alt; }
    if code.alt == "MN" { row += "-MN"; }
    if size != "" { row += "-M" + size; }
    let number = typ + tail;
    let params = #{ part_type: typ, rest: tail, length: length };
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface_treatment: cell("types", typ, "surface"),
        d_tolerance: "g6", description: summary(number, code, size) };
    #{ configuration: row, parameters: params, properties: props }
}
fn fields(configuration, parameters) { #{ part_type: parameters.part_type, rest: parameters.rest } }
