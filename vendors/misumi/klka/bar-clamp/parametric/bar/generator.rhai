// MISUMI bar clamps for posts, 2019 US catalog p.2274. The two designs share this reader; their tables differ.
// The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.2274)" }
fn cell(tbl, row, column) {             // a table text the part cannot do without
    let value = table(tbl, row, column);
    if value == () {
        let name = tbl + "/" + row;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn only(text, allowed) {
    if text == "" { return false; }
    for c in text.split("") {
        if c != "" && !(allowed.contains(c)) { return false; }
    }
    true
}
fn pieces(rest) {                       // [D, length] of 10-30; () when it is not written like that
    let parts = rest.split("-");
    if parts.len() != 2 || !only(parts[0], "0123456789") { return (); }
    if !only(parts[1], "0123456789.") || parts[1].starts_with(".") { return (); }
    parts
}
fn whole(text) {                        // 30.0 and 030 as 30; "" when it is no whole number
    let parts = text.split(".");
    if parts.len() > 2 { return ""; }
    if parts.len() == 2 && parts[1] != "" && !only(parts[1], "0") { return ""; }
    let value = parts[0];
    while value.starts_with("0") { value = value.sub_string(1); }
    value
}
fn others(size, tail) {                 // the types that are offered in this D, each with the size
    let text = "";
    for typ in table("sizes", size, "makers").to_string().split("|") {
        if text != "" { text += ", "; }
        text += typ + size + tail;
    }
    text
}
fn not_offered(typ, size, length, name) {
    let tail = "";
    if listed(table("sizes", size, "lengths"), length) { tail = "-" + length; }
    let text = name + ": D " + size + " mm is not offered as ";
    text += typ + " " + page();
    text += "; offered in another material or finish: ";
    text + others(size, tail)
}
fn wrong_length(typ, size, length, name) {
    let lengths = table("sizes", size, "lengths");
    if listed(lengths, length) { return ""; }
    let text = name + ": " + table("design", "letter", "value");
    text += " " + length + " mm is not listed for ";
    text += typ + size + " " + page();
    text += "; listed: " + spelled(lengths);
    let near = whole(length);
    if listed(lengths, near) { text += "; order " + typ + size + "-" + near; }
    text
}
// Why the catalog does not offer the code, or "" when it does.
fn problem(typ, size, length) {
    let name = typ + size + "-" + length;
    if table("sizes", size, "lengths") == () {
        let text = name + ": D " + size + " mm is not listed for ";
        text += typ + " " + page();
        return text + "; listed: " + spelled(table("types", typ, "sizes"));
    }
    if !listed(table("types", typ, "sizes"), size) { return not_offered(typ, size, length, name); }
    wrong_length(typ, size, length, name)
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
    let size = table("types", typ, "sizes").to_string().split("|")[0];
    let text = typ + rest + ": expected a code like ";
    text += typ + size + "-";
    text += table("sizes", size, "lengths").to_string().split("|")[0];
    text += ": type, D, then - and " + table("design", "letter", "value");
    refuse("invalid", text + " as printed " + page());
}
fn description(number) {
    let text = "MISUMI " + number + " bar clamp for posts, 2019 US catalog p.2274. ";
    text += "Nominal sizes; the printed limits of D and D1 are in the properties. Threads are cosmetic on bores of tap drill size. ";
    if table("design", "letter", "value") == "P" {
        text += "The groove at the shoulder is scaled from the drawing; not a printed dimension. ";
    }
    text += "The clamp screws are not modeled.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn code_text(fields) {                  // everything after the type, as written
    if fields.joined != () { return fields.joined.to_upper(); }
    let rest = fields.d_code.to_string() + "-";
    rest += fields.length_code.to_string();
    rest.to_upper()
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = code_text(fields);
    let parts = pieces(rest);
    if parts == () { suggest(typ, rest); }
    let size = parts[0];
    let length = parts[1];
    let wrong = problem(typ, size, length);
    if wrong != "" { refuse("invalid", wrong); }

    let number = typ + size + "-" + length;
    let screws = cell("sizes", size, "screws");
    let note = table("types", typ, "screw_note");
    if note != () { screws += note; }
    let params = #{ part_type: typ, d_code: size, length_code: length, length_l: parse_float(length) };
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface") };
    props.bore_limits = cell("sizes", size, "bore_limits");
    props.rod_limits = cell("sizes", size, "rod_limits");
    props.accessories = screws + ", not modeled";
    props.description = description(number);
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, d_code: parameters.d_code, length_code: parameters.length_code }
}
