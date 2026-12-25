// MISUMI counterbored metal washers: 2019 US catalog pp.2316-2317.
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
fn page_note() { "(2019 US catalog p.2316-2317)" }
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
fn depth_problem(name, form, h, t, p) {
    let least = limit("floor_min");
    if t - h < least {
        let text = name + ": T must be H + " + shown(least);
        return text + " mm or more " + page_note() + ", here " + shown(h + least);
    }
    let longest = p * limit("p_factor");
    if form == "conf" && t - h > longest { return name + ": T - H must be at most P x 8, " + shown(longest) + " mm " + page_note(); }
    if form != "conf" && t > longest { return name + ": T must be at most P x 8, " + shown(longest) + " mm " + page_note(); }
    ""
}
fn size_problem(typ, name, form, v) {    // a washer whose D brings its own V and P
    let found = spec_problem(name, "D", v[0], cell("fields", form + "-D", "items"), "");
    if found != "" { return found; }
    let d = shown(parse_float(v[0]));
    if form == "fixed" { return spec_problem(name, "T", v[1], cell("sizes", d, "t"), " for D " + d); }
    found = spec_problem(name, "H", v[1], cell("fields", "tconf-H", "items"), "");
    if found == "" { found = spec_problem(name, "T", v[2], cell("fields", "tconf-T", "items"), ""); }
    if found != "" { return found; }
    depth_problem(name, form, parse_float(v[1]), parse_float(v[2]), num("sizes", d, "p"))
}
fn wall_of(typ, d) {
    for key in cell("fields", "walls-" + cell("types", typ, "wall"), "items").split("|") {
        if d >= num("walls", key, "d_from") && d <= num("walls", key, "d_to") { return key; }
    }
    ""
}
fn configured_problem(typ, name, v) {
    let names = ["D", "V", "P", "H", "T"];
    for i in 0..5 {
        let found = spec_problem(name, names[i], v[i], cell("fields", "conf-" + names[i], "items"), "");
        if found != "" { return found; }
    }
    let d = parse_float(v[0]);
    let bore = parse_float(v[1]);
    let hole = parse_float(v[2]);
    let most = limit("d_max_precision");
    if cell("types", typ, "grade") == "precision" && d > most { return name + ": " + typ + " is offered up to D " + shown(most) + " only " + page_note(); }
    let wall = wall_of(typ, d);
    let widest = d - num("walls", wall, "v_gap");
    if bore > widest {
        let text = name + ": V " + shown(bore);
        text += " leaves too little wall " + page_note();
        return text + "; D " + shown(d) + " takes V up to " + shown(widest);
    }
    widest = bore - num("walls", wall, "p_gap");
    if hole > widest {
        let text = name + ": P " + shown(hole);
        text += " is too large " + page_note();
        text += "; V " + shown(bore);
        return text + " takes P up to " + shown(widest) + " with D " + shown(d);
    }
    depth_problem(name, "conf", parse_float(v[3]), parse_float(v[4]), hole)
}
fn alteration_problem(typ, name, d, alt) {
    if alt == "" { return ""; }
    if alt != "TKC" { return name + ": the alteration " + alt + " is not printed " + page_note() + "; printed: TKC"; }
    if form_of(typ) != "conf" { return name + ": TKC is only for the types with every dimension configurable " + page_note(); }
    if cell("types", typ, "grade") == "precision" {
        let text = name + ": TKC is for the standard grade " + page_note();
        return text + "; " + typ + " has T +-0.01 mm without it";
    }
    let most = cell("types", typ, "tkc");
    if most == "no" { return name + ": TKC is not offered for " + typ + " " + page_note(); }
    if d > parse_float(most) { return name + ": TKC is not offered for " + typ + " above D " + most + " " + page_note(); }
    ""
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(typ, rest);
    if code == () { return (); }
    let name = prefix(typ) + rest;
    let form = form_of(typ);
    let v = code.v;
    let found = "";
    if form == "conf" { found = configured_problem(typ, name, v); } else { found = size_problem(typ, name, form, v); }
    if found == "" { found = alteration_problem(typ, name, parse_float(v[0]), code.alt); }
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
        let wrong = "`" + whole + "` is not a MISUMI counterbored washer ordering code; written as in ";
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
fn summary(number, tolerance) {
    let desc = "MISUMI " + number + " counterbored metal washer, 2019 US catalog pp.2316-2317. T is printed with a tolerance of ";
    desc += tolerance + " mm. The edge chamfers C0.2 to 0.5 are not drawn. ";
    desc + "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = separated(fields.rest.to_string().to_upper());
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(typ, rest);
    let tail = canonical(typ, code);
    let form = form_of(typ);
    let v = code.v;
    let row = "configurable";
    let params = #{ part_type: typ, rest: tail };
    if form == "conf" {
        params = #{ part_type: typ, rest: tail, d: parse_float(v[0]), v: parse_float(v[1]), p: parse_float(v[2]), h: parse_float(v[3]), t: parse_float(v[4]) };
    } else {
        row = shown(parse_float(v[0]));
        if form == "fixed" { params = #{ part_type: typ, rest: tail, t: parse_float(v[1]) }; }
        else { params = #{ part_type: typ, rest: tail, h: parse_float(v[1]), t: parse_float(v[2]) }; }
    }
    let tolerance = "+-0.1";
    if cell("types", typ, "grade") == "precision" || code.alt == "TKC" { tolerance = "+-0.01"; }
    let number = typ + tail;
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface_treatment: cell("types", typ, "surface"),
        hardness: cell("types", typ, "hardness"), t_tolerance: tolerance, description: summary(number, tolerance) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) { #{ part_type: parameters.part_type, rest: parameters.rest } }
