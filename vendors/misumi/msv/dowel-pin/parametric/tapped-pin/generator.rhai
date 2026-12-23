// MISUMI MST, MSTM and MSTMS dowel pins, one end tapped, both ends chamfered: MISUMI 2019 US catalog p.2450 (MSV, MSTP) and p.2451 (MST, THS, MTT). One row per printed type and D.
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
fn shaped(text, allowed) {
    if text == "" || text.starts_with(".") { return false; }
    for c in text.split("") { if c != "" && !(allowed.contains(c)) { return false; } }
    true
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, size, length) {
    let page = "(2019 US catalog p." + cell("types", typ, "page") + ")";
    let key = typ + size;
    let name = key + "-" + length;
    let lengths = table("sizes", key, "lengths");
    if lengths == () {
        let text = name + ": D " + size + " mm is not listed for " + typ;
        text += " " + page + "; listed: ";
        return text + spelled(cell("lists", typ, "items"));
    }
    let reason = table("unclear", key + "-" + length, "reason");
    if reason != () {
        let text = name + " is left out: " + reason.to_string();
        return text + " " + page;
    }
    if !listed(lengths, length) {
        let text = name + ": L " + length + " mm is not listed for ";
        text += typ + " D " + size + " " + page;
        return text + "; listed: " + spelled(lengths);
    }
    ""
}
fn is_code(typ, rest) {                 // rest: <D>-<L>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 2 { return false; }
    if !shaped(parts[0], "0123456789.") || !shaped(parts[1], "0123456789") { return false; }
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
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI dowel pins ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    if fields.joined != () { suggest(typ, fields.joined.to_string().to_upper()); }
    let size = fields.size_code.to_string();
    let length = fields.length_code.to_string();
    if !shaped(size, "0123456789.") || !shaped(length, "0123456789") {
        let rest = size + "-" + length;
        suggest(typ, rest.to_upper());
    }
    let wrong = problem(typ, size, length);
    if wrong != "" { refuse("invalid", wrong); }
    let key = typ + size;
    let number = key + "-" + length;
    let row = key;
    if length == "10" && table("l10", key, "l") != () { row += "-L10"; }
    let tolerance = cell("sizes", key, "tolerance");
    let desc = "MISUMI " + number + " dowel pin, 2019 US catalog p." + cell("types", typ, "page");
    desc += ". The thread is cosmetic on a tap drill bore of depth l; the air vent is 0.15 mm deep; the slope of the l2 chamfer is scaled from the drawing.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size, length: parse_float(length) };
    let props = #{ part_number: number, material: cell("types", typ, "material"), hardness: cell("types", typ, "hardness"), d_tolerance: tolerance, thread_size: cell("sizes", key, "thread"), description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let length = parameters.length.to_string();
    if length.ends_with(".0") { length = length.sub_string(0, length.len() - 2); }
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length_code: length }
}
