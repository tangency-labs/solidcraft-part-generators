// MISUMI pipes: 2019 US catalog p.2497. The checker gives the same words (src/catalogue.py).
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
// A bore or wall as the code writes it: 8, 12, 2.5 or 0.5. The table decides which of them exist.
fn one_digit(text) { chars(text).len() == 1 && is_digit(text) }
fn number_like(text) {
    let parts = text.split(".");
    if parts.len() > 2 { return false; }
    if parts.len() == 2 && !one_digit(parts[1]) { return false; }
    let all = chars(parts[0]);
    if all.len() < 1 || all.len() > 2 { return false; }
    for c in all { if !is_digit(c) { return false; } }
    true
}
// [D, V or t, L, ending] as text, () when the code is not written as the catalog prints it.
fn pieces(second, rest) {
    let parts = rest.split("-");
    if parts.len() < 3 || parts.len() > 4 { return (); }
    if !whole_like(parts[0], 2) || !number_like(parts[1]) || !whole_like(parts[2], 4) { return (); }
    let ending = "";
    if parts.len() == 4 {
        ending = parts[3];
        if second == "wall" || !["LKC", "MC", "WMC"].contains(ending) { return (); }
    }
    [parts[0], parts[1], parts[2], ending]
}
fn refuse_unread(typ, number) {
    let text = "`" + number + "` is not a MISUMI pipe ordering code; write ";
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
fn check_inner(typ, key, size, inner, number) {
    let letter = if key.starts_with("bore") { "V" } else { "t" };
    let offered = table("sizes", key, "offered");
    if !has(offered, inner) {
        let text = number + ": " + letter;
        text += " " + inner;
        text += " mm is not offered for " + typ + size;
        text += " " + page(typ);
        refuse("invalid", text + "; offered: " + spelled(offered, ""));
    }
}
fn check_length(typ, key, size, length, number) {
    let low = table("sizes", key, "l_min");
    let high = table("sizes", key, "l_max");
    if length >= low && length <= high { return; }
    let text = number + ": L " + length.to_string();
    text += " mm is outside the printed range " + low.to_string();
    text += " to " + high.to_string();
    text += " mm for " + typ + size;
    refuse("invalid", text + " " + page(typ));
}
fn check_wall(typ, size, inner, length, number) {
    if typ != "PIPS" || inner != "0.5" { return; }
    let text = number + ": the printed chamfer C0.5 on a wall of t 0.5 mm leaves no end face ";
    text += page(typ) + ", so this wall is not modeled; the next one is ";
    refuse("invalid", text + typ + size + "-1-" + length);
}
fn check_ending(typ, plain, length, ending, number) {
    if ending == "MC" || ending == "WMC" {
        let text = number + ": tapped ends of pipes are not modeled, the page prints no tap drill and no thread length for a short pipe ";
        refuse("invalid", text + page(typ) + "; without them: " + plain);
    }
    if ending == "LKC" && (length < 100 || length > 500) {
        refuse("invalid", number + ": LKC is printed for L 100 to 500 mm " + page(typ) + "; without it: " + plain);
    }
}
fn summary(typ, number, second) {
    let text = "MISUMI " + number + " pipe, 2019 US catalog p.";
    text += table("types", typ, "page").to_string() + ".";
    if second == "bore" { text += " The edges, printed as C0.5 or less, are drawn sharp."; }
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = if fields.code != () { fields.code.to_string() } else { fields.joined.to_string() };
    rest = rest.to_upper();
    let number = typ + rest;
    let second = table("types", typ, "second");
    let found = pieces(second, rest);
    if found == () { refuse_unread(typ, number); }
    let size = found[0];
    let inner = found[1];
    let length = parse_int(found[2]);
    let key = second + "-" + size;
    check_size(typ, size, number);
    check_inner(typ, key, size, inner, number);
    check_length(typ, key, size, length, number);
    check_wall(typ, size, inner, found[2], number);
    check_ending(typ, typ + size + "-" + inner + "-" + found[2], length, found[3], number);
    let outside = parse_int(size);
    let hole = parse_float(inner);
    let row = "PLAIN";
    if second == "wall" {
        hole = outside - 2.0 * hole;
        row = if outside <= table("ends", "C05", "d_to") { "C05" } else { "C10" };
    }
    let params = #{ part_type: typ, rest_code: rest, pipe_d: outside, hole_d: hole, length: length };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: summary(typ, number, second) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.rest_code }
}
