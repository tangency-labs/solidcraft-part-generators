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
    "`" + name + "` is not a MISUMI HFDANK ordering code, written like HFDANK6 or HFDANK6-SET (2019 US catalog p.2931)"
}
fn glued(rest) {                        // HFDANK6SET: the hyphen is missing
    for size in table("lists", "sizes", "items").to_string().split("|") {
        let found = glued_set(rest, size);
        if found != "" { return found; }
    }
    ""
}
fn glued_set(rest, size) {
    for alt in ["SET", "SST"] {
        let written = size + alt;
        if rest == written { return hyphened(size, alt); }
    }
    ""
}
fn hyphened(size, alt) {
    let code = "HFDANK" + size;
    code += "-" + alt;
    "did you mean " + code + "?"
}
fn unmodeled(typ, name) {
    let text = name + ": " + typ + " is not modeled: ";
    text += table("types", typ, "reason").to_string();
    text + " (2019 US catalog p.2931)"
}
fn problem(size, alt, name) {
    if !listed(table("lists", "sizes", "items"), size) {
        let text = name + ": No. " + size;
        text += " is not listed for HFDANK (2019 US catalog p.2931); listed: ";
        return text + spelled(table("lists", "sizes", "items"));
    }
    if alt == "" || alt == "SET" || alt == "SST" { return ""; }
    let text = name + ": alteration " + alt;
    text + " is not printed for HFDANK (2019 US catalog p.2931); printed: SET, SST"
}
fn reading(rest, name) {                // [size, alteration]
    let parts = [];
    for piece in rest.split("-") { parts.push(piece); }
    let alt = "";
    if parts.len() == 2 { alt = parts[1]; }
    let form = parts.len() <= 2 && digits(parts[0], 2);
    if form && parts.len() == 2 { form = letters(alt); }
    if form { return [parts[0], alt]; }
    let hint = glued(rest);
    if hint != "" { refuse("invalid", name + ": " + hint); }
    refuse("invalid", malformed(name));
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.rest.to_string().to_upper();
    let name = typ + rest;
    if name.starts_with("HFSANKW") { refuse("invalid", unmodeled("HFSANKW", name)); }
    if name.starts_with("HFSANK") { refuse("invalid", unmodeled("HFSANK", name)); }
    let parts = reading(rest, name);
    let wrong = problem(parts[0], parts[1], name);
    if wrong != "" { refuse("invalid", wrong); }
    let written = parts[1];
    if written == "" { written = "NONE"; }
    let params = #{ size_code: parts[0], alt_code: written };
    #{ configuration: parts[0], parameters: params, properties: props(parts[0], parts[1], name) }
}
fn set_words(alt) {
    if alt == "SET" { return "screw and nut set included (not modeled)"; }
    if alt == "SST" { return "stainless steel screw and nut set included (not modeled)"; }
    "screws and nuts not included"
}
fn words(name) {
    let text = "MISUMI " + name + " " + table("types", "HFDANK", "name").to_string();
    text += ", 2019 US catalog p.2931. Height, depth, widths, holes and slot are printed values; the slope, the back curve and the edge breaks are scaled from the drawing or left out.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn props(size, alt, name) {
    let out = #{ part_number: name, extrusion: table("sizes", size, "extrusion") };
    out.mounting_screws = "3 x " + table("sizes", size, "screw").to_string();
    out.screw_set = set_words(alt);
    out.mass = table("sizes", size, "mass_g").to_string() + " g (printed)";
    out.description = words(name);
    out
}
fn fields(configuration, parameters) {
    let rest = parameters.size_code;
    if parameters.alt_code != "NONE" { rest += "-" + parameters.alt_code; }
    #{ part_type: "HFDANK", rest: rest }
}
