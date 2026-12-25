// MISUMI urethane washers: 2019 US catalog pp.2570 and 2571. The checker gives the same words (src/catalogue.py).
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
// "4.5" of T4.5 and "8.0" of T8, "" when the thickness is not written like that.
fn thickness(text) {
    let parts = text.split(".");
    if parts.len() > 2 || !whole_like(parts[0], 2) { return ""; }
    if parts.len() == 1 { return text + ".0"; }
    if chars(parts[1]).len() != 1 || !is_digit(parts[1]) { return ""; }
    text
}
// [D, V, T] as text, () when the code is not written as the catalog prints it.
fn pieces(kind, rest) {
    let parts = rest.split("-");
    if parts.len() != 3 { return (); }
    if kind == "selectable" {
        for part in parts { if !whole_like(part, 2) { return (); } }
        return parts;
    }
    if !parts[0].starts_with("D") || !parts[1].starts_with("V") || !parts[2].starts_with("T") { return (); }
    let outside = parts[0].sub_string(1);
    let hole = parts[1].sub_string(1);
    let thick = thickness(parts[2].sub_string(1));
    if !whole_like(outside, 3) || thick == "" { return (); }
    if hole != "0" && !whole_like(hole, 2) { return (); }
    [outside, hole, thick]
}
fn refuse_unread(typ, number) {
    let text = "`" + number + "` is not a MISUMI urethane washer ordering code; write ";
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
    let band = "100";
    if outside <= 80 { band = "80"; }
    if outside <= 45 { band = "45"; }
    let low = table("bands", band, "v_min");
    let high = table("bands", band, "v_max");
    if outside - 4 < high { high = outside - 4; }
    if hole >= low && hole <= high { return; }
    let text = number + ": V " + hole.to_string();
    text += " mm is outside the printed range for D " + outside.to_string();
    text += " mm " + page(typ);
    text += ": 0 for no hole, or " + low.to_string();
    refuse("invalid", text + " to " + high.to_string() + " mm");
}
fn check_configurable(typ, found, number) {
    let outside = parse_int(found[0]);
    let widest = table("types", typ, "d_max");
    if outside < 6 || outside > widest {
        let text = number + ": D " + found[0];
        text += " mm is outside the printed range 6 to " + widest.to_string();
        refuse("invalid", text + " mm for " + typ + " " + page(typ));
    }
    check_hole(typ, outside, parse_int(found[1]), number);
    let thick = found[2];
    let start = number + ": T " + thick;
    if !thick.ends_with(".0") && !thick.ends_with(".5") {
        refuse("invalid", start + " mm is not in the printed steps of 0.5 mm " + page(typ));
    }
    let low = cell("types", typ, "t_min");
    let high = cell("types", typ, "t_max");
    let value = parse_float(thick);
    if value < parse_float(low) || value > parse_float(high) {
        let text = start + " mm is outside the printed range " + low;
        text += " to " + high;
        refuse("invalid", text + " mm for " + typ + " " + page(typ));
    }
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
fn summary(typ, number) {
    let text = "MISUMI " + number + " urethane washer, " + table("types", typ, "grade");
    text += " grade, 2019 US catalog p." + table("types", typ, "page").to_string() + ".";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let single = table("types", typ, "kind") == "selectable";
    let hyphen = fields.code != ();
    let rest = if hyphen { fields.code.to_string() } else { fields.joined.to_string() };
    rest = rest.to_upper();
    let number = typ + rest;
    if hyphen && !single { number = typ + "-" + rest; }
    if !hyphen && !single { refuse_unread(typ, number); }
    let found = pieces(table("types", typ, "kind"), rest);
    if found == () { refuse_unread(typ, number); }
    if single {
        check_selectable(typ, found, number);
    } else {
        rest = "D" + found[0] + "-V" + found[1] + "-T" + found[2];
        number = typ + "-" + rest;
        check_configurable(typ, found, number);
    }
    let params = #{ part_type: typ, rest_code: rest, outer_d: parse_int(found[0]), thick: parse_float(found[2]) };
    let row = "DISC";
    if found[1] != "0" {
        row = "RING";
        params.hole_v = parse_int(found[1]);
    }
    let props = #{ part_number: number, material: table("types", typ, "material") + ", " + table("types", typ, "hardness"), surface: table("types", typ, "color"), description: summary(typ, number) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let typ = parameters.part_type;
    if table("types", typ, "kind") == "configurable" { return #{ part_type: typ, code: parameters.rest_code }; }
    #{ part_type: typ, joined: parameters.rest_code }
}
