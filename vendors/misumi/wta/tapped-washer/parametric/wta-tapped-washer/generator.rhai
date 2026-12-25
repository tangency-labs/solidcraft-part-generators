// MISUMI tapped metal washers: 2019 US catalog p.2318.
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
fn page_note() { "(2019 US catalog p.2318)" }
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
fn size_problem(name, form, v) {
    let found = spec_problem(name, "D", v[0], cell("fields", form + "-D", "items"), "");
    if found != "" { return found; }
    let d = shown(parse_float(v[0]));
    let row = form + "-" + d;
    found = spec_problem(name, "M", v[1], cell("sizes", row, "m"), " for D " + d);
    if found == "" { found = spec_problem(name, "T", v[2], cell("sizes", row, "t"), " for D " + d); }
    if found != "" { return found; }
    let m = parse_float(v[1]);
    let factor = num("threads", shown(m), "t_factor");
    if parse_float(v[2]) <= m * factor { return ""; }
    let text = name + ": T must be at most M x " + shown(factor);
    text + ", " + shown(m * factor) + " mm " + page_note()
}
fn configured_problem(name, v) {
    let found = spec_problem(name, "D", v[0], cell("fields", "conf-D", "items"), "");
    if found == "" { found = spec_problem(name, "M", v[1], cell("fields", "conf-M", "items"), ""); }
    if found != "" { return found; }
    let m = shown(parse_float(v[1]));
    let wall = limit("wall_min");
    let least = parse_float(v[1]) + 2.0 * wall;
    if parse_float(v[0]) < least {
        let text = name + ": the wall (D - M)/2 must be " + shown(wall);
        text += " mm or more " + page_note();
        return text + "; M " + m + " takes D from " + shown(least);
    }
    spec_problem(name, "T", v[2], cell("threads", m, "t"), " for M " + m)
}
fn flats(alt) {                          // the width of WSC10 as text, "" when it is another word
    if !alt.starts_with("WSC") { return ""; }
    let size = alt.sub_string(3);
    if !number_shaped(size) { return ""; }
    size
}
fn alteration_problem(name, form, v, alt) {
    if alt == "" { return ""; }
    if alt == "WSC" { return name + ": WSC is written with its width, as in WSC10 " + page_note(); }
    let size = flats(alt);
    if size == "" { return name + ": the alteration " + alt + " is not printed " + page_note() + "; printed: WSC"; }
    if form != "conf" { return name + ": WSC is only for the types with every dimension configurable " + page_note(); }
    let d = parse_float(v[0]);
    let smallest = limit("wsc_d_over");
    if d <= smallest { return name + ": WSC is not offered for D 6 to " + shown(smallest) + " " + page_note(); }
    let least = parse_float(v[1]) + limit("wsc_over_m");
    let width = parse_float(size);
    if width >= least && width < d && on_step(width, 1.0) { return ""; }
    let text = name + ": WSC must be a whole number, M + 4 = " + shown(least);
    text + " or more and under D " + shown(d) + " " + page_note()
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(typ, rest);
    if code == () { return (); }
    let name = prefix(typ) + rest;
    let form = form_of(typ);
    let v = code.v;
    let found = "";
    if form == "conf" { found = configured_problem(name, v); } else { found = size_problem(name, form, v); }
    if found == "" { found = alteration_problem(name, form, v, code.alt); }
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
        let wrong = "`" + whole + "` is not a MISUMI tapped washer ordering code; written as in ";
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
fn summary(number, m) {
    let desc = "MISUMI " + number + " tapped metal washer, 2019 US catalog p.2318. ";
    if m == "2.6" { desc += "SolidCraft has no thread M2.6: the bore is drawn at its approximate tap drill, without a thread. "; }
    else { desc += "The thread is cosmetic on an approximate tap drill bore. "; }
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
    let d = parse_float(v[0]);
    let m = shown(parse_float(v[1]));
    let row = "M" + m;
    let width = d;
    let size = flats(code.alt);
    if size != "" {
        width = parse_float(size);
        row += "-WSC";
        code = #{ v: v, alt: "WSC" + shown(width) };
    }
    let tail = canonical(typ, code);
    let number = typ + tail;
    let params = #{ part_type: typ, rest: tail, d: d, t: parse_float(v[2]), wsc: width };
    let coarse = "M" + m + " x " + cell("threads", m, "pitch");
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface_treatment: cell("types", typ, "surface"),
        thread_size: coarse, description: summary(number, m) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) { #{ part_type: parameters.part_type, rest: parameters.rest } }
