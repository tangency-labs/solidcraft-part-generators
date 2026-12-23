// MISUMI ball plungers with a hex socket (stainless, roller, fine thread, short): 2019 US catalog pp.1748-1749. The checker gives the same words (src/catalogue.py).
fn has(items, wanted) {
    for item in items.split("|") {
        if item == wanted { return true; }
    }
    false
}
fn digits(text) {                       // a text field also takes letters: BSMN6 must not read as BSM and N6
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn listed(items) {
    let text = "";
    for item in items.split("|") {
        if text != "" { text += ", "; }
        text += "M" + item;
    }
    text
}
fn bare(size) {                         // the size without leading zeros
    let out = size;
    while out.len() > 1 && out.starts_with("0") { out = out.sub_string(1); }
    out
}
fn nearest(items, size) {               // the printed size at most 2 mm away, the smaller of two; "" when there is none
    let wanted = size.parse_int();
    let best = "";
    let gap = 3;
    for item in items.split("|") {
        let away = (item.parse_int() - wanted).abs();
        if away < gap { best = item; gap = away; }
    }
    best
}
// Why the page does not offer the code; always refuses.
fn refuse_size(typ, size, items) {
    let number = typ + size;
    let page = "(2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    let text = number + ": M" + size + " is not offered for " + typ + " " + page;
    let reason = table("refused", number, "reason");
    if reason != () { text += ": " + reason.to_string(); }
    text += "; offered: " + listed(items);
    let near = nearest(items, size);
    if near != "" { near = typ + near; }
    if reason != () { near = table("refused", number, "instead").to_string(); }
    if near != "" { text += "; did you mean " + near + "?"; }
    refuse("invalid", text);
}
fn description(typ, number) {
    let text = "MISUMI " + number + " " + table("types", typ, "name").to_string();
    text += ", 2019 US catalog p." + table("types", typ, "page").to_string();
    text += ". " + table("types", typ, "drawn").to_string();
    text += " Spring, spacer and end chamfers are not drawn.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let written = fields.size_code.to_string().to_upper();
    if !digits(written) { refuse("invalid", "`" + typ + written + "` is not a MISUMI ball plungers ordering code"); }
    let size = bare(written);
    let items = table("types", typ, "sizes").to_string();
    if !has(items, size) { refuse_size(typ, size, items); }
    let number = typ + size;
    if size != written { refuse("invalid", typ + written + ": did you mean " + number + "?"); }
    let props = #{ part_number: number, description: description(typ, number) };
    props.material = table("types", typ, "material").to_string();
    props.ball_material = table("types", typ, "ball").to_string();
    props.spring_material = table("types", typ, "spring").to_string();
    props.surface = table("types", typ, "surface").to_string();
    props.load = table("loads", number, "load").to_string();
    let row = table("types", typ, "row").to_string() + size;
    #{ configuration: row, parameters: #{ part_type: typ, size_code: size }, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code.to_string() }
}
