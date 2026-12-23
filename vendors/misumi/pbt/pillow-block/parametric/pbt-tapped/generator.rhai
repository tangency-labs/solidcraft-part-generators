// MISUMI PDB cast iron pillow blocks with tapped base holes: MISUMI 2019 US catalog p.1051, one row per printed type and D.
fn cell(tbl, row, col) {
    let v = table(tbl, row, col);
    if v == () { refuse("invalid", "a table value the reader needs is missing: " + tbl + " " + row + " " + col); }
    if v.to_string() == "" { refuse("invalid", tbl + " " + row + " has no value " + col); }
    v.to_string()
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn leading(text) {                      // the digits the text starts with
    let found = "";
    for c in text.split("") {
        if c == "" { continue; }
        if !("0123456789".contains(c)) { break; }
        found += c;
    }
    found
}
fn number_like(text) {                  // 22, 022 or 22.5
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) { return false; }
    parts.len() == 1 || digits(parts[1])
}
fn listed(items, wanted) {
    for item in items.split("|") { if item == wanted { return true; } }
    false
}
fn spelled(items) {
    let text = "";
    for item in items.split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn other_code(items, wanted) {          // "8:HBR8|30:HBRS30": the type that has the D this one lacks
    for item in items.split("|") {
        let pair = item.split(":");
        if pair.len() == 2 && pair[0] == wanted { return pair[1]; }
    }
    ""
}
fn near(typ, items, value) {            // the listed code or codes next to a size that is not listed
    let low = "";
    let high = "";
    for item in items.split("|") {
        let size = parse_float(item);
        if size <= value { low = item; }
        if size >= value && high == "" { high = item; }
    }
    if low == "" { return typ + high; }
    if high == "" || high == low { return typ + low; }
    typ + low + " or " + typ + high
}
// Refuses what the catalog does not offer. The checker gives the same words (src/catalogue.py).
fn refuse_size(typ, d) {
    let items = cell("types", typ, "d_list");
    if listed(items, d) { return; }
    let page = "(2019 US catalog p." + cell("types", typ, "page") + ")";
    let name = typ + d;
    let other = other_code(cell("types", typ, "elsewhere"), d);
    if other != "" {
        let text = name + ": D " + d + " is not printed for " + typ;
        refuse("invalid", text + " " + page + "; did you mean " + other + "?");
    }
    if number_like(d) {
        let text = name + ": D " + d + " is not a listed size of " + typ;
        text += " " + page + "; listed: " + spelled(items);
        let size = parse_float(d);
        let hint = near(typ, items, size);
        text += "; did you mean " + hint;
        refuse("invalid", text + "?");
    }
    let start = leading(d);
    if listed(items, start) {
        let text = name + ": no alteration or suffix is printed for ";
        text += typ + " " + page;
        refuse("invalid", text + "; did you mean " + typ + start + "?");
    }
    refuse("invalid", "`" + name + "` is not a MISUMI pillow block or diamond flange unit ordering code");
}
fn describe(typ, key, jis) {
    let desc = "MISUMI " + key + " cast iron pillow block with tapped base holes, 2019 US catalog p." + cell("types", typ, "page");
    if jis != "-" { desc += ", JIS " + jis; }
    desc += ". The cast contour, the bearing sections and the set screw placement are approximate.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let d = fields.d_code.to_string().to_upper();
    refuse_size(typ, d);
    let key = typ + d;
    let jis = cell("parts", key, "jis");
    let screw = cell("parts", key, "screws") + " x " + cell("parts", key, "m1");
    let params = #{ part_type: typ, d_code: d };
    let props = #{ part_number: key, jis_number: jis, set_screw: screw, material: cell("types", typ, "material"), description: describe(typ, key, jis) };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, d_code: parameters.d_code }
}
