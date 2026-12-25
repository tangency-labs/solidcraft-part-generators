// LBS and LBSA spacers for linear bushings: MISUMI 2019 US catalog p.384, one row per No., without and with the MC oil groove.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    // Numeric table cells already carry a number; preserve its runtime type.
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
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
fn page_note() { "(2019 US catalog p.384)" }
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn shaped(number, length) {             // the template also takes letters in a text field, so the shape is checked here
    if !digits(number) || length == "" || length.starts_with(".") { return false; }
    for c in length.split("") { if c != "" && !("0123456789.".contains(c)) { return false; } }
    true
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, number, length, alt) {
    let name = typ + number + "-" + length;
    if alt != "" { name += "-" + alt; }
    let numbers = table("lists", "number", "items");
    if !listed(numbers, number) {
        let text = name + ": No. " + number;
        text += " is not listed " + page_note();
        return text + "; listed: " + spelled(numbers);
    }
    if !digits(length) || length.starts_with("0") {
        let text = name + ": L " + length;
        return text + " is not a whole number of millimeters " + page_note();
    }
    let value = parse_float(length);
    if value < tnum("sizes", number, "l_min") || value > tnum("sizes", number, "l_max") {
        let text = name + ": L " + length + " mm is outside the printed range ";
        text += table("sizes", number, "l_min").to_string() + " to ";
        text += table("sizes", number, "l_max").to_string() + " mm ";
        return text + page_note();
    }
    if alt != "" && alt != "MC" {
        let text = name + ": alteration " + alt;
        return text + " is not printed; the only one is MC, the oil groove " + page_note();
    }
    ""
}
fn is_code(typ, rest) {                 // rest: <No.>-<L> or <No.>-<L>-<alteration>, exactly as printed
    let parts = rest.split("-");
    if parts.len() < 2 || parts.len() > 3 { return false; }
    let alt = "";
    if parts.len() == 3 { alt = parts[2]; if alt == "" { return false; } }
    if !shaped(parts[0], parts[1]) { return false; }
    problem(typ, parts[0], parts[1], alt) == ""
}
fn unread(whole) {
    refuse("invalid", "`" + whole + "` is not a MISUMI LBS and LBSA linear bushing spacers ordering code");
}
fn suggest(typ, rest) {                 // names every real code with one more hyphen; always refuses
    if typ == "LBS" && rest.starts_with("A") {      // LBS-A12-55: the A belongs to the type
        let tail = rest.sub_string(1);
        let whole = "LBS-" + rest;
        if !is_code("LBSA", tail) { unread(whole); }
        whole += ": did you mean LBSA" + tail;
        refuse("invalid", whole + "?");
    }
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
    if last == "" { unread(typ + rest); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let number = fields.number.to_string();
    let length = fields.length_code.to_string();
    let alt = "";
    if fields.alt != () { alt = fields.alt.to_upper(); }
    if !shaped(number, length) {
        let rest = number + "-" + length;
        if alt != "" { rest += "-" + alt; }
        suggest(typ, rest);
    }
    let wrong = problem(typ, number, length, alt);
    if wrong != "" { refuse("invalid", wrong); }

    let row = number;
    let shown_alt = "NONE";
    let groove = "";
    if alt != "" {
        row += "-" + alt;
        shown_alt = alt;
        groove = " MC: an oil groove around the middle of the outside with two holes to the bore.";
    }
    let code = typ + number + "-" + length;
    if alt != "" { code += "-" + alt; }
    let desc = "MISUMI " + code + " spacer for linear bushings, 2019 US catalog p.384.";
    desc += groove;
    desc += " L and the outside diameter are drawn at the middle of their printed limits, 0.15 and 0.2 mm below nominal; the bore at its nominal diameter.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, number: number, length_code: length, alt_code: shown_alt, length: parse_float(length) };
    let props = #{ part_number: code, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let alt = ();
    if parameters.alt_code != "NONE" { alt = parameters.alt_code; }
    #{ part_type: parameters.part_type, number: parameters.number, length_code: parameters.length_code, alt: alt }
}
