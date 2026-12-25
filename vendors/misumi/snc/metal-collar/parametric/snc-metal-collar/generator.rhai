// MISUMI metal collars with configurable tolerances: 2019 US catalog pp.2328-2329.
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
fn page_note() { "(2019 US catalog p.2328-2329)" }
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
fn prefix(typ) { typ + "-" }
fn two_letters(text) {                   // the tolerance selection: a letter for D and one for V
    if text.len() != 2 || !word_shaped(text) { return false; }
    let last = text.sub_string(1, 1);
    last != "." && !digits(last)
}
// The tolerance letters, the numbers as text, and the alterations joined with a hyphen; () when the text is not written this way
fn split_code(typ, rest) {
    let tags = tags_of(typ);
    let parts = rest.split("-");
    let first_alt = tags.len() + 1;
    if parts.len() < first_alt || !two_letters(parts[0]) { return (); }
    let values = [parts[0]];
    for i in 0..tags.len() {
        let tag = tags[i];
        let part = parts[i + 1];
        if !part.starts_with(tag) { return (); }
        let text = part.sub_string(tag.len());
        if !number_shaped(text) { return (); }
        values.push(text);
    }
    let alt = "";
    for i in first_alt..parts.len() {
        if !word_shaped(parts[i]) { return (); }
        if alt != "" { alt += "-"; }
        alt += parts[i];
    }
    #{ v: values, alt: alt }
}
fn limit(key) { num("limits", key, "value") }
fn fit_problem(name, bore, d, length) {  // the narrower ranges with a ground fit: G or H for D, or H for V
    if d < limit("fit_d") {
        let text = name + ": the tolerances G and H need D " + shown(limit("fit_d"));
        return text + " or more " + page_note() + "; take N or X";
    }
    let row = "small";
    if d >= limit("fit_large") { row = "large"; }
    let title = name + ": with the tolerance G or H and D " + shown(d);
    let gap = num("fits", row, "gap");
    if d - bore < gap { return title + ", V is at most " + shown(d - gap) + " " + page_note(); }
    ""
}
fn letter_problem(name, what, letter, key) {
    let items = cell("fields", key, "items");
    if listed(items, letter) { return ""; }
    let text = name + ": " + letter;
    text += " is not a tolerance letter of " + what;
    text + " " + page_note() + "; printed: " + words(items)
}
fn size_problem(typ, name, v) {          // v: the tolerance letters, then the numbers in the order of the code
    let first = v[0].sub_string(0, 1);
    let second = v[0].sub_string(1, 1);
    let found = letter_problem(name, "D", first, "d_tolerance");
    if found == "" { found = letter_problem(name, "V", second, "v_tolerance"); }
    if found != "" { return found; }
    let tags = tags_of(typ);
    for i in 0..tags.len() {
        found = spec_problem(name, tags[i], v[i + 1], cell("fields", tags[i], "items"), "");
        if found != "" { return found; }
    }
    let bore = parse_float(v[1]);
    let d = parse_float(v[2]);
    let length = parse_float(v[3]);
    if d <= limit("d_small") && length > limit("l_small") {
        let text = name + ": L is at most " + shown(limit("l_small"));
        return text + " for D up to " + shown(limit("d_small")) + " " + page_note();
    }
    let longest = bore * limit("l_over_v");
    if length > longest + 0.000001 { return name + ": L must be at most V x 8, " + shown(longest) + " mm " + page_note(); }
    let widest = d - limit("wall");
    if bore > widest { return name + ": V is at most D - 2, " + shown(widest) + " mm " + page_note(); }
    if first == "G" || first == "H" || second == "H" { return fit_problem(name, bore, d, length); }
    ""
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(typ, rest);
    if code == () { return (); }
    let name = prefix(typ) + rest;
    let found = size_problem(typ, name, code.v);
    if found != "" { return found; }
    let codes = cell("types", typ, "alterations");
    if code.alt == "" || listed(codes, code.alt) { return ""; }
    let text = name + ": " + code.alt;
    text += " is not an alteration of " + typ;
    text + " " + page_note() + "; printed: " + words(codes)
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
        let wrong = "`" + whole + "` is not a MISUMI metal collar ordering code; written as in ";
        refuse("invalid", wrong + cell("forms", form_of(typ), "example"));
    }
    if names != "" { names += " or "; }
    refuse("invalid", whole + ": did you mean " + names + last + "?");
}
fn canonical(typ, code) {                // the code without its type, every number in its shortest form
    let tags = tags_of(typ);
    let v = code.v;
    let text = "-" + v[0];
    for i in 0..tags.len() {
        text += "-" + tags[i];
        text += shown(parse_float(v[i + 1]));
    }
    if code.alt != "" { text += "-" + code.alt; }
    text
}
fn summary(number, relief) {
    let desc = "MISUMI " + number + " metal collar, 2019 US catalog pp.2328-2329. Nominal sizes; the small edge chamfers (C0.5 or less) are not drawn. ";
    if relief { desc += "The middle relief of this bore, printed V +0.1 to +0.5, is drawn at V + 0.3. "; }
    desc + "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn relief_sizes(bore, length) {          // the relief between two ends of V x 2, drawn at the middle of its printed diameter
    let ends = bore * limit("relief_ends");
    #{ d: bore + (limit("relief_lower") + limit("relief_upper")) / 2.0, at: ends, len: length - 2.0 * ends }
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = separated(fields.rest.to_string().to_upper());
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(typ, rest);
    let v = code.v;
    let bore = parse_float(v[1]);
    let length = parse_float(v[3]);
    let tail = canonical(typ, code);
    let number = typ + tail;
    let relief = v[0].sub_string(1, 1) == "H" && bore >= limit("relief_v") && length > bore * limit("relief_l") + 0.000001;
    let params = #{ part_type: typ, rest: tail, v: bore, d: parse_float(v[2]), length: length };
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface_treatment: cell("types", typ, "surface"),
        grade: cell("types", typ, "grade"), tolerance_selection: v[0], description: summary(number, relief) };
    if !relief { return #{ configuration: "plain", parameters: params, properties: props }; }
    let middle = relief_sizes(bore, length);
    params.relief_d = middle.d;
    params.relief_at = middle.at;
    params.relief_len = middle.len;
    props.relief_note = "The relief in the middle of this bore is printed as V +0.1 to +0.5 mm; it is drawn at V + 0.3. Measure yours before you rely on it.";
    #{ configuration: "relief", parameters: params, properties: props }
}

fn fields(configuration, parameters) { #{ part_type: parameters.part_type, rest: parameters.rest } }
