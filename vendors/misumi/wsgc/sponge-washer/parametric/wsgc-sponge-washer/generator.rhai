// MISUMI sponge washers: 2019 US catalog p.2573. The checker gives the same words (src/catalogue.py).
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
// [D, V, T] as text, () when the code is not written as the catalog prints it.
fn pieces(kind, rest) {
    let parts = rest.split("-");
    if parts.len() != 3 { return (); }
    if kind == "selectable" {
        for part in parts { if !whole_like(part, 2) { return (); } }
        return parts;
    }
    if !parts[1].starts_with("D") || !parts[2].starts_with("V") { return (); }
    let thick = parts[0];
    let outside = parts[1].sub_string(1);
    let hole = parts[2].sub_string(1);
    if !whole_like(outside, 3) || !whole_like(thick, 2) { return (); }
    if hole != "0" && !whole_like(hole, 2) { return (); }
    [outside, hole, thick]
}
fn refuse_unread(typ, number) {
    let text = "`" + number + "` is not a MISUMI sponge washer ordering code; write ";
    text += table("types", typ, "form");
    refuse("invalid", text + ", such as " + table("types", typ, "example"));
}
fn check_choice(typ, letter, value, offered, after, number) {
    if has(offered, value) { return; }
    let text = number + ": " + letter;
    text += " " + value;
    text += " mm is not offered for " + typ + after;
    text += " " + page(typ);
    refuse("invalid", text + "; offered: " + spelled(offered, ""));
}
fn check_selectable(typ, found, number) {
    let outside = found[0];
    check_choice(typ, "D", outside, table("types", typ, "sizes"), "", number);
    check_choice(typ, "V", found[1], table("sizes", outside, "V"), outside, number);
    check_choice(typ, "T", found[2], table("sizes", outside, "T"), outside, number);
}
fn check_hole(typ, outside, hole, number) {
    if hole == 0 { return; }
    let high = outside - 5;
    if outside > 40 { high = outside - 8; }
    if high > 80 { high = 80; }
    if hole >= 5 && hole <= high { return; }
    let text = number + ": V " + hole.to_string();
    text += " mm is outside the printed range for D " + outside.to_string();
    text += " mm " + page(typ);
    refuse("invalid", text + ": 0 for no hole, or 5 to " + high.to_string() + " mm");
}
fn check_configurable(typ, found, number) {
    let outside = parse_int(found[0]);
    let thick = found[2];
    check_choice(typ, "T", thick, table("types", typ, "thick"), "", number);
    let key = table("types", typ, "series") + "-" + thick;
    let low = table("thicknesses", key, "d_min");
    let high = table("thicknesses", key, "d_max");
    if outside < low || outside > high {
        let text = number + ": D " + found[0];
        text += " mm is outside the printed range " + low.to_string();
        text += " to " + high.to_string();
        text += " mm for " + typ;
        text += thick + " ";
        refuse("invalid", text + page(typ));
    }
    check_hole(typ, outside, parse_int(found[1]), number);
}
fn summary(typ, number) {
    let text = "MISUMI " + number + " sponge washer, 2019 US catalog p.";
    text += table("types", typ, "page").to_string() + ".";
    if table("types", typ, "adhesive") == "yes" { text += " The adhesive film on one face, 0.14 to 0.2 mm and part of T, is not drawn as a layer."; }
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let single = table("types", typ, "kind") == "selectable";
    let rest = if fields.code != () { fields.code.to_string() } else { fields.joined.to_string() };
    rest = rest.to_upper();
    let number = typ + rest;
    let found = pieces(table("types", typ, "kind"), rest);
    if found == () { refuse_unread(typ, number); }
    if single {
        check_selectable(typ, found, number);
    } else {
        check_configurable(typ, found, number);
    }
    let params = #{ part_type: typ, rest_code: rest, outer_d: parse_int(found[0]), thick: parse_int(found[2]) };
    let row = "DISC";
    if found[1] != "0" {
        row = "RING";
        params.hole_v = parse_int(found[1]);
    }
    let props = #{ part_number: number, material: table("types", typ, "material") + ", " + table("types", typ, "hardness"), surface: table("types", typ, "color"), description: summary(typ, number) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.rest_code }
}
