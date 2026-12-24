// MISUMI PXT indexing plungers with tapped nose: MISUMI 2019 US catalog p.1765. The messages are the checker's (src/catalogue.py).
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
fn strange(name) { refuse("invalid", "`" + name + "` is not a MISUMI PXT indexing plungers with tapped nose ordering code"); }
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
    let what = "indexing plunger with tapped nose";
    if table("types", typ, "rest") == 1 { what += ", rest position type"; } else { what += ", return type"; }
    if table("types", typ, "nut") == 1 { what += ", with lock nut"; }
    let desc = "MISUMI " + name + " " + what;
    desc += ", 2019 US catalog p.1765. Pin drawn fully out. Spring load " + loads(typ, key) + " N. ";
    desc += "Knob rim and stem, neck and the depth of the tapped nose are scaled from the drawing (approximate). ";
    desc += "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    desc
}
fn props(typ, name, key) {
    let desc = describe(typ, name, key);
    #{ part_number: name, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc }
}
fn wrong_size(name, typ, size, sizes) {
    let text = name + ": M" + size + " is not offered for ";
    text += typ + " (2019 US catalog p.1765); offered: ";
    text += spelled(sizes, "M", ", ");
    refuse("invalid", text);
}
fn missing(typ, joined) {                   // no hyphen, so no stroke: names the codes it can stand for
    let name = typ + joined;
    let sizes = table("lists", "sizes", "items");
    if !digits(joined) { strange(name); }
    if listed(sizes, joined) {
        let text = name + ": the stroke S is missing (2019 US catalog p.1765); did you mean ";
        text += spelled(table("strokes", joined, "items"), name + "-", " or ") + "?";
        refuse("invalid", text);
    }
    for m in sizes.split("|") {
        if !joined.starts_with(m) { continue; }
        let stroke = joined.sub_string(m.len());
        if !listed(table("strokes", m, "items"), stroke) { continue; }
        let text = name + ": did you mean " + typ;
        refuse("invalid", text + m + "-" + stroke + "?");
    }
    strange(name);
}
fn wrong_stroke(name, typ, size, stroke, sizes) {
    let text = name + ": S " + stroke + " is not offered for ";
    text += typ + size + " (2019 US catalog p.1765); offered: ";
    text += spelled(table("strokes", size, "items"), "", ", ");
    for m in sizes.split("|") {
        if !listed(table("strokes", m, "items"), stroke) { continue; }
        text += "; did you mean " + typ + m;
        text += "-" + stroke + "?";
        break;
    }
    refuse("invalid", text);
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { missing(typ, fields.joined.to_string()); }
    let size = fields.size.to_string();
    let stroke = fields.stroke.to_string();
    let key = size + "-" + stroke;
    let name = typ + key;
    if !digits(size) || !digits(stroke) { strange(name); }
    let sizes = table("lists", "sizes", "items");
    if !listed(sizes, size) { wrong_size(name, typ, size, sizes); }
    if !listed(table("strokes", size, "items"), stroke) { wrong_stroke(name, typ, size, stroke, sizes); }
    let row = key + suffix(typ);
    #{ configuration: row, parameters: #{ part_type: typ }, properties: props(typ, name, key) }
}

fn fields(configuration, parameters) {
    let parts = configuration.split("-");
    #{ part_type: parameters.part_type, size: parts[0], stroke: parts[1] }
}
