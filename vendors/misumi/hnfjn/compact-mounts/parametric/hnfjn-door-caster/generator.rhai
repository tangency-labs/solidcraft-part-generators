// MISUMI compact mounts: MISUMI 2019 US catalog pp.2930-2931. The checker gives the same words (src/catalogue.py).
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
fn digits(text, most) {
    if text == "" || text.len() > most { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn letters(text) {
    if text.len() < 2 || text.len() > 4 { return false; }
    for c in text.split("") { if c != "" && !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(c)) { return false; } }
    true
}
fn malformed(name) {
    "`" + name + "` is not a MISUMI SQCM ordering code, written like SQCM6 (2019 US catalog p.2930)"
}
fn problem(size, alt, name) {
    if !listed(table("lists", "sizes", "items"), size) {
        let text = name + ": No. " + size;
        text += " is not listed for SQCM (2019 US catalog p.2930); listed: ";
        return text + spelled(table("lists", "sizes", "items"));
    }
    if alt == "" { return ""; }
    let text = name + ": no alteration is printed for SQCM; SET and SST are printed for the anchors only ";
    text += "(2019 US catalog p.2931); did you mean SQCM";
    text + size + "?"
}
fn resolve(fields) {
    let rest = fields.rest.to_string().to_upper();
    let name = "SQCM" + rest;
    let parts = [];
    for piece in rest.split("-") { parts.push(piece); }
    let alt = "";
    if parts.len() == 2 { alt = parts[1]; }
    if parts.len() > 2 || !digits(parts[0], 2) { refuse("invalid", malformed(name)); }
    if parts.len() == 2 && !letters(alt) { refuse("invalid", malformed(name)); }
    let wrong = problem(parts[0], alt, name);
    if wrong != "" { refuse("invalid", wrong); }
    let params = #{ size_code: parts[0] };
    #{ configuration: parts[0], parameters: params, properties: props(parts[0], name) }
}
fn words(name) {
    let text = "MISUMI " + name + " " + table("types", "SQCM", "name").to_string();
    text += ", 2019 US catalog p.2930. Plate, holes, wheel diameter and caster height are printed values; the swivel caster is appearance, approximate. The thread is cosmetic; screws and nuts are not modeled.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn props(size, name) {
    let out = #{ part_number: name, material: table("types", "SQCM", "material"), surface: table("types", "SQCM", "surface") };
    out.extrusion = table("sizes", size, "extrusion");
    out.mounting_screws = "2 x " + table("sizes", size, "screw").to_string() + " with 2 x " + table("sizes", size, "nut").to_string();
    out.allowable_load = table("sizes", size, "load_n").to_string() + " N (printed)";
    out.mass = table("sizes", size, "mass_g").to_string() + " g (printed)";
    out.description = words(name);
    out
}
fn fields(configuration, parameters) {
    #{ rest: parameters.size_code }
}
