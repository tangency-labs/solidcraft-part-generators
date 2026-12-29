// MISUMI pipes: 2019 US catalog p.2497. The checker gives the same words (src/catalogue.py).
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () || value.to_string() == "" {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn tnum(tbl, key, column) { parse_float(cell(tbl, key, column)) }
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
fn alteration_like(text) {
    if text == "" { return false; }
    for c in chars(text) {
        if !"ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789".contains(c) { return false; }
    }
    true
}
// [D, V or t, L, ending] as text, () when the code is not written as the catalog prints it.
fn pieces(second, rest) {
    let parts = rest.split("-");
    if parts.len() < 3 { return (); }
    if !whole_like(parts[0], 2) || !number_like(parts[1]) || !whole_like(parts[2], 4) { return (); }
    if parts.len() == 3 { return [parts[0], parts[1], parts[2], ""]; }
    if second == "wall" { return (); }
    let ending = "";
    for i in 3..parts.len() {
        if !alteration_like(parts[i]) { return (); }
        if ending != "" { ending += "-"; }
        ending += parts[i];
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
    if key == "bore-25" && inner == "6" {
        let text = number + ": V 6 is printed in the alteration table but absent from all three size tables for D 25 mm ";
        // Replace only the V field, preserving L and the requested alteration.
        let rest = number.sub_string(typ.len());
        rest = rest.sub_string(5);
        refuse("invalid", text + page(typ) + "; use the offered V 8: " + typ + "25-8-" + rest);
    }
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
    let low = tnum("sizes", key, "l_min").to_int();
    let high = tnum("sizes", key, "l_max").to_int();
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
fn check_alteration(typ, plain, ending, number) {
    let tap = ending.starts_with("MC") || ending.starts_with("WMC");
    if tap && !["MC", "WMC"].contains(ending) && !ending.contains("-") {
        let right = if ending.starts_with("WMC") { "WMC" } else { "MC" };
        let text = number + ": the thread is fixed by D and V, not a number after " + right;
        text += " " + page(typ);
        refuse("invalid", text + "; write " + plain + "-" + right);
    }
    if ending.contains("-") {
        let text = number + ": combined alterations are not printed " + page(typ);
        refuse("invalid", text + "; choose one of MC, WMC or LKC");
    }
    if !["", "MC", "WMC", "LKC"].contains(ending) {
        let text = number + ": alteration " + ending + " is not printed ";
        refuse("invalid", text + page(typ) + "; choose MC, WMC or LKC");
    }
}
fn check_tap(typ, size, inner, length, ending, number, plain) {
    let key = size + "-" + inner;
    if table("tapped_sizes", key, "offered") != "yes" {
        let text = number + ": " + ending + " is not offered for D " + size;
        text += ", V " + inner + " " + page(typ);
        refuse("invalid", text + "; without it: " + plain);
    }
    let depth = tnum("tapped_sizes", key, "M").to_int();
    depth = depth * tnum("tapped_sizes", key, "depth_factor").to_int();
    let reach = if ending == "WMC" { 2 * depth } else { depth };
    if length <= reach {
        let text = number + ": " + ending + " needs L greater than " + reach.to_string();
        text += " mm to leave separate thread ends " + page(typ);
        refuse("not_modelled", text + "; through threads are not printed; without it: " + plain);
    }
}
fn check_ending(typ, size, inner, length, ending, number) {
    let plain = typ + size + "-" + inner + "-" + length.to_string();
    check_alteration(typ, plain, ending, number);
    if ["MC", "WMC"].contains(ending) { check_tap(typ, size, inner, length, ending, number, plain); }
    if ending == "LKC" && (length < 100 || length > 500) {
        refuse("invalid", number + ": LKC is printed for L 100 to 500 mm " + page(typ) + "; without it: " + plain);
    }
}
fn tap_row(size, inner, ending) {
    if !["MC", "WMC"].contains(ending) { return "PLAIN"; }
    let key = size + "-" + inner;
    ending + cell("tapped_sizes", key, "M")
}
fn summary(typ, number, second) {
    let text = "MISUMI " + number + " pipe, 2019 US catalog p.";
    text += table("types", typ, "page").to_string() + ".";
    if second == "bore" { text += " The edges, printed as C0.5 or less, are drawn sharp."; }
    if number.ends_with("MC") { text += " Tap drills are usual coarse drills, not printed dimensions."; }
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
    check_ending(typ, size, inner, length, found[3], number);
    let outside = parse_int(size);
    let hole = parse_float(inner);
    let row = tap_row(size, inner, found[3]);
    if second == "wall" {
        hole = outside - 2.0 * hole;
        row = if outside <= tnum("ends", "C05", "d_to") { "C05" } else { "C10" };
    }
    let params = #{ part_type: typ, rest_code: rest, pipe_d: outside, hole_d: hole, length: length };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: summary(typ, number, second) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.rest_code }
}
