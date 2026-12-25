// MISUMI L-gibs: 2019 US catalog p.729. The words and the order of every refusal are the checker's (src/catalogue.py).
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
// B-A-S[-SC]; () when the text is not written this way
fn split_code(rest) {
    let parts = rest.split("-");
    if parts.len() < 3 { return (); }
    for i in 0..3 { if !number_shaped(parts[i]) { return (); } }
    let extra = words(parts, 3);
    if extra == () { return (); }
    #{ size: parts[0], length: parts[1], relief: parts[2], extra: extra }
}
fn sc_value(extra) {                     // "5" of SC5; "" for anything else
    if !extra.starts_with("SC") { return ""; }
    let value = extra.sub_string(2);
    if !digits(value) || value.starts_with("0") || value.len() > 3 { return ""; }
    value
}
fn size_problem(typ, name, code, page) {
    let all = cell("lists", "B", "items");
    if !listed(all, code.size) { return not_listed(name, "B", code.size, " " + page, all); }
    let place = " for B " + code.size;
    place += " " + page;
    let lengths = cell("sizes", code.size, "A");
    let length = shown(code.length);
    if !listed(lengths, length) { return not_listed(name, "A", code.length, place, lengths); }
    let missing = table("types", typ, "not_for");
    if missing != () {
        if listed(missing, code.size) {
            let said = name + ": ";
            said += typ + " is not offered in B ";
            said += code.size + " ";
            said += page;
            return said;
        }
        if listed(missing, code.size + "-" + length) {
            let said = name + ": ";
            said += typ + " is not offered in B ";
            said += code.size + " with A ";
            said += length + " ";
            said += page;
            return said;
        }
    }
    let reliefs = cell("sizes", code.size, "S");
    if !listed(reliefs, shown(code.relief)) { return not_listed(name, "S", code.relief, place, reliefs); }
    ""
}
fn alteration_problem(typ, name, code, page) {
    let extra = code.extra;
    if extra == "" { return ""; }
    let value = sc_value(extra);
    if value == "" {
        let text = name + ": the alteration " + extra;
        return text + " is not printed for " + typ + " " + page + "; printed: SC<whole mm>";
    }
    let most = num("sizes", code.size, "T") - num("drawing", "sc_rest", "value");
    if parse_float(value) >= num("drawing", "sc_min", "value") && parse_float(value) <= most { return ""; }
    let text = name + ": SC must be 1 to " + shown(most.to_string());
    text + " mm in 1 mm steps for B " + code.size + " " + page
}
// "" for a code the page offers, the reason for any other; () when it is not written as a code
fn offered(typ, rest) {
    let code = split_code(rest);
    if code == () { return (); }
    let page = "(2019 US catalog p." + cell("types", typ, "page") + ")";
    let name = typ + rest;
    let found = size_problem(typ, name, code, page);
    if found == "" { found = alteration_problem(typ, name, code, page); }
    found
}
// Why the code is not made here, or "" when it is; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let reason = table("refused", typ, "reason");
    if reason == () { return offered(typ, rest); }
    let text = typ + rest + ": " + typ + " is not modeled (2019 US catalog p." + cell("refused", typ, "page") + "): " + reason;
    let near = cell("refused", typ, "near");
    if offered(near, rest) == "" { text += "; near code: " + near + rest; }
    text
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
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI L-gib ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn limits_text(typ, altered) {
    if altered { return " SC is drawn at its nominal value."; }
    if num("types", typ, "s_lower") <= 0.0 { return " S is drawn at its nominal value."; }
    " S is drawn at the middle of its printed limits +0.02/+0.05."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.lead.to_string() + fields.tail.to_string().to_upper();
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" && table("refused", typ, "reason") != () { refuse("not_modelled", wrong); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(rest);
    let size = code.size;
    let length = shown(code.length);
    let plain = size + "-" + length + "-" + shown(code.relief);
    let holes = "2";
    if listed(cell("sizes", size, "three"), length) { holes = "3"; }
    let row = size + "-" + holes;
    let dowel = table("types", typ, "dowel") != ();
    if dowel { row += "-N"; }
    let depth = parse_float(code.relief) + (num("types", typ, "s_lower") + num("types", typ, "s_upper")) / 2.0;
    let altered = code.extra != "";
    if altered { plain += "-" + code.extra; depth = parse_float(sc_value(code.extra)); }
    let number = typ + plain;
    let desc = "MISUMI " + number + " L-gib, 2019 US catalog p." + cell("types", typ, "page");
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI. " + holes + " holes counterbored d1 ";
    desc += cell("sizes", size, "d1") + " x " + cell("sizes", size, "h") + " deep from the front, d2 " + cell("sizes", size, "d2") + " mm.";
    desc += limits_text(typ, altered) + " The corners are printed C0.5 or less and drawn C0.5.";
    if dowel { desc += " The two dowel holes are l apart as printed and drawn centered on A."; }
    if typ == "GRMZ" { desc += " The solid lubricant plugs are not drawn."; }
    let params = #{ part_type: typ, rest: plain, a_len: parse_float(length), relief_s: depth, dowel_p: num("pitch", length, "l") };
    let props = #{ part_number: number, material: cell("types", typ, "material"), description: desc };
    if table("types", typ, "surface") != () {
        props.surface_treatment = cell("types", typ, "surface");
        props.hardness = cell("types", typ, "hardness");
    }
    #{ configuration: row, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    let rest = parameters.rest;
    #{ part_type: parameters.part_type, lead: rest.sub_string(0, 1), tail: rest.sub_string(1) }
}
