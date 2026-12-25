// MISUMI mini rods: 2019 US catalog p.2493. The checker gives the same words (src/catalogue.py).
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
fn page(typ) {
    let text = "(2019 US catalog p." + table("types", typ, "page").to_string();
    text + ")"
}
// The number with one decimal, as the catalog writes it: "60.0" of 60 or 60.0. "" when it is not a number like that.
fn tenths(text) {
    let parts = text.split(".");
    if parts.len() > 2 { return ""; }
    if parts[0] != "0" && !whole_like(parts[0], 3) { return ""; }
    if parts.len() == 1 { return text + ".0"; }
    if chars(parts[1]).len() != 1 || !is_digit(parts[1]) { return ""; }
    text
}
// [D, L, AC] with one decimal, AC "" without the taper; () when the code is not written as the catalog prints it.
fn pieces(rest) {
    let parts = rest.split("-");
    if parts.len() < 2 || parts.len() > 3 { return (); }
    let size = tenths(parts[0]);
    let length = tenths(parts[1]);
    if size == "" || length == "" { return (); }
    let point = "";
    if parts.len() == 3 {
        if !parts[2].starts_with("AC") { return (); }
        point = tenths(parts[2].sub_string(2));
        if point == "" { return (); }
    }
    [size, length, point]
}
fn refuse_unread(typ, number) {
    let text = "`" + number + "` is not a MISUMI mini rod ordering code; write ";
    text += table("types", typ, "form");
    refuse("invalid", text + ", such as " + table("types", typ, "example"));
}
fn check_size(typ, size, number) {
    let value = parse_float(size);
    if value >= 0.5 && value <= 5.0 { return; }
    let text = number + ": D " + size;
    text += " mm is not offered for " + typ;
    refuse("invalid", text + " " + page(typ) + "; offered: 0.5 to 5.0 mm in steps of 0.1 mm");
}
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn check_length(typ, size, length, number) {
    let high = cell("sizes", "d" + size, "l_max");
    let value = parse_float(length);
    if value >= 5.0 && value <= parse_float(high) { return; }
    let text = number + ": L " + length;
    text += " mm is outside the printed range 5 to " + high;
    text += " mm for D " + size;
    refuse("invalid", text + " mm " + page(typ));
}
fn check_point(typ, size, length, point, number) {
    if point == "" { return; }
    let most = cell("sizes", "d" + size, "ac_max");
    let value = parse_float(point);
    if value < 0.5 || value > parse_float(most.sub_string(2)) {
        let text = number + ": AC " + point;
        text += " mm is outside the range for D " + size;
        text += " mm " + page(typ);
        text += ": 0.5 to " + most.sub_string(2);
        refuse("invalid", text + " mm, so that the tip keeps 0.2 mm");
    }
    if value >= parse_float(length) {
        let text = number + ": a taper of AC " + point;
        text += " mm leaves no straight part of L " + length;
        refuse("invalid", text + " mm; the page shows one " + page(typ));
    }
}
fn summary(typ, number) {
    let text = "MISUMI " + number + " mini rod, 2019 US catalog p.";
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
    let row = "PLAIN";
    if found[2] != "" {
        rest += "-AC" + found[2];
        row = "TAPER";
    }
    let number = typ + rest;
    check_size(typ, found[0], number);
    check_length(typ, found[0], found[1], number);
    check_point(typ, found[0], found[1], found[2], number);
    let params = #{ part_type: typ, rest_code: rest, rod_d: parse_float(found[0]), length: parse_float(found[1]) };
    if row == "TAPER" { params.point_l = parse_float(found[2]); }
    let material = table("types", typ, "material") + ", hardness " + table("types", typ, "hardness");
    let props = #{ part_number: number, material: material, surface: table("types", typ, "surface"), description: summary(typ, number) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.rest_code }
}
