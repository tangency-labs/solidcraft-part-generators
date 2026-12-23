// MISUMI slot covers: MISUMI 2019 US catalog pp.2902 to 2905, one configuration row per drawn section (Z6 is the section of HSCZ6).
// Every refusal has the same words as the checker's reading (src/catalogue.py).
fn cell(tbl, row, col) {                // a table cell as text; "" when it is empty
    let value = table(tbl, row, col);
    if value == () { return ""; }
    value.to_string()
}
fn tnum(tbl, row, col) {                // a table cell as a number
    let value = table(tbl, row, col);
    if value == () || value == "" {
        let missing = tbl + "/" + row;
        missing += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + missing);
    }
    if type_of(value) == "string" { return parse_float(value); }
    value
}
fn listed(items, wanted) {
    let found = false;
    for item in items.split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn spelled(items) {
    let text = "";
    for item in items.split("|") {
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
fn whole(text) {                        // the number of millimeters, 0 when it is not written as a whole number
    if !digits(text) || text.starts_with("0") || text.len() > 9 { return 0; }
    parse_int(text)
}
fn page_of(typ) { "(2019 US catalog p." + cell("types", typ, "page") + ")" }
fn count_fits(form, count) {
    if form == "length" { return count == 2; }
    if form == "color" { return count == 2 || count == 3; }
    count == 3
}
fn shaped(typ, parts) {                 // written like a code of the type, whatever its values are
    let form = cell("types", typ, "form");
    if !count_fits(form, parts.len()) || !digits(parts[0]) { return false; }
    for part in parts { if part == "" || part.starts_with(".") { return false; } }
    form == "length" || parts[1].len() == 1
}
fn size_problem(typ, name, size) {
    let sizes = cell("types", typ, "sizes");
    if !listed(sizes, size) {
        let text = name + ": size " + size;
        text += " is not listed for " + typ;
        text += " " + page_of(typ);
        text += "; listed: " + spelled(sizes);
        let both = cell("types", typ, "size_845");
        if size == "845" && both != "" { text += "; " + typ + both + " is for the 8-45 series too"; }
        return text;
    }
    let figure = cell("types", typ, "figure") + size;
    let why = cell("not_modeled", figure, "why");
    if why == "" { return ""; }
    let text = name + ": " + typ + size;
    text += " is not modeled: " + why;
    text + " " + page_of(typ)
}
fn inside(typ, value) {
    let low = tnum("ranges", typ, "l_min");
    let high = tnum("ranges", typ, "l_max");
    value >= low && value <= high
}
fn fixed_problem(typ, name, lead, text) {
    let only = cell("types", typ, "code_length");
    if text == only { return ""; }
    let other = cell("types", typ, "sibling");
    let answer = name + ": " + typ;
    answer += " is printed in one length, " + only;
    answer += " m " + page_of(typ);
    if inside(other, whole(text)) {
        answer += "; cut to " + text;
        answer += " mm it is " + other + lead + text;
    }
    answer
}
fn length_problem(typ, name, lead, text) {
    let answer = name + ": length " + text;
    if whole(text) == 0 { return answer + " is not a whole number of millimeters " + page_of(typ); }
    if inside(typ, whole(text)) { return ""; }
    answer += " mm is outside the printed range " + cell("ranges", typ, "l_min");
    answer += " to " + cell("ranges", typ, "l_max");
    answer += " mm " + page_of(typ);
    let other = cell("types", typ, "sibling");
    if other != "" && text == cell("types", other, "code_length") {
        answer += "; the " + text;
        answer += " m length is " + other + lead + text;
    }
    answer
}
fn set_problem(typ, name, lead, color, text) {      // lead: 5-B
    let own = cell("types", typ, "set");
    if text == "" || text == own { return ""; }
    let answer = name + ": " + text;
    answer += " is not printed for " + typ;
    if own == "" { return answer + " " + page_of(typ) + "; write " + typ + lead; }
    answer += ", only " + own;
    answer += " " + page_of(typ);
    let other = cell("types", typ, "sibling");
    if text == cell("types", other, "set") && listed(cell("types", other, "colors"), color) {
        answer += "; " + text;
        answer += " is " + other + lead + "-" + text;
    }
    answer
}
fn color_problem(typ, name, color) {
    if table("colors", typ + "-" + color, "name") != () { return ""; }
    let answer = name + ": color " + color;
    answer += " is not printed for " + typ;
    answer += " " + page_of(typ) + "; printed: ";
    let first = true;
    for item in cell("types", typ, "colors").split("|") {
        if !first { answer += ", "; }
        first = false;
        answer += item + " (";
        answer += cell("colors", typ + "-" + item, "name") + ")";
    }
    answer
}
fn joined_parts(parts) {
    let text = "";
    for part in parts {
        if text != "" { text += "-"; }
        text += part;
    }
    text
}
// Why the catalog does not offer the code or why it is not modeled, or "" when it is made.
fn problem(typ, parts) {
    let name = typ + joined_parts(parts);
    let size = parts[0];
    let form = cell("types", typ, "form");
    let wrong = size_problem(typ, name, size);
    if wrong != "" { return wrong; }
    if form == "length" { return length_problem(typ, name, size + "-", parts[1]); }
    let color = parts[1];
    wrong = color_problem(typ, name, color);
    if wrong != "" { return wrong; }
    let tail = "";
    if parts.len() == 3 { tail = parts[2]; }
    let lead = size + "-" + color;
    if form == "fixed" { return fixed_problem(typ, name, lead + "-", tail); }
    if form == "cut" { return length_problem(typ, name, lead + "-", tail); }
    set_problem(typ, name, lead, color, tail)
}
fn is_code(typ, rest) {
    let parts = rest.split("-");
    if !shaped(typ, parts) { return false; }
    problem(typ, parts) == ""
}
fn unshaped(typ, rest) {                // no added hyphen makes it a real code: says how a code of the type is written
    let size = rest.split("-")[0];
    if !digits(size) { return "`" + typ + rest + "` is not a MISUMI slot cover ordering code"; }
    let wrong = size_problem(typ, typ + rest, size);
    if wrong != "" { return wrong; }
    let text = typ + rest + ": ";
    text += typ + " codes are written like ";
    text += typ + size + "-";
    text += cell("types", typ, "example");
    text + " " + page_of(typ)
}
fn suggest(typ, rest) {                 // the code lacks a hyphen: names every real code with one more; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { refuse("invalid", unshaped(typ, rest)); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn written(fields) {                    // everything after the type, as it was typed
    if fields.joined != () { return fields.joined.to_upper(); }
    let rest = fields.size_code.to_string();
    if fields.second != () { rest += "-" + fields.second.to_string(); }
    if fields.third != () { rest += "-" + fields.third.to_string(); }
    rest.to_upper()
}
fn scaled_note(figure) {
    let text = " Radii and the sizes without a printed number are scaled from the catalog drawing or left out.";
    if figure == "Z" { text += " The width across the clip tips is drawn to their outer sides, where its extension lines end."; }
    text
}
fn description(number, typ, set) {
    let text = "MISUMI " + number + " " + cell("types", typ, "name");
    text += ", 2019 US catalog p." + cell("types", typ, "page") + ".";
    if set != "NONE" { text += " One piece of the set is drawn."; }
    text += scaled_note(cell("types", typ, "figure"));
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = written(fields);
    let why = cell("not_modeled", typ, "why");
    if why != "" {
        let text = typ + rest + ": " + typ;
        text += " is not modeled: " + why;
        text += " (2019 US catalog p." + cell("not_modeled", typ, "page");
        refuse("not_modelled", text + ")");
    }
    let parts = rest.split("-");
    if !shaped(typ, parts) { suggest(typ, rest); }
    let wrong = problem(typ, parts);
    if wrong != "" { refuse("invalid", wrong); }

    let form = cell("types", typ, "form");
    let color = "NONE";
    let tail = "NONE";
    if form == "length" { tail = parts[1]; } else { color = parts[1]; }
    if parts.len() == 3 { tail = parts[2]; }
    let mm = 0.0;                       // the one length of the type, else the length in the code
    if table("pieces", typ, "length_mm") == () { mm = parse_float(tail); } else { mm = tnum("pieces", typ, "length_mm"); }
    let set = "NONE";
    if tail.starts_with("SET") { set = tail; }
    let material = cell("types", typ, "material");
    let shade = "none printed";
    if color != "NONE" {
        material = cell("colors", typ + "-" + color, "material");
        shade = cell("colors", typ + "-" + color, "name");
    }
    let surface = cell("types", typ, "surface");
    if surface == "" { surface = "none printed"; }
    let number = typ + rest;
    let params = #{ part_type: typ, size_code: parts[0], color_code: color, tail_code: tail, length: mm };
    let props = #{ part_number: number, material: material, color: shade, surface: surface, order_set: set, description: description(number, typ, set) };
    #{ configuration: cell("types", typ, "figure") + parts[0], parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let second = ();
    let third = ();
    if parameters.color_code != "NONE" { second = parameters.color_code; }
    if parameters.tail_code != "NONE" {
        if second == () { second = parameters.tail_code; } else { third = parameters.tail_code; }
    }
    #{ part_type: parameters.part_type, size_code: parameters.size_code, second: second, third: third }
}
