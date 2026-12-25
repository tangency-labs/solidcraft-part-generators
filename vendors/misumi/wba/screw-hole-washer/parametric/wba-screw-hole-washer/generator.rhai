// MISUMI metal washers with screw holes: 2019 US catalog p.2319.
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
fn page_note() { "(2019 US catalog p.2319)" }
fn words(spec) {                         // 10:20:0.5|21:100:1 -> 10 to 20 in 0.5 mm steps, 21 to 100 in 1 mm steps
    let text = "";
    for item in spec.split("|") {
        let ends = item.split(":");
        if text != "" { text += ", "; }
        if ends.len() == 1 { text += item; continue; }
        text += ends[0] + " to ";
        text += ends[1] + " in ";
        text += ends[2] + " mm steps";
    }
    text
}
fn in_spec(spec, value) {
    for item in spec.split("|") {
        let ends = item.split(":");
        if !number_shaped(ends[0]) { continue; }
        if ends.len() == 1 {
            if value == parse_float(ends[0]) { return true; }
            continue;
        }
        if value < parse_float(ends[0]) || value > parse_float(ends[1]) { continue; }
        if on_step(value, parse_float(ends[2])) { return true; }
    }
    false
}
fn spec_problem(name, what, text, spec, place) {
    if number_shaped(text) && in_spec(spec, parse_float(text)) { return ""; }
    let wrong = name + ": " + what;
    wrong += " " + text;
    wrong += " is not listed" + place;
    wrong += " " + page_note();
    wrong + "; listed: " + words(spec)
}
fn form_of(typ) { cell("types", typ, "form") }
fn tags_of(typ) { cell("forms", form_of(typ), "tags").split("|") }
fn prefix(typ) {                         // WZAB for WZAB10-6, FWZAC- for FWZAC-D25-...
    let tags = tags_of(typ);
    if tags[0] == "" { return typ; }
    typ + "-"
}
// The numbers as text and the alterations joined with a hyphen; () when the text is not written this way
fn split_code(typ, rest) {
    let tags = tags_of(typ);
    let parts = rest.split("-");
    if parts.len() < tags.len() { return (); }
    let values = [];
    for i in 0..tags.len() {
        let tag = tags[i];
        let part = parts[i];
        if !part.starts_with(tag) { return (); }
        let text = part.sub_string(tag.len());
        if !number_shaped(text) { return (); }
        values.push(text);
    }
    let alt = "";
    for i in tags.len()..parts.len() {
        if !word_shaped(parts[i]) { return (); }
        if alt != "" { alt += "-"; }
        alt += parts[i];
    }
    #{ v: values, alt: alt }
}
fn limit(key) { num("limits", key, "value") }
fn size_problem(typ, name, v) {
    let found = spec_problem(name, "D", v[0], cell("fields", "D", "items"), "");
    if found != "" { return found; }
    let d = shown(parse_float(v[0]));
    let place = " for D " + d;
    found = spec_problem(name, "V", v[1], cell("sizes", d, "v"), place);
    if found == "" { found = spec_problem(name, "Q", v[2], cell("sizes", d, "q"), place); }
    if found == "" { found = spec_problem(name, "T", v[3], cell("fields", "T", "items"), ""); }
    if found != "" { return found; }
    let least = parse_float(v[1]) + num("sizes", d, "hole") + limit("gap");
    if parse_float(v[2]) < least {
        let text = name + ": Q must be V + d + 4 or more, " + shown(least);
        text += " mm " + page_note();
        return text + "; d is " + cell("sizes", d, "hole") + place;
    }
    let thinnest = cell("types", typ, "t_min");
    if parse_float(v[3]) >= parse_float(thinnest) { return ""; }
    name + ": T must be " + thinnest + " mm or more for " + typ + " " + page_note()
}
fn blind(alt) {                          // the depth of FC3 as text, "" when it is another word
    if !alt.starts_with("FC") { return ""; }
    let size = alt.sub_string(2);
    if !number_shaped(size) { return ""; }
    size
}
fn alteration_problem(name, v, alt) {
    if alt == "" { return ""; }
    if alt == "FC" { return name + ": FC is written with its depth, as in FC3 " + page_note(); }
    let size = blind(alt);
    if size == "" { return name + ": the alteration " + alt + " is not printed for this type " + page_note() + "; printed: FC"; }
    let narrowest = limit("fc_v_min");
    if parse_float(v[1]) < narrowest { return name + ": FC needs V " + shown(narrowest) + " or more " + page_note(); }
    let depth = parse_float(size);
    let least = limit("fc_min");
    let floor = limit("fc_floor");
    let deepest = parse_float(v[3]) - floor;
    if deepest < least { return name + ": FC needs T " + shown(least + floor) + " or more " + page_note(); }
    if depth >= least && depth <= deepest && on_step(depth, 1.0) { return ""; }
    let text = name + ": FC must be " + shown(least);
    text += " to " + shown(deepest);
    text += " mm in 1 mm steps for T " + shown(parse_float(v[3]));
    text + " " + page_note()
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(typ, rest);
    if code == () { return (); }
    let name = prefix(typ) + rest;
    let found = size_problem(typ, name, code.v);
    if found == "" { found = alteration_problem(name, code.v, code.alt); }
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
        last = prefix(typ) + code;
    }
    let whole = prefix(typ) + rest;
    if last == "" {
        let wrong = "`" + whole + "` is not a MISUMI washer with screw holes ordering code; written as in ";
        refuse("invalid", wrong + cell("forms", form_of(typ), "example"));
    }
    if names != "" { names += " or "; }
    refuse("invalid", whole + ": did you mean " + names + last + "?");
}
fn canonical(typ, code) {                // the code without its type, every number in its shortest form
    let tags = tags_of(typ);
    let v = code.v;
    let text = "";
    for i in 0..tags.len() {
        if i > 0 || tags[0] != "" { text += "-"; }
        text += tags[i];
        text += shown(parse_float(v[i]));
    }
    if code.alt != "" { text += "-" + code.alt; }
    text
}
fn summary(number, screw, closed) {
    let desc = "MISUMI " + number + " metal washer with four holes for " + screw;
    desc += " screws, 2019 US catalog p.2319. ";
    if closed { desc += "The R0.5 in the corner of the blind hole is not drawn. "; }
    desc += "The edge chamfers C0.2 to 0.5 are not drawn. ";
    desc + "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = separated(fields.rest.to_string().to_upper());
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(typ, rest);
    let v = code.v;
    let row = shown(parse_float(v[0]));
    let t = parse_float(v[3]);
    let depth = t;
    let size = blind(code.alt);
    if size != "" {
        depth = parse_float(size);
        code = #{ v: v, alt: "FC" + shown(depth) };
    }
    let tail = canonical(typ, code);
    let number = typ + tail;
    let screw = cell("sizes", row, "screw");
    let params = #{ part_type: typ, rest: tail, v: parse_float(v[1]), q: parse_float(v[2]), t: t, depth: depth };
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface_treatment: cell("types", typ, "surface"),
        applicable_screw: screw, description: summary(number, screw, size != "") };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) { #{ part_type: parameters.part_type, rest: parameters.rest } }
