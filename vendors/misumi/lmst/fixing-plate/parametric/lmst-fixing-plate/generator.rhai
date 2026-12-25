// LMST fixing plates for linear bushings: MISUMI 2019 US catalog p.384, one row per printed dr.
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
fn problem(size) {
    if !digits(size) { return "`LMST" + size + "` is not a MISUMI LMST linear bushing fixing plate ordering code"; }
    let sizes = table("lists", "size", "items");
    if !listed(sizes, size) {
        let text = "LMST" + size + ": dr " + size;
        text += " is not listed (2019 US catalog p.384); listed: ";
        return text + spelled(sizes);
    }
    ""
}
fn resolve(fields) {
    let size = fields.size_code.to_string().to_upper();
    let wrong = problem(size);
    if wrong != "" { refuse("invalid", wrong); }
    let desc = "MISUMI LMST" + size + " fixing plate for linear bushings, 2019 US catalog p.384.";
    desc += " The X axis is the axis of the bushing; the arc goes into the retaining ring groove of the bushing.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ size_code: size };
    let props = #{ part_number: "LMST" + size, material: "304 stainless steel", description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: "LMST", size_code: parameters.size_code }
}
