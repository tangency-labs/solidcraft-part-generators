// MISUMI washers for coil springs, SSWA: 2019 US catalog p.2547. The checker gives the same words (src/catalogue.py).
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
// [D, t] as text, t with one decimal; () when the code is not written as the catalog prints it.
fn one_digit(text) { chars(text).len() == 1 && is_digit(text) }
fn pieces(rest) {
    let parts = rest.split("-");
    if parts.len() != 2 { return (); }
    let size = parts[0].split(".");
    if size.len() > 2 || !whole_like(size[0], 2) { return (); }
    if size.len() == 2 && !one_digit(size[1]) { return (); }
    let thick = parts[1].split(".");
    if thick.len() > 2 || !whole_like(thick[0], 1) { return (); }
    if thick.len() == 1 { return [parts[0], parts[1] + ".0"]; }
    if !one_digit(thick[1]) { return (); }
    parts
}
fn refuse_unread(typ, number) {
    let text = "`" + number + "` is not a MISUMI coil spring washer SSWA ordering code; write ";
    text += table("types", typ, "form");
    refuse("invalid", text + ", such as " + table("types", typ, "example"));
}
fn check_choice(typ, letter, value, offered, number) {
    if has(offered, value) { return; }
    let text = number + ": " + letter;
    text += " " + value;
    text += " mm is not offered for " + typ;
    text += " " + page(typ);
    refuse("invalid", text + "; offered: " + spelled(offered, ""));
}
fn summary(typ, number) {
    let text = "MISUMI " + number + " washer for coil springs, 2019 US catalog p.";
    text += table("types", typ, "page").to_string() + ".";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = if fields.code != () { fields.code.to_string() } else { fields.joined.to_string() };
    rest = rest.to_upper();
    let found = pieces(rest);
    if found == () { refuse_unread(typ, typ + rest); }
    rest = found[0] + "-" + found[1];
    let number = typ + rest;
    check_choice(typ, "D", found[0], table("types", typ, "sizes"), number);
    check_choice(typ, "t", found[1], table("types", typ, "t"), number);
    let params = #{ part_type: typ, rest_code: rest, disc_t: parse_float(found[1]) };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: summary(typ, number) };
    #{ configuration: "D" + found[0], parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.rest_code }
}
