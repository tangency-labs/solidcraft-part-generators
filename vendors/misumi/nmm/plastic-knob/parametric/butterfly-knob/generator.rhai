// MISUMI plastic knobs: 2019 US catalog pp.3220-3221. One row per type and printed size; src/catalogue.py gives the same words.
fn text_of(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () { let cell = tbl;
        cell += "/" + key;
        cell += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell); }
    value.to_string()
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
fn is_number(text) {
    let parts = text.split(".");
    if parts.len() > 2 { return false; }
    for part in parts { if !digits(part) { return false; } }
    true
}
fn nearest(items, wanted) {             // the listed number nearest to it, the first of two equally near; "" when not a number
    if !is_number(wanted) { return ""; }
    let value = parse_float(wanted);
    let best = "";
    let gap = 0.0;
    for item in items.split("|") {
        let off = parse_float(item) - value;
        if off < 0.0 { off = -off; }
        if best == "" || off < gap { best = item; gap = off; }
    }
    best
}
fn piece(items, wanted, at) {           // part `at` of the listed M-D keys whose first part is `wanted`
    let found = "";
    for item in items.split("|") {
        let halves = item.split("-");
        if halves[0] != wanted { continue; }
        if found != "" { found += "|"; }
        found += halves[at];
    }
    found
}
fn d_problem(typ, code, parts, page) {
    let items = text_of("lists", typ, "items");
    if parts.len() < 2 {
        let text = code + ": " + typ + " codes are written ";
        text += typ + "<M>-<D> " + page;
        return text + "; printed: " + spelled(items);
    }
    let key = parts[0] + "-" + parts[1];
    if !listed(items, key) {
        let same = piece(items, parts[0], 1);
        let near = "";
        if same != "" { near = nearest(same, parts[1]); }
        let text = code + ": " + typ + key;
        text += " is not a printed size " + page;
        text += "; printed: " + spelled(items);
        if near != "" { text += "; the nearest is " + typ + parts[0] + "-" + near; }
        return text;
    }
    if parts.len() > 2 {
        return code + ": the code ends after D " + page + "; order " + typ + key;
    }
    ""
}
fn color_problem(typ, code, parts, page) {
    let m = parts[0];
    if parts.len() < 2 {
        let text = code + ": " + typ + m + " needs a knob color ";
        text += page + "; order " + typ + m;
        return text + "-B (black) or " + typ + m + "-R (red)";
    }
    if parts[1] != "B" && parts[1] != "R" {
        let text = code + ": knob color " + parts[1];
        return text + " is not printed " + page + "; printed: B (black), R (red)";
    }
    if parts.len() > 2 {
        let text = code + ": the code ends after the color " + page;
        text += "; order " + typ + m;
        return text + "-" + parts[1];
    }
    ""
}
fn length_problem(typ, code, parts, page) {
    let m = parts[0];
    let lengths = text_of("sizes", typ + m, "lengths");
    if parts.len() < 2 {
        let text = code + ": " + typ + m + " needs a length L ";
        return text + page + "; printed: " + spelled(lengths);
    }
    if !listed(lengths, parts[1]) {
        let near = nearest(lengths, parts[1]);
        let text = code + ": L " + parts[1] + " mm is not printed for ";
        text += typ + m + " " + page;
        text += "; printed: " + spelled(lengths);
        if near != "" { text += "; the nearest is " + typ + m + "-" + near; }
        return text;
    }
    if parts.len() > 2 {
        let text = code + ": the code ends after L " + page;
        text += "; order " + typ + m;
        return text + "-" + parts[1];
    }
    ""
}
fn joined(parts) {
    let text = "";
    for i in 0..parts.len() {
        if i > 0 { text += "-"; }
        text += parts[i];
    }
    text
}
fn problem(typ, parts) {
    let code = typ + joined(parts);
    let page = "(2019 US catalog p." + text_of("types", typ, "page") + ")";
    let form = text_of("types", typ, "form");
    if form == "D" { return d_problem(typ, code, parts, page); }
    let m = parts[0];
    let items = text_of("lists", typ, "items");
    if !listed(items, m) {
        let text = code + ": M" + m + " is not offered for " + typ;
        text += " " + page + "; printed M: " + spelled(items);
        if typ == "NHMS" && m == "5" { text += "; the table prints a dash for NHMS M5, NHM5 is the type it offers at M5"; }
        return text;
    }
    if form == "color" { return color_problem(typ, code, parts, page); }
    if form == "L" { return length_problem(typ, code, parts, page); }
    if parts.len() > 1 {
        let text = code + ": " + typ + " is tapped and has no length ";
        return text + page + "; order " + typ + m;
    }
    ""
}
fn readable(parts) {
    for part in parts { if part == "" { return false; } }
    digits(parts[0])
}
fn offered(typ, code) {
    let parts = code.split("-");
    if !readable(parts) { return false; }
    problem(typ, parts) == ""
}
fn suggest(typ, rest) {                 // the code may lack a hyphen: names every offered code with one more
    let names = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !offered(typ, code) { continue; }
        if names != "" { names += " or "; }
        names += typ + code;
    }
    if names != "" { refuse("invalid", typ + rest + ": did you mean " + names + "?"); }
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.rest.to_string().to_upper();
    let parts = rest.split("-");
    let form = text_of("types", typ, "form");
    if form != "plain" && parts.len() == 1 {
        let known = form != "D" && listed(text_of("lists", typ, "items"), parts[0]);
        if !known { suggest(typ, rest); }
    }
    if !readable(parts) { refuse("invalid", "`" + typ + rest + "` is not a MISUMI plastic knob ordering code"); }
    let wrong = problem(typ, parts);
    if wrong != "" { refuse("invalid", wrong); }
    built(typ, form, parts)
}
fn built(typ, form, parts) {
    let size = parts[0];
    if form == "D" { size += "-" + parts[1]; }
    let row = typ + size;
    let tail = "NONE";
    if form == "L" || form == "color" { tail = parts[1]; }
    let length = text_of("sizes", row, "stud_l");
    if form == "L" { length = tail; }
    let number = row;
    if tail != "NONE" { number += "-" + tail; }
    let color = table("types", typ, "color");
    if form == "color" {
        color = "black";
        if tail == "R" { color = "red"; }
    }
    let desc = "MISUMI " + number + " plastic knob, 2019 US catalog p." + text_of("types", typ, "page");
    desc += ". The outline of the head is appearance, approximate. ";
    desc += text_of("types", typ, "rohs") + " as printed. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size, tail_code: tail, stud_l: parse_float(length) };
    let props = #{ part_number: number, material: table("types", typ, "knob_material"), screw_material: table("types", typ, "screw_material"), surface: table("types", typ, "surface"), color: color, mass_g: text_of("sizes", row, "mass"), description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let rest = parameters.size_code;
    if parameters.tail_code != "NONE" { rest += "-" + parameters.tail_code; }
    #{ part_type: parameters.part_type, rest: rest }
}
