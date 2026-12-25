// MISUMI precision rods: 2019 US catalog p.2492. The checker gives the same words (src/catalogue.py).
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
// "8" of MC8 or WMC8, "" when the ending is not written like that.
fn tap_size(ending) {
    let size = "";
    if ending.starts_with("WMC") { size = ending.sub_string(3); }
    if ending.starts_with("MC") { size = ending.sub_string(2); }
    if !whole_like(size, 2) { return ""; }
    size
}
// [size, L, tapped ending] as text, () when the code is not written as the catalog prints it.
fn pieces(kind, rest) {
    let parts = rest.split("-");
    if parts.len() < 2 || parts.len() > 3 { return (); }
    let size = parts[0];
    let length = parts[1];
    if kind == "configurable" {
        if !size.starts_with("D") || !length.starts_with("L") { return (); }
        size = size.sub_string(1);
        length = length.sub_string(1);
    }
    if !whole_like(size, 2) || !whole_like(length, 4) { return (); }
    let ending = "";
    if parts.len() == 3 {
        ending = parts[2];
        if ending != "LKC" && tap_size(ending) == "" { return (); }
    }
    [size, length, ending]
}
fn refuse_unread(typ, number) {
    let text = "`" + number + "` is not a MISUMI precision rod ordering code; write ";
    text += table("types", typ, "form");
    text += ", with -MC<M> or -WMC<M> for tapped ends or -LKC for the closer length, such as ";
    refuse("invalid", text + table("types", typ, "example"));
}
fn check_size(typ, size, number) {
    let sizes = table("types", typ, "sizes");
    if has(sizes, size) { return; }
    let text = number + ": D " + size;
    text += " mm is not offered for " + typ;
    text += " " + page(typ);
    refuse("invalid", text + "; offered: " + spelled(sizes, ""));
}
fn check_length(typ, size, length, number) {
    let low = table("sizes", size, "l_min");
    let high = table("sizes", size, "l_max");
    if length >= low && length <= high { return; }
    let text = number + ": L " + length.to_string();
    text += " mm is outside the printed range " + low.to_string();
    text += " to " + high.to_string();
    text += " mm for D " + size;
    refuse("invalid", text + " mm " + page(typ));
}
fn check_tap(typ, size, m, number) {
    let taps = table("sizes", size, "taps");
    if m == "" || has(taps, m) { return; }
    if parts_of(taps).len() == 0 { refuse("invalid", number + ": tapped ends are printed for D 6 to 30 mm only " + page(typ)); }
    let text = number + ": M" + m;
    text += " is not offered for D " + size;
    text += " mm " + page(typ);
    refuse("invalid", text + "; offered: " + spelled(taps, "M"));
}
// [configuration, depth of the tapped bore]: M x 2, or 1 mm past the far end when the page sends the tap through.
fn tapped(ending, m, length) {
    if tap_size(ending) == "" { return ["PLAIN", 2]; }
    let depth = 2 * table("taps", ending, "M");
    let reach = depth;
    if ending.starts_with("W") { reach = 2 * depth; }
    if length <= reach { return ["MC" + m, length + 1]; }
    [ending, depth]
}
fn summary(typ, number, ending) {
    let text = "MISUMI " + number + " precision rod, 2019 US catalog p.";
    text += table("types", typ, "page").to_string() + ".";
    if tap_size(ending) != "" { text += " The tap drill is not printed; a usual one is drawn."; }
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let kind = table("types", typ, "kind");
    let hyphen = fields.code != ();
    let rest = "";
    if hyphen { rest = fields.code.to_string(); } else { rest = fields.joined.to_string(); }
    rest = rest.to_upper();
    let number = typ + rest;
    if hyphen && kind == "configurable" { number = typ + "-" + rest; }
    if kind == "configurable" && !hyphen { refuse_unread(typ, number); }
    let found = pieces(kind, rest);
    if found == () { refuse_unread(typ, number); }
    let size = found[0];
    let length = parse_int(found[1]);
    let ending = found[2];
    let m = tap_size(ending);
    check_size(typ, size, number);
    check_length(typ, size, length, number);
    check_tap(typ, size, m, number);
    let holes = tapped(ending, m, length);
    let params = #{ part_type: typ, rest_code: rest, rod_d: parse_int(size), length: length, cham: table("sizes", size, "C"), tap_l: holes[1] };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: summary(typ, number, ending) };
    #{ configuration: holes[0], parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let typ = parameters.part_type;
    if table("types", typ, "kind") == "configurable" { return #{ part_type: typ, code: parameters.rest_code }; }
    #{ part_type: typ, joined: parameters.rest_code }
}
