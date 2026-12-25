// MISUMI bottom mount shaft supports, set screw type, 2019 US catalog p.318. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.318)" }
fn printed(items) {
    let text = items.to_string();
    if text == "" { return []; }
    text.split("|")
}
fn spelled(items) {
    let text = "";
    for item in items {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn listed(items, wanted) {
    let found = false;
    for item in items {
        if item == wanted { found = true; }
    }
    found
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") {
        if c != "" && !("0123456789".contains(c)) { return false; }
    }
    true
}
fn numeric(text) {                      // a digit, then digits and dots
    if !digits(text.sub_string(0, 1)) { return false; }
    for c in text.split("") {
        if c != "" && !("0123456789.".contains(c)) { return false; }
    }
    true
}
fn trimmed(fraction) {                  // 50 as 5, 00 as nothing
    let text = fraction;
    for i in 0..fraction.len() {
        if !text.ends_with("0") { break; }
        text = text.sub_string(0, text.len() - 1);
    }
    text
}
fn canonical(text) {                    // 035.50 as 35.5; "" when it is not a number
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) { return ""; }
    let whole = parts[0];               // kept as text: parse_int() stops at 18 digits
    while whole.len() > 1 && whole.starts_with("0") { whole = whole.sub_string(1); }
    if parts.len() == 1 { return whole; }
    if !digits(parts[1]) { return ""; }
    let fraction = trimmed(parts[1]);
    if fraction == "" { return whole; }
    whole + "." + fraction
}
fn one_step(value) {
    let parts = value.split(".");
    if parts.len() == 1 { return true; }
    parts[1].len() == 1
}
fn kind(typ, column) { table("types", typ, column).to_string() }
fn sizes(typ) { printed(table("design", kind(typ, "series"), "value")) }
fn heights(typ, size) {
    let name = "standard";
    if kind(typ, "series") == "wide" { name = "wide"; }
    printed(table(name, size, "heights"))
}
fn num(value) {
    if value == () {
        refuse("invalid", "a table value the reader needs is missing: an H of the standard table has no value");
    }
    // Numeric table cells already carry a number; preserve its runtime type.
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn inside(typ, size, value) {           // H min < HC < H max, of the standard types only
    let number = parse_float(value);
    let low = num(table("standard", size, "h_min"));
    let high = num(table("standard", size, "h_max"));
    low < number && number < high
}
fn order(typ, size, height) { "; order " + typ + size + "-" + height }
fn size_problem(typ, size, name) {
    let text = name + ": D " + size + " mm is not listed for ";
    text += typ + " " + page();
    text + "; listed: " + spelled(sizes(typ))
}
fn between(typ, size, value) {
    if kind(typ, "series") != "standard" || value == "" { return false; }
    if !one_step(value) { return false; }
    inside(typ, size, value)
}
fn listed_problem(typ, size, height, name) {
    let offered = heights(typ, size);
    if listed(offered, height) { return ""; }
    let text = name + ": H " + height + " mm is not listed for ";
    text += typ + size + " " + page();
    text += "; listed: " + spelled(offered);
    let value = canonical(height);
    if listed(offered, value) { return text + order(typ, size, value); }
    if between(typ, size, value) {
        text += "; another height is ordered as HC: ";
        text += typ + size + "-HC" + value;
    }
    text
}
fn wide_hc(typ, size, value, name) {
    let text = name + ": HC, the mounting height alteration, ";
    text += "is not available for the wide types " + page();
    if listed(heights(typ, size), value) { text += order(typ, size, value); }
    text
}
fn range_problem(typ, size, given, value, name) {
    let offered = heights(typ, size);
    let text = name + ": HC " + given + " mm is not inside the range of ";
    text += typ + size + " " + page() + ": ";
    text += offered[0] + " < HC < " + offered[offered.len() - 1];
    if listed(offered, value) { text += order(typ, size, value); }
    text
}
fn hc_problem(typ, size, given, name) {
    let value = canonical(given);
    if kind(typ, "series") == "wide" { return wide_hc(typ, size, value, name); }
    if value == "" || !one_step(value) {
        let text = name + ": HC is written as HC and the height in 0.1 mm steps, ";
        return text + "as in HC35.6 " + page();
    }
    if !inside(typ, size, value) { return range_problem(typ, size, given, value, name); }
    if value != given {
        let text = name + ": HC " + given + " mm is written " + value;
        return text + order(typ, size, "HC" + value);
    }
    ""
}
fn both_problem(typ, size, height, name) {      // H and HC together: HC replaces H
    let value = canonical(height.split("-HC")[1]);
    let text = name + ": HC replaces H, the code takes one of them " + page();
    if value == "" { return text; }
    if hc_problem(typ, size, value, name) == "" { text += order(typ, size, "HC" + value); }
    text
}
// Why the catalog does not offer the code, or "" when it does.
fn problem(typ, size, height) {
    let name = typ + size + "-" + height;
    if !listed(sizes(typ), size) { return size_problem(typ, size, name); }
    if height.contains("-HC") { return both_problem(typ, size, height, name); }
    if height.starts_with("HC") { return hc_problem(typ, size, height.sub_string(2), name); }
    listed_problem(typ, size, height, name)
}
fn hc_word(text) {
    if !text.starts_with("HC") { return false; }
    numeric(text.sub_string(2))
}
fn pieces(rest) {                       // [D, height] of 25-30 or 25-HC35.6; () when it is not written like that
    let parts = rest.split("-");
    if parts.len() < 2 || !digits(parts[0]) { return (); }
    if parts.len() == 2 {
        if !numeric(parts[1]) && !hc_word(parts[1]) { return (); }
        return [parts[0], parts[1]];
    }
    if parts.len() != 3 || !numeric(parts[1]) || !hc_word(parts[2]) { return (); }
    [parts[0], parts[1] + "-" + parts[2]]
}
fn is_code(typ, rest) {
    let parts = pieces(rest);
    if parts == () { return false; }
    problem(typ, parts[0], parts[1]) == ""
}
fn suggest(typ, rest) {                 // names every real code with one more hyphen; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i) + "-";
        code += rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last != "" {
        if names != "" { names += " or "; }
        refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
    }
    let size = sizes(typ)[0];
    let text = typ + rest + ": expected a code like ";
    text += typ + size + "-";
    text += heights(typ, size)[0];
    refuse("invalid", text + ": type, D, then - and H as printed " + page());
}
fn unlisted(typ) {
    let text = typ + " is not a printed type: ";
    text += table("not_printed_types", typ, "reason") + "; nearest: ";
    text += table("not_printed_types", typ, "nearest") + " (2019 US catalog p.";
    refuse("invalid", text + table("not_printed_types", typ, "page").to_string() + ")");
}
fn letters(rest) {                      // what follows the type before D begins: N of SHSBAN
    let text = "";
    for c in rest.split("") {
        if c == "" { continue; }
        if !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(c)) { break; }
        text += c;
    }
    text
}
fn known_type(typ, rest) {
    let more = letters(rest);
    if table("not_printed_types", typ + more, "reason") != () { unlisted(typ + more); }
    if table("not_printed_types", typ, "reason") != () { unlisted(typ); }
    if more == "" { return; }
    let text = "`" + typ + rest;
    refuse("invalid", text + "` is not a MISUMI bottom mount shaft supports ordering code");
}
// The note beside each wide table: D 30 to 40 come with two screws (set screws on the set screw type).
fn accessories(typ, size) {
    let text = kind(typ, "accessories");
    if kind(typ, "series") != "wide" || parse_int(size) < 30 { return text; }
    let rest = text.sub_string(1);
    if typ.starts_with("SHSC") || typ.starts_with("SHBM") {      // the set screw types take set screws
        rest = rest.split("head cap screw")[0] + "set screw";
    }
    "2" + rest + "s"
}
fn row_name(typ, size) {
    if kind(typ, "series") == "wide" { return "W" + size; }
    if kind(typ, "aluminum") != "yes" { return size; }
    if table("standard", size, "own_al_t") == "yes" { return "A" + size; }
    size
}
fn description(number) {
    let text = "MISUMI " + number + " bottom mount shaft support, set screw type, 2019 US catalog p.318. ";
    text += "Threads are cosmetic on bores of tap drill size; screws are not included. ";
    text + "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let rest = "";
    if fields.joined != () { rest = fields.joined.to_string(); }
    else { rest = fields.d_code.to_string() + "-"; rest += fields.h_code.to_string(); }
    rest = rest.to_upper();
    let typ = fields.part_type.to_string();
    known_type(typ, rest);
    let parts = pieces(rest);
    if parts == () { suggest(typ, rest); }
    let wrong = problem(typ, parts[0], parts[1]);
    if wrong != "" { refuse("invalid", wrong); }

    let size = parts[0];
    let height = parts[1];
    let number = typ + size + "-" + height;
    let value = height;
    if height.starts_with("HC") { value = height.sub_string(2); }
    let params = #{ part_type: typ, d_code: size, h_code: height, height: parse_float(value) };
    let props = #{ part_number: number, material: kind(typ, "material"), surface: kind(typ, "surface") };
    props.accessories = accessories(typ, size) + ", not modeled";
    props.description = description(number);
    #{ configuration: row_name(typ, size), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, d_code: parameters.d_code, h_code: parameters.h_code }
}
