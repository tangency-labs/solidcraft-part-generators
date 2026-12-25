// MISUMI spacer blocks, tapped or through holes: 2019 US catalog p.2228.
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
fn page_note() { "(2019 US catalog p.2228)" }
// No.-A-B[-X][-alteration]; () when the text is not written this way
fn split_code(rest) {
    let parts = rest.split("-");
    let count = parts.len();
    let alt = "";
    if count > 1 && word_shaped(parts[count - 1]) {
        alt = parts[count - 1];
        count = count - 1;
    }
    if count != 3 && count != 4 { return (); }
    for i in 0..count { if !number_shaped(parts[i]) { return (); } }
    let x = "";
    if count == 4 { x = parts[3]; }
    #{ number: parts[0], a: parts[1], b: parts[2], x: x, alt: alt }
}
fn size_problem(typ, name, code) {
    let all = cell("lists", "numbers", "items");
    if !listed(all, code.number) {
        return name + ": No. " + code.number + " is not listed " + page_note() + "; listed: " + spelled(all);
    }
    let form = cell("types", typ, "form");
    let near = typ + code.number + "-" + code.a + "-" + code.b;
    let tail = "";
    if code.alt != "" { tail = "-" + code.alt; }
    if form == "standard" && code.x != "" {
        let text = name + ": X is printed for " + typ;
        return text + ", not chosen " + page_note() + "; write " + near + tail;
    }
    if form == "free" && code.x == "" {
        let text = name + ": the hole position X is missing " + page_note();
        text += "; write " + near + "-<X>" + tail;
        text += ", X " + cell("sizes", code.number, "x_min");
        return text + " to " + cell("drawing", "x_max", "value") + " mm";
    }
    ""
}
fn a_problem(typ, name, code) {
    let form = cell("types", typ, "form");
    let value = parse_float(code.a);
    let low = num("drawing", "a_min", "value");
    let high = num("drawing", "a_max", "value");
    let inside = value >= low && value <= high && on_step(value, 1.0);
    if form == "free" {
        if inside { return ""; }
        let text = name + ": A must be " + shown(low);
        return text + " to " + shown(high) + " mm in 1 mm steps " + page_note();
    }
    let all = cell("lists", "a", "items");
    if listed(all, shown(value)) { return ""; }
    let text = name + ": A " + code.a + " mm is not listed ";
    text += page_note() + "; listed: " + spelled(all);
    if inside { text += "; " + cell("types", typ, "other") + " takes A in 1 mm steps"; }
    text
}
fn b_problem(typ, name, code) {
    let holes = cell("types", typ, "holes");
    let low = num("sizes", code.number, "b_min_" + holes);
    let high = num("sizes", code.number, "b_max_" + holes);
    let step = num("drawing", "b_step_" + cell("types", typ, "form"), "value");
    let value = parse_float(code.b);
    if value >= low && value <= high && on_step(value, step) { return ""; }
    let text = name + ": B must be " + shown(low);
    text += " to " + shown(high) + " mm in ";
    text += shown(step) + " mm steps for " + typ;
    text + code.number + " " + page_note()
}
fn hole_problem(name, code) {
    if code.x == "" { return ""; }
    let low = num("sizes", code.number, "x_min");
    let high = num("drawing", "x_max", "value");
    let value = parse_float(code.x);
    if value < low || value > high || !on_step(value, 1.0) {
        let text = name + ": X must be " + shown(low);
        text += " to " + shown(high) + " mm in 1 mm steps for No. ";
        return text + code.number + " " + page_note();
    }
    let span = parse_float(code.a) - 2.0 * value;
    let least = num("drawing", "span_min", "value");
    if span >= least { return ""; }
    let text = name + ": A - 2 x X must be at least " + shown(least);
    text + " mm, here it is " + shown(span) + " mm " + page_note()
}
fn alteration_problem(typ, name, alt) {
    if alt == "" { return ""; }
    if alt != "NC" {
        let text = name + ": the alteration " + alt;
        return text + " is not printed " + page_note() + "; printed: NC";
    }
    if cell("types", typ, "holes") != "tapped" { return name + ": NC is for the tapped types only " + page_note(); }
    ""
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(rest);
    if code == () { return (); }
    let name = typ + rest;
    let found = size_problem(typ, name, code);
    if found == "" { found = a_problem(typ, name, code); }
    if found == "" { found = b_problem(typ, name, code); }
    if found == "" { found = hole_problem(name, code); }
    if found == "" { found = alteration_problem(typ, name, code.alt); }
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
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI spacer block ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn opening(m, b, alt) {                  // which bores and threads the row switches on (the notes under the size tables)
    if alt == "NC" {
        if num("drawing", "tap_factor", "value") * m >= b { return "taps"; }
        return "one-side";
    }
    if b <= num("drawing", "open_factor", "value") * m { return "taps"; }
    if b <= num("drawing", "pilot_factor", "value") * m { return "pilots"; }
    "blind"
}
fn summary(number, how) {
    let desc = "MISUMI " + number + " spacer block, 2019 US catalog p.2228. ";
    if how != "" {
        desc += "Threads are cosmetic on approximate tap drill bores. ";
        if how == "blind" || how == "one-side" { desc += "The bores end at the printed thread depth; the real drill goes deeper. "; }
    }
    desc + "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = separated(fields.rest.to_string().to_upper());
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(rest);
    let a = parse_float(code.a);
    let b = parse_float(code.b);
    let m = num("sizes", code.number, "m");
    let tail = code.number + "-" + shown(a) + "-" + shown(b);
    let x = 0.0;
    if code.x == "" {
        x = num("positions", shown(a), "x_" + code.number);
    } else {
        x = parse_float(code.x);
        tail += "-" + shown(x);
    }
    if code.alt != "" { tail += "-" + code.alt; }
    let number = typ + tail;
    let row = "N" + code.number;
    let how = "";
    if cell("types", typ, "holes") == "tapped" {
        how = opening(m, b, code.alt);
        row = "M" + code.number + "-" + how;
    }
    let t = num("sizes", code.number, cell("types", typ, "t_column"));
    let depth = num("drawing", "tap_factor", "value") * m;
    if how == "taps" { depth = b; }
    let params = #{ part_type: typ, rest: tail, a: a, b: b, t: t, x: x, depth: depth };
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface_treatment: cell("types", typ, "surface"),
        b_tolerance: "+/-0.05 mm", description: summary(number, how) };
    #{ configuration: row, parameters: params, properties: props }
}
fn fields(configuration, parameters) { #{ part_type: parameters.part_type, rest: parameters.rest } }
