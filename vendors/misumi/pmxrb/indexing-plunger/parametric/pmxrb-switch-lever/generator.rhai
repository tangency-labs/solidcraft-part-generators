// MISUMI PMXSR and PXSR indexing plungers with switch lever: MISUMI 2019 US catalog p.1771. The messages are the checker's (src/catalogue.py).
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
fn strange(name) { refuse("invalid", "`" + name + "` is not a MISUMI PMXSR and PXSR indexing plungers with switch lever ordering code"); }
fn props(typ, name, size, page, what) {
    let desc = "MISUMI " + name + " " + what;
    desc += ", 2019 US catalog p." + page + ". ";
    desc += "Pin drawn fully out. Spring load " + table("sizes", size, "load_min").to_string();
    desc += " to " + table("sizes", size, "load_max").to_string() + " N. ";
    desc += "Neck, stem, fork and threaded length are scaled from the drawing (approximate). https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    #{ part_number: name, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc }
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size.to_string();
    let name = typ + size;
    if !digits(size) { strange(name.to_upper()); }
    let items = table("lists", "sizes", "items");
    if !listed(items, size) {
        let text = name + ": M" + size + " is not offered for ";
        text += typ + " (2019 US catalog p.1771); offered: ";
        refuse("invalid", text + spelled(items, "M", ", "));
    }
    let row = size;
    if table("types", typ, "thread") == "fine" { row = "F" + size; } else { row = "C" + size; }
    #{ configuration: row, parameters: #{ part_type: typ }, properties: props(typ, name, size, "1771", "indexing plunger with switch lever") }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size: configuration.sub_string(1) }
}
