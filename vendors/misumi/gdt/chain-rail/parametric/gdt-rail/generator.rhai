// MISUMI raised tracks and channels: 2019 US catalog p.1533. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.1533)" }
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl + "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn is_digit(c) { c != "" && "0123456789".contains(c) }
fn chars(text) {
    let all = [];
    for c in text.split("") { if c != "" { all.push(c); } }
    all
}
fn all_digits(all, from, to) {
    if to <= from { return false; }
    for i in from..to { if !is_digit(all[i]) { return false; } }
    true
}
// One to four digits without a leading zero.
fn whole_like(text) {
    let all = chars(text);
    let count = all.len();
    if count < 1 || count > 4 { return false; }
    if all[0] == "0" { return false; }
    all_digits(all, 0, count)
}
fn parts_of(items) {
    let all = [];
    if items == () { return all; }
    for item in items.to_string().split("|") { if item != "" { all.push(item); } }
    all
}
fn joined(items) {
    let text = "";
    for item in items {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
// A refusal is a map with `wrong` (the message) and `loose` (one more hyphen may make it a real code).
fn no(text) { #{ wrong: text, loose: false } }
fn makes(typ, rest) { reading(typ, rest).wrong == () }
fn starts_zero(text) {
    for digit in chars("0123456789") { if text.contains("-0" + digit) { return true; } }
    false
}
// Every code that reads after one hyphen is added.
fn one_hyphen_more(typ, rest) {
    let found = [];
    let all = chars(rest);
    for i in 1..all.len() {
        if all[i - 1] == "-" || all[i] == "-" { continue; }
        let other = rest.sub_string(0, i) + "-" + rest.sub_string(i);
        if starts_zero(other) || !makes(typ, other) { continue; }
        found.push(typ + other);
    }
    found
}
fn either(codes) {
    let text = "";
    let count = codes.len();
    for i in 0..count {
        if i > 0 {
            let joint = ", ";
            if i == count - 1 { joint = " or "; }
            text += joint;
        }
        text += codes[i];
    }
    text
}
fn check_shape(rest, number) {
    let allowed = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ._/-";
    let all = chars(rest);
    let good = all.len() >= 1 && all.len() <= 40;
    for c in all { if !allowed.contains(c) { good = false; } }
    if !good { refuse("invalid", "`" + number + "` is not a MISUMI raised track or channel ordering code"); }
}
// A code that only lacks a hyphen is answered with the codes it stands for.
fn refuse_reading(typ, rest, got) {
    let codes = [];
    if got.loose { codes = one_hyphen_more(typ, rest); }
    if codes.len() > 0 {
        let text = typ + rest + ": did you mean " + either(codes);
        refuse("invalid", text + "?");
    }
    refuse("invalid", got.wrong);
}
fn unread(typ, number) {
    let text = "`" + number + "` is not a MISUMI raised track or channel ordering code; ";
    text += "write " + typ + "<No.>-<L>, such as ";
    #{ wrong: text + typ + "50-450", loose: true }
}
// The code after the type as the catalog offers it, or why it does not.
fn reading(typ, rest) {
    let number = typ + rest;
    let parts = rest.split("-");
    if parts.len() != 2 { return unread(typ, number); }
    if !whole_like(parts[0]) || !whole_like(parts[1]) { return unread(typ, number); }
    let sizes = parts_of(table("types", typ, "numbers"));
    if !sizes.contains(parts[0]) {
        let text = number + ": No. " + parts[0];
        text += " is not listed; listed: " + joined(sizes);
        return no(text + " " + page());
    }
    let lengths = parts_of(table("lists", "lengths", "items"));
    if !lengths.contains(parts[1]) {
        let text = number + ": L " + parts[1];
        text += " is not offered; offered: " + joined(lengths);
        return no(text + " mm " + page());
    }
    #{ wrong: (), parts: parts, code: number }
}
fn track_values(typ, parts) {
    #{ part_type: typ, no_code: parts[0], l_code: parts[1], bar_l: parse_int(parts[1]), channel: 0,
       slot_e: 8.3, pocket_f: 13.2, pocket_d: 11.7, groove_h: 13.4 }
}
fn channel_values(typ, parts) {
    let key = typ + parts[0];
    #{ part_type: typ, no_code: parts[0], l_code: parts[1], bar_l: parse_int(parts[1]), channel: 1,
       slot_e: tnum("slots", key, "E"), pocket_f: tnum("slots", key, "F"), pocket_d: tnum("slots", key, "G"), groove_h: tnum("slots", key, "H") }
}
fn describe(typ, got) {
    let desc = "MISUMI " + got.code + " " + table("types", typ, "meaning");
    desc += " for conveyor chain No." + got.parts[0] + ", 2019 US catalog p.1533.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.code.to_string().to_upper();
    check_shape(rest, typ + rest);
    let got = reading(typ, rest);
    if got.wrong != () { refuse_reading(typ, rest, got); }
    let row = typ + got.parts[0];
    let values = track_values(typ, got.parts);
    if typ == "GDC" { values = channel_values(typ, got.parts); }
    let mass = table("masses", row, "kg_per_m").to_string() + " kg/m, as printed";
    let props = #{ part_number: got.code, material: table("types", typ, "material"), mass_per_meter: mass, description: describe(typ, got) };
    #{ configuration: row, parameters: values, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, code: parameters.no_code.to_string() + "-" + parameters.l_code }
}
