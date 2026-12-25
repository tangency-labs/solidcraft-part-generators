// JZW oil-free resin washers: MISUMI 2019 US catalog p.465, one row per printed No.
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
    if !digits(size) { return "`JZW" + size + "` is not a MISUMI JZW oil-free resin washer ordering code"; }
    let sizes = table("lists", "size", "items");
    if !listed(sizes, size) {
        let text = "JZW" + size + ": No. " + size;
        text += " is not listed (2019 US catalog p.465); listed: ";
        return text + spelled(sizes);
    }
    ""
}
fn resolve(fields) {
    let size = fields.size_code.to_string().to_upper();
    let wrong = problem(size);
    if wrong != "" { refuse("invalid", wrong); }
    let desc = "MISUMI JZW" + size + " oil-free resin washer, 2019 US catalog p.465.";
    desc += " The gate cut on the outside, 0.5 mm or less, is left out.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ size_code: size };
    let props = #{ part_number: "JZW" + size, material: "polyacetal resin with lubricant and special filler", description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: "JZW", size_code: parameters.size_code }
}
