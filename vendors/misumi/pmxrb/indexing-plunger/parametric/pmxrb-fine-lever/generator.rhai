// MISUMI PXVB and SPXVB indexing plungers with lever, fine thread: MISUMI 2019 US catalog p.1770. The messages are the checker's (src/catalogue.py).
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
fn digits(text) {                          // a text field also takes letters, so the shape is checked here
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn strange(name) { refuse("invalid", "`" + name + "` is not a MISUMI PXVB and SPXVB indexing plungers with lever, fine thread ordering code"); }
fn props(typ, name, size, page, what) {
    let desc = "MISUMI " + name + " " + what;
    desc += ", 2019 US catalog p." + page + ". ";
    desc += "Pin drawn fully out. Spring load " + table("sizes", size, "load_min").to_string();
    desc += " to " + table("sizes", size, "load_max").to_string() + " N. ";
    desc += "The lever width is not printed and is chosen (approximate); the lever is a plain bar. The position of a lock nut is free. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    #{ part_number: name, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc }
}
fn missing(typ, joined) {                   // no hyphen, so no pin diameter: names the codes it can stand for
    let where_ = " (2019 US catalog p.1770)";
    let name = typ + joined;
    if !digits(joined) { strange(name.to_upper()); }
    let sizes = table("lists", "sizes", "items");
    if listed(sizes, joined) {
        let text = name + ": the pin diameter B is missing";
        text += where_ + "; did you mean ";
        refuse("invalid", text + spelled(table("sizes", joined, "pins"), name + "-", " or ") + "?");
    }
    for m in sizes.split("|") {
        if !joined.starts_with(m) { continue; }
        let pin = joined.sub_string(m.len());
        if !listed(table("sizes", m, "pins"), pin) { continue; }
        let text = name + ": did you mean " + typ;
        refuse("invalid", text + m + "-" + pin + "?");
    }
    strange(name);
}
fn wrong_size(typ, size, pin, sizes) {
    let text = typ + size + "-" + pin;
    text += ": M" + size + " is not offered for ";
    text += typ + " (2019 US catalog p.1770); offered: ";
    text += spelled(sizes, "M", ", ");
    if listed(sizes, pin) && listed(table("sizes", pin, "pins"), size) {
        text += "; did you mean " + typ + pin;
        text += "-" + size + "?";
    }
    refuse("invalid", text);
}
fn wrong_pin(typ, size, pin, sizes) {
    let text = typ + size + "-" + pin;
    text += ": B " + pin + " is not offered for ";
    text += typ + size + " (2019 US catalog p.1770); offered: ";
    text += spelled(table("sizes", size, "pins"), "", ", ");
    for m in sizes.split("|") {
        if !listed(table("sizes", m, "pins"), pin) { continue; }
        text += "; did you mean " + typ + m;
        text += "-" + pin + "?";
        break;
    }
    refuse("invalid", text);
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { missing(typ, fields.joined.to_string()); }
    let size = fields.size.to_string();
    let pin = fields.pin.to_string();
    let name = typ + size + "-" + pin;
    if !digits(size) || !digits(pin) { strange(name.to_upper()); }
    let sizes = table("lists", "sizes", "items");
    if !listed(sizes, size) { wrong_size(typ, size, pin, sizes); }
    if !listed(table("sizes", size, "pins"), pin) { wrong_pin(typ, size, pin, sizes); }
    let row = size + "-" + pin;
    let what = "indexing plunger with lever, fine thread, without lock nut";
    if table("types", typ, "nut") == 1 {
        row += "-K";
        what = "indexing plunger with lever, fine thread, with lock nut";
    }
    #{ configuration: row, parameters: #{ part_type: typ }, properties: props(typ, name, size, "1770", what) }
}

fn fields(configuration, parameters) {
    let parts = configuration.split("-");
    #{ part_type: parameters.part_type, size: parts[0], pin: parts[1] }
}
