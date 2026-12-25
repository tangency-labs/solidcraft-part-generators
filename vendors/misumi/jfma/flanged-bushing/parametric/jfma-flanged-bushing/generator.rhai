// JFMA and JFRA flanged oil-free bushings: MISUMI 2019 US catalog p.465, one row per flange and printed d.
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
fn digits(text) {
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, size) {
    if !digits(size) { return "`" + typ + size + "` is not a MISUMI JFMA and JFRA flanged oil-free bushings ordering code"; }
    let sizes = table("lists", "d", "items");
    if !listed(sizes, size) {
        let text = typ + size + ": d " + size;
        text += " mm is not listed (2019 US catalog p.465); listed: ";
        return text + spelled(sizes);
    }
    ""
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string().to_upper();
    let wrong = problem(typ, size);
    if wrong != "" { refuse("invalid", wrong); }
    let number = typ + size;
    let desc = "MISUMI " + number + " oil-free bushing with ";
    desc += table("types", typ, "name") + ", 2019 US catalog p.465.";
    desc += " The aluminum housing, the resin bushing and the seals are one body with one plain bore.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size };
    let material = "aluminum alloy housing, clear anodized, with a polyacetal resin bushing";
    let props = #{ part_number: number, material: material, description: desc };
    #{ configuration: table("types", typ, "shape") + "-" + size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
