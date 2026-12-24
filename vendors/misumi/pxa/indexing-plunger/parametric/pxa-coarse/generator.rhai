// MISUMI PMXA, PMXK, PMXYA and PMXYK indexing plungers, coarse thread: MISUMI 2019 US catalog p.1764. The messages are the checker's (src/catalogue.py).
fn listed(items, wanted) {
    for item in items.to_string().split("|") { if item == wanted { return true; } }
    false
}
fn spelled(items, mark, last) {            // "M10, M12", or "a, b or c" with last = " or "
    let parts = items.to_string().split("|");
    let text = "";
    let i = 0;
    for item in parts {
        i += 1;
        if i > 1 { if i == parts.len() { text += last; } else { text += ", "; } }
        text += mark + item;
    }
    text
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn strange(name) { refuse("invalid", "`" + name + "` is not a MISUMI PMXA, PMXK, PMXYA and PMXYK indexing plungers, coarse thread ordering code"); }
fn suffix(typ) {
    let end = "";
    if table("types", typ, "rest") == 1 { end += "-Y"; }
    if table("types", typ, "nut") == 1 { end += "-K"; }
    end
}
fn loads(typ, key) {
    let column = table("types", typ, "loads").to_string();
    let text = table("sizes", key, column + "_min").to_string() + " to ";
    text += table("sizes", key, column + "_max").to_string();
    text
}
fn describe(typ, name, key) {
    let what = "indexing plunger, coarse thread";
    if table("types", typ, "rest") == 1 { what += ", rest position type"; } else { what += ", return type"; }
    if table("types", typ, "nut") == 1 { what += ", with lock nut"; }
    let desc = "MISUMI " + name + " " + what;
    desc += ", 2019 US catalog p.1764. Pin drawn fully out. Spring load " + loads(typ, key) + " N. ";
    desc += "S is the minimum stroke. Knob rim and stem are scaled from the drawing (approximate). ";
    desc += "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    desc
}
fn props(typ, name, key) {
    let desc = describe(typ, name, key);
    #{ part_number: name, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc }
}
fn wrong_size(name, typ, size, sizes) {
    let text = name + ": " + size + " is not offered for ";
    text += typ + " (2019 US catalog p.1764); offered: ";
    text += spelled(sizes, "", ", ");
    if listed(sizes, size + "M") { text += "; did you mean " + name + "M?"; }
    refuse("invalid", text);
}
fn shaped(text) {                          // digits, and at most one M at the end
    let body = text;
    if text.ends_with("M") { body = text.sub_string(0, text.len() - 1); }
    digits(body)
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size.to_string().to_upper();
    let name = typ + size;
    if !shaped(size) { strange(name); }
    let sizes = table("lists", "sizes", "items");
    if !listed(sizes, size) { wrong_size(name, typ, size, sizes); }
    let row = size + suffix(typ);
    #{ configuration: row, parameters: #{ part_type: typ }, properties: props(typ, name, size) }
}

fn fields(configuration, parameters) {
    let parts = configuration.split("-");
    #{ part_type: parameters.part_type, size: parts[0] }
}
