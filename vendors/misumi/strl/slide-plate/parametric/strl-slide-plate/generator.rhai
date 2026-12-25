// MISUMI oil free slide plates: 2019 US catalog p.733. The words and the order of every refusal are the checker's (src/catalogue.py).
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
// W-L; () when the text is not written this way
fn split_code(rest) {
    let parts = rest.split("-");
    if parts.len() != 2 || !number_shaped(parts[0]) || !number_shaped(parts[1]) { return (); }
    #{ width: parts[0], length: parts[1] }
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(rest);
    if code == () { return (); }
    let page = "(2019 US catalog p." + cell("types", typ, "page");
    page += ")";
    let name = typ + rest;
    let width = code.width;
    let all = cell("lists", "W", "items");
    if !listed(all, width) { return not_listed(name, "W", width, " " + page, all); }
    let widths = cell("types", typ, "W");
    if !listed(widths, width) {
        let said = name + ": ";
        said += typ + " is not offered in W ";
        said += width + " ";
        said += page + "; offered: ";
        said += spelled(widths);
        return said;
    }
    let lengths = cell("widths", width, "L");
    if !listed(lengths, shown(code.length)) { return not_listed(name, "L", code.length, " for W " + width + " " + page, lengths); }
    let fewer = table("types", typ, "L");
    if fewer != () {
        if !listed(fewer, shown(code.length)) {
            let text = name + ": ";
            text += typ + " is not offered in L ";
            text += shown(code.length);
            let said = text + " ";
            said += page + "; offered: ";
            said += spelled(fewer);
            return said;
        }
    }
    ""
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
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI oil free slide plate ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
// Where the first hole is and how far the next ones are, along L and along W
fn places(size, width, length) {
    let columns = num("layout", size, "columns");
    let x = parse_float(length) / 2.0;
    let step = 0.0;
    if columns > 1.0 { x = num("layout", size, "X"); step = num("layout", size, "l1"); }
    let y = parse_float(width) / 2.0;
    let across = 0.0;
    if table("layout", size, "Y") != () { y = num("layout", size, "Y"); across = num("layout", size, "l2"); }
    #{ x: x, step: step, y: y, across: across }
}
fn hole_text(typ, width, count) {
    let key = typ + "-" + width;
    let text = count + " holes ";
    if count == "1" { text = "1 hole "; }
    text += "d " + cell("holes", key, "d") + " mm, " + cell("types", typ, "head") + " d1 ";
    text + cell("holes", key, "d1") + " x " + cell("holes", key, "t") + " deep in the face with the rounded edges, for " + cell("holes", key, "screw") + " screws."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.lead.to_string() + fields.tail.to_string().to_upper();
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(rest);
    let length = shown(code.length);
    let size = code.width + "-" + length;
    let count = cell("layout", size, "holes");
    let at = places(size, code.width, length);
    let number = typ + size;
    let desc = "MISUMI " + number + " oil free slide plate, 2019 US catalog p." + cell("types", typ, "page");
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI. " + hole_text(typ, code.width, count);
    desc += " The solid lubricant plugs and the included screws are not drawn.";
    if count == "1" { desc += " The hole is drawn in the middle of the plate, where the page shows it without a number."; }
    let params = #{ part_type: typ, rest: size, a_len: parse_float(length), x_first: at.x, pitch_x: at.step, y_first: at.y, pitch_y: at.across };
    let props = #{ part_number: number, material: cell("types", typ, "material"), description: desc };
    #{ configuration: typ + "-" + code.width + "-" + count, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    let rest = parameters.rest;
    #{ part_type: parameters.part_type, lead: rest.sub_string(0, 1), tail: rest.sub_string(1) }
}
