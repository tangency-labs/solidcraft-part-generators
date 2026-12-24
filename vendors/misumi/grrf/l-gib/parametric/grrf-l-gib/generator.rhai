// MISUMI configurable L-gibs: 2019 US catalog p.730. The words and the order of every refusal are the checker's (src/catalogue.py).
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
fn number_shaped(text) {                 // 0, 15, 12.5: no leading zero, at most three decimals
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) { return false; }
    if parts[0].len() > 4 || (parts[0].len() > 1 && parts[0].starts_with("0")) { return false; }
    parts.len() == 1 || (digits(parts[1]) && parts[1].len() <= 3)
}
fn shown(text) {                         // 50 for 50, 50.0 and 50.00
    let value = parse_float(text).to_string();
    if value.ends_with(".0") { value = value.sub_string(0, value.len() - 2); }
    value
}
fn not_listed(name, letter, value, place, items) {
    let text = name + ": " + letter + " " + value;
    text += " mm is not listed" + place;
    text + "; listed: " + spelled(items)
}
// B-T-S-A-E-F[-G[-H]]; () when the text is not written this way
fn split_code(rest) {
    let parts = rest.split("-");
    if parts.len() < 4 || parts.len() > 8 { return (); }
    let letters = ["", "", "", "", "E", "F", "G", "H"];
    for i in 0..parts.len() {
        let part = parts[i];
        let letter = letters[i];
        if !part.starts_with(letter) { return (); }
        let figure = part.sub_string(letter.len());
        if !number_shaped(figure) { return (); }
    }
    let places = [];
    for i in 4..parts.len() { places.push(parts[i].sub_string(1)); }
    #{ size: parts[0], thick: parts[1], relief: parts[2], length: parts[3], places: places }
}
fn whole(value) { !shown(value).contains(".") }
fn between(value, key, letter) {
    let v = parse_float(value);
    v >= num("ranges", key, letter + "_min") && v <= num("ranges", key, letter + "_max")
}
// The line of the table for a B and an A: its key, or "" when A lies in none
fn line_of(typ, size, length) {
    let found = "";
    for i in 1..4 {
        let key = cell("types", typ, "group") + "-" + size + "-" + i.to_string();
        if table("ranges", key, "holes") != () { if whole(length) && between(length, key, "A") { found = key; } }
    }
    found
}
fn length_problem(typ, name, code, page) {
    if line_of(typ, code.size, code.length) == "" {
        let text = "";
        let group = cell("types", typ, "group");
        for i in 1..4 {
            let key = group + "-";
            key += code.size + "-";
            key += i.to_string();
            if table("ranges", key, "holes") == () { continue; }
            if text != "" { text += ", "; }
            text += cell("ranges", key, "A_min") + " to ";
            text += cell("ranges", key, "A_max");
        }
        let start = name + ": A ";
        start += code.length + " mm is not offered for ";
        start += typ;
        let said = start + " with B ";
        said += code.size + " ";
        said += page + "; offered in 1 mm steps: ";
        said += text;
        return said;
    }
    let ranges = table("types", typ, "A");
    if ranges == () { return ""; }
    for range in ranges.split("|") {
        let ends = range.split("-");
        let long = parse_float(code.length);
        let low = parse_float(ends[0]);
        let high = parse_float(ends[1]);
        if long >= low && long <= high { return ""; }
    }
    let said = name + ": A ";
    said += code.length + " mm lies between the lengths ";
    said += typ + " is offered in ";
    said += page + ": ";
    said += spelled(ranges);
    said
}
fn place_problem(typ, name, code, page) {
    let key = line_of(typ, code.size, code.length);
    let letters = cell("lists", "holes", "items").split("|");
    let count = num("ranges", key, "holes");
    let holes = parse_int(cell("ranges", key, "holes"));
    if code.places.len() != holes {
        let last = letters[holes - 1];
        let said = name + ": A ";
        said += shown(code.length) + " has ";
        said += shown(count.to_string()) + " holes, so the code ends with E to ";
        said += last + " ";
        said += page;
        return said;
    }
    for i in 0..code.places.len() {
        let letter = letters[i];
        let place = code.places[i];
        let half = parse_float(place) * 2.0;
        let right = whole(half.to_string());
        if right { right = between(place, key, letter); }
        if !right {
            let text = name + ": ";
            text += letter + " must be ";
            let low = letter + "_min";
            let high = letter + "_max";
            text += cell("ranges", key, low) + " to ";
            text += cell("ranges", key, high);
            let said = text + " mm in 0.5 mm steps for A ";
            said += shown(code.length) + " ";
            said += page;
            return said;
        }
    }
    let head = num("sizes", code.size, "d1");
    for i in 1..code.places.len() {
        let here = parse_float(code.places[i]);
        let before = parse_float(code.places[i - 1]);
        if here - before <= head {
            let said = name + ": the counterbores at ";
            let first = letters[i - 1];
            let next = letters[i];
            let wide = shown(head.to_string());
            said += first + " and ";
            said += next + " run into each other, d1 is ";
            said += wide + " mm ";
            said += page;
            return said;
        }
    }
    let end = parse_float(code.length) - parse_float(code.places[code.places.len() - 1]);
    if end <= head / 2.0 {
        let text = name + ": the counterbore at ";
        text += letters[code.places.len() - 1] + " runs out of the end at A ";
        text += shown(code.length);
        let said = text + ", d1 is ";
        said += shown(head.to_string()) + " mm ";
        said += page;
        return said;
    }
    ""
}
fn size_problem(name, code, page) {
    let all = cell("lists", "B", "items");
    if !listed(all, code.size) { return not_listed(name, "B", code.size, " " + page, all); }
    let place = " for B " + code.size + " " + page;
    let thicks = cell("sizes", code.size, "T");
    if !listed(thicks, shown(code.thick)) { return not_listed(name, "T", code.thick, place, thicks); }
    let reliefs = cell("sizes", code.size, "S");
    if !listed(reliefs, shown(code.relief)) { return not_listed(name, "S", code.relief, place, reliefs); }
    ""
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(rest);
    if code == () { return (); }
    let page = "(2019 US catalog p." + cell("types", typ, "page") + ")";
    let name = typ + rest;
    let found = size_problem(name, code, page);
    if found == "" { found = length_problem(typ, name, code, page); }
    if found == "" { found = place_problem(typ, name, code, page); }
    found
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
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI configurable L-gib ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn tenth(value) {                        // 8.0 for 8, as the page prints hole positions
    let text = shown(value);
    if !text.contains(".") { text += ".0"; }
    text
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.lead.to_string() + fields.tail.to_string().to_upper();
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(rest);
    let size = code.size;
    let plain = size + "-" + shown(code.thick) + "-" + shown(code.relief) + "-" + shown(code.length);
    let letters = cell("lists", "holes", "items").split("|");
    for i in 0..code.places.len() { plain += "-" + letters[i] + tenth(code.places[i]); }
    let count = code.places.len().to_string();
    let number = typ + plain;
    let desc = "MISUMI " + number + " L-gib, 2019 US catalog p." + cell("types", typ, "page");
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI. " + count + " holes counterbored d1 ";
    desc += cell("sizes", size, "d1") + " x " + cell("sizes", size, "h") + " deep from the front, d2 " + cell("sizes", size, "d2") + " mm.";
    desc += " S is drawn at the middle of its printed limits +0.02/+0.05. The corners are printed C0.5 or less and drawn C0.5.";
    if typ == "GRMZF" { desc += " The solid lubricant plugs are not drawn."; }
    let middle = (num("drawing", "fit_lower", "value") + num("drawing", "fit_upper", "value")) / 2.0;
    let params = #{ part_type: typ, rest: plain, a_len: parse_float(code.length), thick: parse_float(code.thick), relief_s: parse_float(code.relief) + middle,
        e_pos: parse_float(code.places[0]), f_pos: parse_float(code.places[1]) };
    if code.places.len() > 2 { params.g_pos = parse_float(code.places[2]); }
    if code.places.len() > 3 { params.h_pos = parse_float(code.places[3]); }
    let props = #{ part_number: number, material: cell("types", typ, "material"), description: desc };
    if table("types", typ, "surface") != () {
        props.surface_treatment = cell("types", typ, "surface");
        props.hardness = cell("types", typ, "hardness");
    }
    #{ configuration: size + "-" + count, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    let rest = parameters.rest;
    #{ part_type: parameters.part_type, lead: rest.sub_string(0, 1), tail: rest.sub_string(1) }
}
