// Soft tip hex socket set screws: MISUMI 2019 US catalog p.2410, one row per thread size M; L leaves out the soft tip S.
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () || value.to_string() == "" {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn spelled(items, prefix) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += prefix + item;
    }
    text
}
fn digits(text, longest) {
    if text == "" || text.len() > longest { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn lengths(typ, size) {                 // every L the page offers this type, as "a|b|c"
    let items = cell("set", "M" + size, "lengths");
    if table("types", typ, "paren").to_string() != "yes" { return items; }
    let more = table("set", "M" + size, "paren_lengths");
    if more == () { return items; }
    items + "|" + more.to_string()
}
fn parenthesized(size, length) {
    let more = table("set", "M" + size, "paren_lengths");
    if more == () { return false; }
    listed(more, length)
}
// Why the page does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, size, length) {
    let page = "(2019 US catalog p.2410)";
    let name = typ + size + "-" + length;
    let sizes = cell("types", typ, "sizes");
    if !listed(sizes, size) {
        let text = name + ": " + typ + " is not offered in M" + size + " ";
        return text + page + "; offered: " + spelled(sizes, "M");
    }
    let items = lengths(typ, size);
    if listed(items, length) { return ""; }
    if parenthesized(size, length) {
        let text = name + ": L " + length + " mm is printed in parentheses, ";
        text += "for SBPP and SBCP only " + page + "; ";
        let all = items.split("|");
        return text + typ + size + " lists up to " + all[all.len() - 1] + " mm";
    }
    let text = name + ": L " + length + " mm is not a listed length for ";
    text += typ + size + " " + page + "; listed: ";
    text + spelled(items, "")
}
fn is_code(typ, rest) {                 // rest: <M>-<L>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 2 || !digits(parts[0], 2) || !digits(parts[1], 3) { return false; }
    problem(typ, parts[0], parts[1]) == ""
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
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI soft tip set screws and crush pads ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn unread(text) {
    refuse("invalid", "`" + text + "` is not a MISUMI soft tip set screws and crush pads ordering code");
}
fn split_type(typ, size, length) {      // the S of a stainless type was read as M; always refuses
    if size == "S" && !typ.ends_with("S") { suggest(typ + "S", length); }
    unread(typ + size + "-" + length);
}
fn joined_code(typ, text) {             // no hyphen between M and L; always refuses
    if !text.starts_with("S") { suggest(typ, text); }
    let rest = text.sub_string(1);
    if rest.starts_with("-") { rest = rest.sub_string(1); }
    if !typ.ends_with("S") && digits(rest, 5) { suggest(typ + "S", rest); }
    unread(typ + text);
}
fn description(number, typ) {
    let text = "MISUMI " + number + " " + cell("types", typ, "name");
    text += ", 2019 US catalog p.2410. Pad: " + cell("types", typ, "pad");
    text += ". L leaves out the tip; the thread is a plain cylinder at M, pitch not printed; the pad is one body with the screw.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { joined_code(typ, fields.joined.to_string().to_upper()); }
    let size = fields.size_code.to_string();
    let length = fields.length_code.to_string();
    if size.to_upper().starts_with("S") { split_type(typ, size.to_upper(), length); }
    if !digits(size, 2) || !digits(length, 3) { suggest(typ, size + "-" + length); }
    let wrong = problem(typ, size, length);
    if wrong != "" { refuse("invalid", wrong); }
    let number = typ + size + "-" + length;
    let params = #{ part_type: typ, size_code: size, length_code: length, length: parse_float(length) };
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), pad_material: cell("types", typ, "pad"), description: description(number, typ) };
    #{ configuration: "M" + size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length_code: parameters.length_code }
}
