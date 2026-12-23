// MISUMI D cut compact split collars: MISUMI 2019 US catalog p.360. One row per printed D; B follows D.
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
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, size, width) {
    let page = "(2019 US catalog p.360)";
    let name = typ + size + "-" + width;
    let listed = table("sizes", size, "B");
    if listed == () {
        let text = name + ": D " + size + " mm is not listed ";
        text += page + "; listed: ";
        return text + spelled(cell("lists", "d", "items"));
    }
    if width != listed.to_string() {
        let text = name + ": B " + width + " mm is not listed for D ";
        text += size + " " + page;
        return text + "; listed: " + listed.to_string();
    }
    ""
}
fn is_code(typ, rest) {                 // rest: <D>-<B>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 2 || !digits(parts[0]) || !digits(parts[1]) { return false; }
    problem(typ, parts[0], parts[1]) == ""
}
fn suggest(typ, rest) {                 // B or the hyphen is missing: names the real code; always refuses
    if table("sizes", rest, "B") != () {
        let full = typ + rest + "-" + cell("sizes", rest, "B");
        refuse("invalid", typ + rest + ": did you mean " + full + "?");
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
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI D cut compact shaft collars ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    if fields.joined != () { suggest(typ, fields.joined.to_string().to_upper()); }
    let size = fields.size_code.to_string();
    let width = fields.width_code.to_string();
    if !digits(size) || !digits(width) {
        let rest = size + "-" + width;
        suggest(typ, rest.to_upper());
    }
    let wrong = problem(typ, size, width);
    if wrong != "" { refuse("invalid", wrong); }
    let number = typ + size + "-" + width;
    let desc = "MISUMI " + number + " D cut compact shaft collar, 2019 US catalog p.360";
    desc += ". The D cut is the flat on the outside. The bore is the middle of D +0.01 to +0.05; threads are cosmetic on a tap drill bore; the clamp screws are not included.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size };
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let size = parameters.size_code.to_string();
    #{ part_type: parameters.part_type, size_code: size, width_code: cell("sizes", size, "B") }
}
