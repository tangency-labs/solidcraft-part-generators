// MISUMI grooved gibs: 2019 US catalog p.737. The words and the order of every refusal are the checker's (src/catalogue.py).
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
fn word_shaped(text) {                   // an alteration: a letter, then letters and digits
    if text == "" { return false; }
    if !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(text.sub_string(0, 1))) { return false; }
    for c in text.split("") { if c != "" && !("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789".contains(c)) { return false; } }
    true
}
fn words(parts, first) {                 // the alterations from this place on, joined; () when one is not written like that
    let text = "";
    for i in first..parts.len() {
        if !word_shaped(parts[i]) { return (); }
        if text != "" { text += "-"; }
        text += parts[i];
    }
    text
}
fn not_listed(name, letter, value, place, items) {
    let text = name + ": " + letter + " " + value;
    text += " mm is not listed" + place;
    text + "; listed: " + spelled(items)
}
// B-A-S[-alteration]; () when the text is not written this way
fn split_code(rest) {
    let parts = rest.split("-");
    if parts.len() < 3 { return (); }
    for i in 0..3 { if !number_shaped(parts[i]) { return (); } }
    let extra = words(parts, 3);
    if extra == () { return (); }
    #{ size: parts[0], length: parts[1], groove: parts[2], extra: extra }
}
fn sc_value(extra) {                     // "10" of SC10; "" for any other alteration
    if !extra.starts_with("SC") { return ""; }
    let value = extra.sub_string(2);
    if !digits(value) || value.starts_with("0") || value.len() > 3 { return ""; }
    value
}
fn size_problem(name, code, page) {
    let all = cell("lists", "B", "items");
    if !listed(all, code.size) { return not_listed(name, "B", code.size, " " + page, all); }
    let place = " for B " + code.size + " " + page;
    let lengths = cell("sizes", code.size, "A");
    if !listed(lengths, shown(code.length)) { return not_listed(name, "A", code.length, place, lengths); }
    let depths = cell("sizes", code.size, "S");
    if !listed(depths, shown(code.groove)) { return not_listed(name, "S", code.groove, place, depths); }
    ""
}
fn alteration_problem(typ, name, code, page) {
    let extra = code.extra;
    if extra == "" || extra == "NC" { return ""; }
    if extra.contains("-") { return name + ": the page shows a code with one alteration only, not " + extra + " " + page; }
    let value = sc_value(extra);
    if value == "" {
        let text = name + ": the alteration " + extra;
        return text + " is not printed for " + typ + " " + page + "; printed: SC<whole mm>, NC";
    }
    let most = table("sizes", code.size, "sc_max");
    if most == () { return name + ": SC is not applicable to B " + code.size + " " + page; }
    let least = num("drawing", "sc_min", "value");
    if parse_float(value) >= least && parse_float(value) <= parse_float(most.to_string()) { return ""; }
    let text = name + ": SC must be 1 to " + most.to_string();
    text + " mm in 1 mm steps for B " + code.size + " " + page
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(rest);
    if code == () { return (); }
    let page = "(2019 US catalog p." + cell("types", typ, "page") + ")";
    let name = typ + rest;
    let found = size_problem(name, code, page);
    if found == "" { found = alteration_problem(typ, name, code, page); }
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
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI grooved gib ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn hole_text(typ, size) {
    let cb = " counterbored d1 " + cell("sizes", size, "d1") + " x " + cell("sizes", size, "h");
    cb += " deep, d2 " + cell("sizes", size, "d2") + " mm";
    if typ == "SGRA" { return "Four holes" + cb + ", from the back"; }
    let thread = cell("sizes", size, "M");
    "Four M" + thread + " threads from the front, 2 x M deep; two holes" + cb + ", from the groove floor"
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.lead.to_string() + fields.tail.to_string().to_upper();
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(rest);
    let plain = code.size + "-" + shown(code.length) + "-" + shown(code.groove);
    let row = typ + "-" + code.size;
    let middle = (num("drawing", "fit_lower", "value") + num("drawing", "fit_upper", "value")) / 2.0;
    let depth = parse_float(code.groove) + middle;
    if code.extra != "" { plain += "-" + code.extra; }
    if code.extra == "NC" { row += "-NC"; }
    if code.extra.starts_with("SC") { depth = parse_float(sc_value(code.extra)); }
    let number = typ + plain;
    let desc = "MISUMI " + number + " grooved gib, 2019 US catalog p." + cell("types", typ, "page");
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI. " + hole_text(typ, code.size);
    desc += ". W and S are drawn at the middle of their printed limits +0.05/+0.15, SC at its nominal value.";
    desc += " Tap drills are approximate and threads cosmetic. The corners are printed C0.5 or less and drawn C0.5.";
    if code.extra == "NC" { desc += " The two dowel holes are drawn in the middle of A, where the page shows them without a number."; }
    let params = #{ part_type: typ, rest: plain, a_len: parse_float(code.length), groove_s: depth };
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface_treatment: cell("types", typ, "surface"),
        hardness: cell("types", typ, "hardness"), description: desc };
    #{ configuration: row, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    let rest = parameters.rest;
    #{ part_type: parameters.part_type, lead: rest.sub_string(0, 1), tail: rest.sub_string(1) }
}
