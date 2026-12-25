// MISUMI disk springs: 2019 US catalog p.2523. The checker gives the same words (src/catalogue.py).
fn is_digit(c) { c != "" && "0123456789".contains(c) }
fn chars(text) {
    let all = [];
    for c in text.split("") { if c != "" { all.push(c); } }
    all
}
// Digits only, at most `most` of them, without a leading zero.
fn whole_like(text, most) {
    let all = chars(text);
    if all.len() < 1 || all.len() > most { return false; }
    if all[0] == "0" { return false; }
    for c in all { if !is_digit(c) { return false; } }
    true
}
fn parts_of(items) {
    let all = [];
    if items == () { return all; }
    for item in items.to_string().split("|") { if item != "" { all.push(item); } }
    all
}
fn has(items, wanted) { parts_of(items).contains(wanted) }
fn spelled(items, before) {
    let text = "";
    for item in parts_of(items) {
        if text != "" { text += ", "; }
        text += before + item;
    }
    text
}
fn page(typ) {
    let text = "(2019 US catalog p." + table("types", typ, "page").to_string();
    text + ")"
}
// D as the code writes it: 8, 16 or 22.5. The table decides which of them exist.
fn diameter_like(text) {
    let parts = text.split(".");
    if parts.len() > 2 { return false; }
    if parts.len() == 2 && parts[1] != "5" { return false; }
    whole_like(parts[0], 2)
}
fn refuse_unread(typ, number) {
    let text = "`" + number + "` is not a MISUMI disk spring ordering code; write ";
    text += table("types", typ, "form");
    refuse("invalid", text + ", such as " + table("types", typ, "example"));
}
fn check_size(typ, size, number) {
    let sizes = table("types", typ, "sizes");
    if has(sizes, size) { return; }
    let text = number + ": D " + size;
    text += " mm is not offered for " + typ;
    text += " " + page(typ);
    refuse("invalid", text + "; offered: " + spelled(sizes, ""));
}
fn summary(typ, number) {
    let text = "MISUMI " + number + " disk spring in its free shape, 2019 US catalog p.";
    text += table("types", typ, "page").to_string() + ".";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = if fields.code != () { fields.code.to_string() } else { fields.joined.to_string() };
    rest = rest.to_upper();
    let number = typ + rest;
    let parts = rest.split("-");
    if parts.len() != 2 || !["A", "B"].contains(parts[1]) { refuse_unread(typ, number); }
    if !diameter_like(parts[0]) { refuse_unread(typ, number); }
    check_size(typ, parts[0], number);
    let surface = table("types", typ, "surface");
    if parse_float(parts[0]) >= 45.0 { surface = table("types", typ, "surface_45_50"); }
    let params = #{ part_type: typ, rest_code: rest };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: surface, description: summary(typ, number) };
    #{ configuration: rest, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.rest_code }
}
