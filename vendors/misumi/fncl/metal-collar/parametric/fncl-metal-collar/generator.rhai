// MISUMI metal collars with configurable dimensions: 2019 US catalog pp.2326-2327.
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
fn page_note() { "(2019 US catalog p.2326-2327)" }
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
fn row_of(d) {
    for key in cell("fields", "d_rows", "items").split("|") {
        if d >= num("ranges", key, "d_from") && d <= num("ranges", key, "d_to") { return key; }
    }
    ""
}
fn wall_of(rule, row, length) {          // the least D - V: l is the rule by L, dl that one and the one by D
    let by_length = 2.0 * limit("wall_long");
    if length <= limit("l_short") { by_length = 2.0 * limit("wall_short"); }
    let by_diameter = num("ranges", row, "v_gap");
    if rule == "dl" && by_diameter > by_length { return by_diameter; }
    by_length
}
fn offer_problem(typ, name, d, length) { // the D and L that are not offered in every type
    let largest = cell("types", typ, "d_max");
    if d > parse_float(largest) { return name + ": " + typ + " is offered up to D " + largest + " only " + page_note(); }
    let small = d <= limit("d_small") && cell("types", typ, "grade") == "standard";
    let large = d >= limit("d_large") && cell("types", typ, "long_large") == "no";
    if !small && !large { return ""; }
    let longest = limit("l_long");
    if small { longest = limit("l_small"); }
    if length <= longest { return ""; }
    let text = name + ": " + typ;
    text += " with D " + shown(d);
    text + " is offered up to L " + shown(longest) + " only " + page_note()
}
fn size_problem(typ, name, v) {
    let names = ["V", "D", "L"];
    for i in 0..3 {
        let found = spec_problem(name, names[i], v[i], cell("fields", names[i], "items"), "");
        if found != "" { return found; }
    }
    let bore = parse_float(v[0]);
    let d = parse_float(v[1]);
    let length = parse_float(v[2]);
    let found = offer_problem(typ, name, d, length);
    if found != "" { return found; }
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
fn fit_problem(typ, name, v, alt) {
    let bore = parse_float(v[0]);
    let d = parse_float(v[1]);
    let inside = alt.starts_with("VKC");
    let d_min = limit("fit_d");
    let v_min = limit("fit_v");
    if d < d_min || (inside && bore < v_min) {
        let text = name + ": VKC needs D " + shown(d_min);
        text += " and V " + shown(v_min);
        return text + " or more, DKC and HKC need D " + shown(d_min) + " or more " + page_note();
    }
    if alt != "VKC" && cell("types", typ, "od_tolerance") == "no" { return name + ": DKC and HKC are not offered for " + typ + " " + page_note(); }
    let gap = num("ranges", row_of(d), "fit_gap");
    if d - bore < gap {
        let text = name + ": " + alt;
        text += " needs D - V of " + shown(gap);
        return text + " mm or more for D " + shown(d) + " " + page_note();
    }
    ""
}
// The word, the size and the angle of CC1.5, WCC2.5, CV1.5, WCV2.5, AC3.5-Q60 or WAC5-Q30; () when it is none of them
fn shape_of(alt) {
    let parts = alt.split("-");
    let first = parts[0];
    for word in ["WCC", "CC", "WCV", "CV", "WAC", "AC"] {
        if !first.starts_with(word) { continue; }
        let size = first.sub_string(word.len());
        if !number_shaped(size) { continue; }
        if !word.ends_with("AC") {
            if parts.len() == 1 { return #{ word: word, size: size, angle: "45" }; }
            continue;
        }
        if parts.len() != 2 { continue; }
        let last = parts[1];
        if !last.starts_with("Q") { continue; }
        let angle = last.sub_string(1);
        if number_shaped(angle) { return #{ word: word, size: size, angle: angle }; }
    }
    ()
}
fn radius_cut(shape) {                   // what the chamfer or the taper changes the radius by at the end face
    let size = parse_float(shape.size);
    if !shape.word.ends_with("AC") { return size; }
    size * num("tapers", shown(parse_float(shape.angle)), "tangent")
}
fn chamfer_problem(title, word, d, wall, cut) {
    if word.ends_with("CV") {
        let largest = limit("bore_chamfer_d");
        if d > largest { return title + " is offered up to D " + shown(largest) + " only " + page_note(); }
        let over = limit("bore_chamfer_over");
        if cut <= over { return title + " must be more than " + shown(over) + " mm " + page_note(); }
    }
    let less = limit("chamfer_wall_large");
    if d <= limit("chamfer_small_d") { less = limit("chamfer_wall_small"); }
    let most = limit("chamfer_max");
    let under = wall - less;
    if cut <= most && cut < under - 0.000001 { return ""; }
    let end = shown((under * 1000.0).round() / 1000.0);
    let text = title + " is at most " + shown(most);
    text += " and stays under (D - V)/2 - " + shown(less);
    text + ", " + end + " mm " + page_note()
}
fn shape_problem(name, v, shape) {
    let wall = (parse_float(v[1]) - parse_float(v[0])) / 2.0;
    let word = shape.word;
    let cut = parse_float(shape.size);
    let ends = 1.0;
    if word.starts_with("W") { ends = 2.0; }
    if cut <= 0.0 || !on_step(cut, 0.5) { return name + ": " + word + " goes in 0.5 mm steps " + page_note(); }
    let least = limit("straight_min");
    let title = name + ": " + word;
    if parse_float(v[2]) - ends * cut < least - 0.000001 {
        let text = title + " " + shown(cut);
        return text + " leaves less than " + shown(least) + " mm of the length " + page_note();
    }
    if !word.ends_with("AC") { return chamfer_problem(title, word, parse_float(v[1]), wall, cut); }
    let found = spec_problem(name, "Q", shape.angle, cell("fields", "Q", "items"), "");
    if found != "" { return found; }
    if wall >= radius_cut(shape) + limit("taper_wall") { return ""; }
    let text = title + " " + shown(cut);
    text += " at Q " + shown(parse_float(shape.angle));
    text += " is too deep " + page_note();
    text += "; (D - V)/2, " + shown(wall);
    text + " mm, must be tan Q x " + word + " + 0.5 or more"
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
fn bore_change(alt) { alt.starts_with("CVE") && number_shaped(alt.sub_string(3)) }
fn alteration_problem(typ, name, v, alt) {
    if alt == "" { return ""; }
    if listed("VKC|DKC|HKC|VKC-DKC|VKC-HKC", alt) { return fit_problem(typ, name, v, alt); }
    let shape = shape_of(alt);
    if shape != () { return shape_problem(name, v, shape); }
    if not_drawn(alt) {
        let text = name + ": the alteration " + alt;
        text += " is printed " + page_note();
        return text + " but not drawn here; made: CC, WCC, CV, WCV, AC, WAC, VKC, DKC, HKC";
    }
    if bore_change(alt) {
        let text = name + ": the alteration " + alt;
        text += " is printed " + page_note();
        text += " but not made here: the page prints two step sizes for it ";
        return text + "and says neither which V goes with it nor how large it may be";
    }
    name + ": " + alt + " is not one of the alterations made here: CC1.5, WCC2.5, CV1.5, WCV2.5, AC3.5-Q60, WAC5-Q30, VKC, DKC, HKC, VKC-DKC, VKC-HKC"
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(typ, rest);
    if code == () { return (); }
    let name = prefix(typ) + rest;
    let found = size_problem(typ, name, code.v);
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
        let wrong = "`" + whole + "` is not a MISUMI metal collar ordering code; written as in ";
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
    let desc = "MISUMI " + number + " metal collar, 2019 US catalog pp.2326-2327. The small edge chamfers (C0.5 or less) are not drawn. ";
    desc + "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn shape_text(shape) {
    let text = shape.word + shown(parse_float(shape.size));
    if shape.word.ends_with("AC") { text += "-Q" + shown(parse_float(shape.angle)); }
    text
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
    let length = parse_float(v[2]);
    let row = "plain";
    let lower = 0.0;
    let straight = length;
    let cut = 1.0;                       // without a chamfer both cones are switched off; 1 mm only keeps their sizes above zero
    let drop = 1.0;
    let bore = parse_float(v[0]);
    let relief = code.alt.starts_with("VKC") && bore >= limit("relief_v") && length >= bore * limit("relief_l") - 0.000001;
    if relief { row = "relief"; }
    let shape = shape_of(code.alt);
    if shape != () {
        cut = parse_float(shape.size);
        drop = radius_cut(shape);
        row = "one-end";
        let both = shape.word.starts_with("W");
        if both { row = "both-ends"; }
        if shape.word.ends_with("CV") { row = "bore-" + row; }
        else {
            if both { lower = cut; }
            straight = length - lower - cut;
        }
        code = #{ v: v, alt: shape_text(shape) };
    }
    let tail = canonical(typ, code);
    let number = typ + tail;
    let tolerance = "0 / -0.1";
    if cell("types", typ, "grade") == "precision" { tolerance = "+-0.01"; }
    let params = #{ part_type: typ, rest: tail, v: parse_float(v[0]), d: parse_float(v[1]), length: length, lower: lower, straight: straight, cut: cut, drop: drop };
    if relief {
        let middle = relief_sizes(bore, length);
        params.relief_d = middle.d;
        params.relief_at = middle.at;
        params.relief_len = middle.len;
    }
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface_treatment: cell("types", typ, "surface"),
        l_tolerance: tolerance, description: summary(number) };
    if relief { props.relief_note = "The relief in the middle of this bore is printed as V +0.1 to +0.5 mm; it is drawn at V + 0.3. Measure yours before you rely on it."; }
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) { #{ part_type: parameters.part_type, rest: parameters.rest } }
