// PCWN, PCW and PCWJ clamp plates: MISUMI 2019 US catalog p.1721, file 2019_US_1720_002.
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
fn listed(items, wanted) {
    let found = false;
    for item in items.split("|") { if item == wanted { found = true; } }
    found
}
fn spelled(items, prefix) {
    let text = "";
    for item in items.split("|") {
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
fn decimal(text) {                      // 12 or 0.5
    let parts = text.split(".");
    if text.len() > 4 || parts.len() > 2 || !digits(parts[0], 4) { return false; }
    parts.len() == 1 || digits(parts[1], 4)
}
fn parts_of(rest) {                     // the fields after the type, or [] when they are not written as printed
    let parts = rest.split("-");
    if parts.len() != 3 || !decimal(parts[1]) { return []; }
    if !digits(parts[0], 3) || !digits(parts[2], 4) { return []; }
    parts
}
// Why the page does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, parts) {
    let page = "(2019 US catalog p.1721)";
    let name = typ;
    for part in parts { if name != typ { name += "-"; } name += part; }
    let size = parts[0];
    let length = parts[parts.len() - 1];
    let sizes = cell("types", typ, "sizes");
    if !listed(sizes, size) {
        let text = name + ": A " + size + " mm is not listed for ";
        text += typ + " " + page + "; listed: ";
        text += spelled(sizes, "");
        return text;
    }
    let thicknesses = cell("types", typ, "thicknesses");
    if !listed(thicknesses, parts[1]) {
        let text = name + ": T " + parts[1] + " mm is not listed for ";
        text += typ + " " + page + "; listed: ";
        return text + spelled(thicknesses, "");
    }
    let lengths = cell("sizes", size, "lengths");
    if listed(lengths, length) { return ""; }
    let text = name + ": L " + length + " mm is not a listed length for ";
    text += typ + size + " " + page + "; listed: ";
    text + spelled(lengths, "")
}
fn is_code(typ, rest) {
    let parts = parts_of(rest);
    if parts.len() == 0 { return false; }
    problem(typ, parts) == ""
}
fn other_type(typ, rest) {              // PCW-N50-20-100: the last letter of the type is written apart from it
    for item in cell("lists", "types", "items").split("|") {
        if item == typ || !item.starts_with(typ) { continue; }
        let tail = item.sub_string(typ.len());
        if !rest.starts_with(tail) { continue; }
        let after = rest.sub_string(tail.len());
        if after.starts_with("-") { after = after.sub_string(1); }
        if is_code(item, after) { return item + after; }
    }
    ""
}
fn trimmed(rest) {                      // without the one separator SolidCraft ignores
    if rest.len() < 2 || !rest.starts_with("-") { return rest; }
    if "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789".contains(rest.sub_string(1, 1)) { return rest.sub_string(1); }
    rest
}
fn longest_type(whole, typ) {
    let best = typ;
    for item in cell("lists", "types", "items").split("|") {
        if item.len() > best.len() && whole.starts_with(item) { best = item; }
    }
    best
}
fn suggest(read, tail) {                // not written as printed: names the real codes it may stand for; always refuses
    let other = other_type(read, tail);
    if other != "" { refuse("invalid", read + "-" + tail + ": did you mean " + other + "?"); }
    let whole = read + tail;
    let typ = longest_type(whole, read);
    let rest = trimmed(whole.sub_string(typ.len()));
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
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI clamp plates, shims and swivel pad screws ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn description(number, typ) {
    let text = "MISUMI " + number + " " + cell("types", typ, "name");
    text += ", 2019 US catalog p.1721. A and L are drawn at the middle of their printed limits. The rounds on the work face are drawn at R1, the largest printed (R1 or less); PCWJ has none.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_string().to_upper()); }
    let rest = fields.size_code.to_string() + "-";
    rest += fields.t_code.to_string() + "-";
    rest += fields.length_code.to_string();
    let parts = parts_of(rest);
    if parts.len() == 0 { suggest(typ, rest.to_upper()); }
    let wrong = problem(typ, parts);
    if wrong != "" { refuse("invalid", wrong); }
    let number = typ + rest;
    let size = parts[0];
    let length = parts[parts.len() - 1];
    let params = #{ part_type: typ, size_code: size, length_code: length, length: parse_float(length) };
    params.t_code = parts[1];
    params.thick = parse_float(parts[1]);
    params.rounded = 1;
    if typ == "PCWJ" { params.rounded = 0; }
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), description: description(number, typ) };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, t_code: parameters.t_code, length_code: parameters.length_code }
}
