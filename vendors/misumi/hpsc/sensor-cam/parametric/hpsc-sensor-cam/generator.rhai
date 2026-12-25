// MISUMI HPSC photo sensor cams: 2019 US catalog p.2168. One configuration row per form, D and P; the angle Z follows the code.
// The words and the order of every refusal are the checker's (src/catalogue.py).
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
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn listed(items, wanted) {
    let found = false;
    for item in items.split("|") { if item == wanted { found = true; } }
    found
}
fn spelled(items) {
    let text = "";
    for item in items.split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn decimal(text) {                      // 6 or 6.35
    let parts = text.split(".");
    if parts.len() == 1 { return digits(text); }
    parts.len() == 2 && digits(parts[0]) && digits(parts[1])
}
fn altered(part) { part.starts_with("SC") || part.starts_with("PC") || part.starts_with("NC") }
fn alteration(parts) {                  // SC, PC or NC after the size
    if !digits(parts[0]) { return false; }
    let found = false;
    let first = true;
    for part in parts {
        if !first && altered(part) { found = true; }
        first = false;
    }
    found
}
fn readable(parts) {                    // D-P or D-P-Z
    if parts.len() != 2 && parts.len() != 3 { return false; }
    if !digits(parts[0]) || !decimal(parts[1]) { return false; }
    parts.len() == 2 || decimal(parts[2])
}
fn angle(text) {                        // whole degrees from 10 to 350
    if !digits(text) || text.len() > 3 || text.starts_with("0") { return false; }
    let z = parse_int(text);
    z >= 10 && z <= 350
}
fn size_problem(name, parts) {
    let bores = table("sizes", parts[0], "bores");
    if bores == () {
        let text = name + ": D " + parts[0];
        return text + " is not printed; the page has 28, 32, 40, 45, 50 and 60 (2019 US catalog p.2168)";
    }
    if listed(bores, parts[1]) { return ""; }
    let text = name + ": P " + parts[1];
    text += " is not printed for D " + parts[0];
    text += "; the page has " + spelled(bores);
    text + " (2019 US catalog p.2168)"
}
fn angle_problem(typ, name, parts) {
    let wants = cell("types", typ, "form") == "sector";
    if parts.len() == 2 {
        if !wants { return ""; }
        let text = name + ": the open sector needs its angle Z, for example " + name;
        return text + "-180 (2019 US catalog p.2168)";
    }
    if !wants {
        let text = name + ": the angle Z belongs to " + cell("types", typ, "with_angle");
        return text + ", not to " + typ + " (2019 US catalog p.2168)";
    }
    if angle(parts[2]) { return ""; }
    let text = name + ": Z " + parts[2];
    text + " is not offered; whole degrees from 10 to 350 are (2019 US catalog p.2168)"
}
// Why the catalog does not offer the code, or "" when it does.
fn problem(typ, rest) {
    let name = typ + rest;
    let parts = rest.split("-");
    if alteration(parts) { return name + ": the alterations SC (slit width), PC (shaft bore) and NC (number of slits) are not made (2019 US catalog p.2168)"; }
    if !readable(parts) { return "`" + name + "` is not a MISUMI HPSC photo sensor cam ordering code"; }
    let found = size_problem(name, parts);
    if found == "" { found = angle_problem(typ, name, parts); }
    found
}
fn describe(number, typ, pair) {
    let text = "MISUMI " + number + " photo sensor cam, " + cell("types", typ, "text");
    text += ", hub " + cell("pairs", pair, "hub");
    text += ", 2019 US catalog p.2168. The shaft bore is drawn at the middle of its printed limits. Threads are cosmetic on an approximate tap drill, which is not printed.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.rest.to_string().to_upper();
    let wrong = problem(typ, rest);
    if wrong != "" { refuse("invalid", wrong); }
    let parts = rest.split("-");
    let pair = parts[0] + "-" + parts[1];
    let number = typ + rest;
    let params = #{ part_type: typ, rest: rest };
    if parts.len() == 3 { params.sector_z = parse_int(parts[2]); }
    let props = #{ part_number: number, material: "6063 aluminum alloy", surface: cell("types", typ, "finish") };
    props.set_screw_threads = cell("pairs", pair, "thread");
    props.description = describe(number, typ, pair);
    let row = cell("types", typ, "form") + "-" + pair;
    #{ configuration: row, parameters: params, properties: props }
}
fn fields(configuration, parameters) { #{ part_type: parameters.part_type, rest: parameters.rest } }
