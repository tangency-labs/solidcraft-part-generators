// MISUMI washers for coil springs, tapped: 2019 US catalog p.2547. The checker gives the same words (src/catalogue.py).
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
// [H, D, M] as text, () when the code is not written as the catalog prints it.
fn pieces(rest) {
    let parts = rest.split("-");
    if parts.len() != 3 { return (); }
    for part in parts { if !whole_like(part, 2) { return (); } }
    parts
}
fn refuse_unread(typ, number) {
    let text = "`" + number + "` is not a MISUMI coil spring washer ordering code; write ";
    text += table("types", typ, "form");
    refuse("invalid", text + ", such as " + table("types", typ, "example"));
}
fn check_disc(typ, disc, number) {
    let sizes = table("types", typ, "sizes");
    if has(sizes, disc) { return; }
    let text = number + ": H " + disc;
    text += " mm is not offered for " + typ;
    text += " " + page(typ);
    refuse("invalid", text + "; offered: " + spelled(sizes, ""));
}
fn check_hub(typ, key, disc, hub, number) {
    let low = table("sizes", key, "d_min");
    let high = table("sizes", key, "d_max");
    if hub >= low && hub <= high { return; }
    let text = number + ": D " + hub.to_string();
    text += " mm is outside the printed range " + low.to_string();
    text += " to " + high.to_string();
    text += " mm for " + typ + disc;
    refuse("invalid", text + " " + page(typ));
}
fn check_inner(typ, key, disc, hub, inner, number) {
    let offered = table("sizes", key, "offered");
    if !has(offered, inner) {
        let text = number + ": M " + inner;
        text += " is not offered for " + typ + disc;
        text += " " + page(typ);
        refuse("invalid", text + "; offered: " + spelled(offered, ""));
    }
    let least = parse_int(inner) + 3;
    if hub < least {
        let text = number + ": the page asks for D - M of at least 3 mm ";
        text += page(typ) + "; M " + inner;
        refuse("invalid", text + " needs D " + least.to_string() + " mm or more");
    }
}
fn summary(typ, number) {
    let text = "MISUMI " + number + " washer for coil springs, 2019 US catalog p.";
    text += table("types", typ, "page").to_string() + ".";
    if table("types", typ, "flange") == "knurled" { text += " The knurling has no printed pitch and is left out."; }
    text += " The tap drill is not printed; a usual one is drawn.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = if fields.code != () { fields.code.to_string() } else { fields.joined.to_string() };
    rest = rest.to_upper();
    let number = typ + rest;
    let found = pieces(rest);
    if found == () { refuse_unread(typ, number); }
    let disc = found[0];
    let hub = parse_int(found[1]);
    let inner = found[2];
    let key = table("types", typ, "series") + "-" + disc;
    check_disc(typ, disc, number);
    check_hub(typ, key, disc, hub, number);
    check_inner(typ, key, disc, hub, inner, number);
    let row = if table("types", typ, "flange") == "flat" { "FLAT-M" } else { "KNURLED-M" };
    row += inner;
    let params = #{ part_type: typ, rest_code: rest, disc_h: parse_int(disc), hub_d: hub, total_l: table("sizes", key, "L"), disc_t: table("sizes", key, "T"), flat_b: table("sizes", key, "B") };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: summary(typ, number) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.rest_code }
}
