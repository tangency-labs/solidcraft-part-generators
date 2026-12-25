// MISUMI oil free gibs: 2019 US catalog p.731. The words and the order of every refusal are the checker's (src/catalogue.py).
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
// B-T-A; () when the text is not written this way
fn split_code(rest) {
    let parts = rest.split("-");
    if parts.len() != 3 { return (); }
    for part in parts { if !number_shaped(part) { return (); } }
    #{ size: parts[0], thick: parts[1], length: parts[2] }
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(rest);
    if code == () { return (); }
    let page = "(2019 US catalog p." + cell("types", typ, "page") + ")";
    let name = typ + rest;
    let all = cell("lists", "B", "items");
    if !listed(all, code.size) { return not_listed(name, "B", code.size, " " + page, all); }
    let place = " for B " + code.size + " " + page;
    let thick = cell("sizes", code.size, "T");
    if shown(code.thick) != thick { return not_listed(name, "T", code.thick, place, thick); }
    let lengths = cell("sizes", code.size, "A");
    if !listed(lengths, shown(code.length)) { return not_listed(name, "A", code.length, place, lengths); }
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
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI oil free gib ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.lead.to_string() + fields.tail.to_string().to_upper();
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(rest);
    let size = code.size;
    let plain = size + "-" + shown(code.thick) + "-" + shown(code.length);
    let holes = "2";
    if listed(cell("sizes", size, "three"), shown(code.length)) { holes = "3"; }
    let number = typ + plain;
    let desc = "MISUMI " + number + " oil free gib, 2019 US catalog p." + cell("types", typ, "page");
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI. " + holes + " holes counterbored d1 ";
    desc += cell("sizes", size, "d1") + " x " + cell("sizes", size, "h") + " deep from the front, d2 " + cell("sizes", size, "d2");
    desc += " mm. The solid lubricant plugs are not drawn. The corners are printed C0.5 or less and drawn C0.5.";
    let params = #{ part_type: typ, rest: plain, a_len: parse_float(code.length) };
    #{ configuration: size + "-" + holes, parameters: params, properties: #{ part_number: number, material: cell("types", typ, "material"), description: desc } }
}
fn fields(configuration, parameters) {
    let rest = parameters.rest;
    #{ part_type: parameters.part_type, lead: rest.sub_string(0, 1), tail: rest.sub_string(1) }
}
