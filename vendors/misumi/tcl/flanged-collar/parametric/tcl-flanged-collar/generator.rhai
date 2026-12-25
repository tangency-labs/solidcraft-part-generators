// MISUMI flanged metal collars: 2019 US catalog pp.2330-2331.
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
fn page_note() { "(2019 US catalog p.2330-2331)" }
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
fn standard_problem(name, v) {
    let found = spec_problem(name, "V", v[0], cell("fields", "std-V", "items"), "");
    if found != "" { return found; }
    let bore = shown(parse_float(v[0]));
    found = spec_problem(name, "D", v[1], cell("sizes", bore, "d"), " for V " + bore);
    if found != "" { return found; }
    spec_problem(name, "L", v[2], cell("sizes", bore, "l"), " for V " + bore)
}
fn row_of(d) {
    for key in cell("fields", "d_rows", "items").split("|") {
        if d >= num("ranges", key, "d_from") && d <= num("ranges", key, "d_to") { return key; }
    }
    ""
}
fn wall_of(rule, row, length) {          // the least D - V: d is the rule by D, l the one by L, dl both
    let by_length = 2.0 * limit("wall_long");
    if length <= limit("l_short") { by_length = 2.0 * limit("wall_short"); }
    let by_diameter = num("ranges", row, "v_gap");
    if rule == "l" { return by_length; }
    if rule == "d" || by_diameter > by_length { return by_diameter; }
    by_length
}
fn list_problem(typ, name, v) {
    let found = spec_problem(name, "V", v[0], cell("fields", "conf-V", "items"), "");
    if found == "" { found = spec_problem(name, "D", v[1], cell("fields", "conf-D", "items"), ""); }
    if found != "" { return found; }
    let row = row_of(parse_float(v[1]));
    let place = " for D " + shown(parse_float(v[1]));
    found = spec_problem(name, "H", v[2], cell("ranges", row, "h"), place);
    if found != "" { return found; }
    if cell("types", typ, "grade") == "precision" { found = spec_problem(name, "T", v[3], cell("ranges", row, "t_precision"), place); }
    else { found = spec_problem(name, "T", v[3], cell("fields", "conf-T", "items"), ""); }
    if found != "" { return found; }
    spec_problem(name, "L", v[4], cell("fields", "conf-L", "items"), "")
}
fn configured_problem(typ, name, v) {
    let found = list_problem(typ, name, v);
    if found != "" { return found; }
    let bore = parse_float(v[0]);
    let d = parse_float(v[1]);
    let t = parse_float(v[3]);
    let length = parse_float(v[4]);
    let margin = num("types", typ, "t_margin");
    if t < margin || t > length - margin + 0.000001 {
        let text = name + ": T must be " + shown(margin);
        return text + " mm or more and at most L - " + shown(margin) + " " + page_note();
    }
    let least = d + limit("h_over_d");
    if parse_float(v[2]) < least { return name + ": H must be D + 2 or more, " + shown(least) + " mm " + page_note(); }
    let widest = d - wall_of(cell("types", typ, "wall"), row_of(d), length);
    if bore > widest {
        let text = name + ": V " + shown(bore);
        text += " leaves too little wall " + page_note();
        return text + "; D " + shown(d) + " with this L takes V up to " + shown(widest);
    }
    let longest = bore * limit("l_over_v");
    if length > longest + 0.000001 { return name + ": L must be at most V x 8, " + shown(longest) + " mm " + page_note(); }
    ""
}
fn sized(alt, word) {                    // the number of CC1.5 as text, "" when it is another word
    if !alt.starts_with(word) { return ""; }
    let size = alt.sub_string(word.len());
    if !number_shaped(size) { return ""; }
    size
}
fn all_digits(size) {
    for c in size.split("") { if c != "" && !("0123456789.".contains(c)) { return false; } }
    true
}
fn not_drawn(alt) {
    if alt == "SLC" { return true; }
    for word in ["MC", "WMC", "VM", "VMA"] {
        if !alt.starts_with(word) { continue; }
        let size = alt.sub_string(word.len());
        if size == "" { return false; }
        if all_digits(size) { return true; }
    }
    false
}
fn bore_problem(name, bore, d, length) {
    let d_min = limit("h7_d");
    let v_min = limit("h7_v");
    if d < d_min || bore < v_min {
        let text = name + ": VKC needs D " + shown(d_min);
        return text + " and V " + shown(v_min) + " or more " + page_note();
    }
    let longest = bore * limit("h7_l");
    if length > longest + 0.000001 { return name + ": VKC needs L of at most V x 5, " + shown(longest) + " mm " + page_note(); }
    let gap = num("ranges", row_of(d), "v_gap_h7");
    if d - bore >= gap { return ""; }
    let text = name + ": VKC needs D - V of " + shown(gap);
    text + " mm or more for D " + shown(d) + " " + page_note()
}
fn chamfer_problem(name, v, size) {
    let least = limit("cc_wall");
    let under = (parse_float(v[1]) - parse_float(v[0])) / 2.0 - least;
    let most = shown((under * 1000.0).round() / 1000.0);
    let cc = parse_float(size);
    if cc <= 0.0 || !on_step(cc, 0.5) || cc >= under {
        let text = name + ": CC goes in 0.5 mm steps and stays under (D - V)/2 - " + shown(least);
        return text + ", " + most + " mm " + page_note();
    }
    let free = parse_float(v[4]) - parse_float(v[3]);
    if cc < free { return ""; }
    let text = name + ": CC " + shown(cc);
    text + " does not fit on the " + shown((free * 1000.0).round() / 1000.0) + " mm beyond the flange"
}
fn alteration_problem(typ, name, v, alt) {
    if alt == "" { return ""; }
    let rule = cell("types", typ, "alterations");
    if rule == "std" { return name + ": the standard types take no alteration " + page_note(); }
    if rule != "yes" { return name + ": alterations are not offered for " + rule + " collars such as " + typ + " " + page_note(); }
    if alt.contains("-") { return name + ": one alteration per code, not " + alt; }
    if not_drawn(alt) {
        let text = name + ": the alteration " + alt;
        text += " is printed " + page_note();
        return text + " but not drawn here; drawn: CC; without a change of shape: TCB to TCE, TSA to TSE, VKC";
    }
    if alt == "VKC" { return bore_problem(name, parse_float(v[0]), parse_float(v[1]), parse_float(v[4])); }
    let grade = table("alterations", alt, "grade");
    if grade != () {
        if grade == cell("types", typ, "grade") { return ""; }
        return name + ": " + alt + " is for the " + grade + " grade " + page_note();
    }
    let size = sized(alt, "CC");
    if size == "" { return name + ": the alteration " + alt + " is not printed " + page_note(); }
    chamfer_problem(name, v, size)
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(typ, rest);
    if code == () { return (); }
    let name = prefix(typ) + rest;
    let found = "";
    if form_of(typ) == "std" { found = standard_problem(name, code.v); } else { found = configured_problem(typ, name, code.v); }
    if found == "" { found = alteration_problem(typ, name, code.v, code.alt); }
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
        let wrong = "`" + whole + "` is not a MISUMI flanged collar ordering code; written as in ";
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
fn summary(number) {
    let desc = "MISUMI " + number + " flanged metal collar, 2019 US catalog pp.2330-2331. ";
    desc += "The edges are drawn sharp; the page allows C0.5 or less. ";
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
    let bore = parse_float(v[0]);
    let d = parse_float(v[1]);
    let h = d + limit("flange_over");
    let t = limit("flange_t");
    let length = parse_float(v[2]);
    let row = "V" + shown(bore);
    if form_of(typ) == "conf" {
        h = parse_float(v[2]);
        t = parse_float(v[3]);
        length = parse_float(v[4]);
        row = "configurable";
    }
    let shank = length;
    let cc = 1.0;
    let size = sized(code.alt, "CC");
    if size != "" {
        cc = parse_float(size);
        shank = length - cc;
        row += "-CC";
        code = #{ v: v, alt: "CC" + shown(cc) };
    }
    let tail = canonical(typ, code);
    let number = typ + tail;
    let params = #{ part_type: typ, rest: tail, v: bore, d: d, h: h, t: t, length: length, shank: shank, cc: cc };
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface_treatment: cell("types", typ, "surface"),
        hardness: cell("types", typ, "hardness"), description: summary(number) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) { #{ part_type: parameters.part_type, rest: parameters.rest } }
