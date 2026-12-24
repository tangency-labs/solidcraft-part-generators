// MISUMI steel chain guides: 2019 US catalog p.1534. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.1534)" }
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
    if !good { refuse("invalid", "`" + number + "` is not a MISUMI steel chain guide ordering code"); }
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
    let text = "`" + number + "` is not a MISUMI steel chain guide ordering code; ";
    #{ wrong: text + "write SGDT<No.><hole machining>-<L>, such as SGDT50ST-500", loose: true }
}
// 50ST in its number and its letters, or an empty list.
fn split_head(text) {
    let all = chars(text);
    let digits = "";
    let letters = "";
    for c in all {
        if is_digit(c) {
            if letters != "" { return []; }
            digits += c;
        } else {
            letters += c;
        }
    }
    for c in chars(letters) {
        if !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(c)) { return []; }
    }
    if !whole_like(digits) || letters.len() > 2 { return []; }
    [digits, letters]
}
fn not_offered(number, name, value, list) {
    let text = number + ": " + name;
    text += " " + value + " is not offered; offered: ";
    text + joined(list)
}
// The code after the type as the catalog offers it, or why it does not.
fn reading(typ, rest) {
    let number = typ + rest;
    let parts = rest.split("-");
    if parts.len() != 2 { return unread(typ, number); }
    let head = split_head(parts[0]);
    if head.len() != 2 || !whole_like(parts[1]) { return unread(typ, number); }
    let sizes = parts_of(table("lists", "numbers", "items"));
    if !sizes.contains(head[0]) {
        let text = number + ": No. " + head[0];
        text += " is not listed; listed: " + joined(sizes);
        return no(text + " " + page());
    }
    let machining = parts_of(table("lists", "machining", "items"));
    if head[1] == "" {
        let text = number + ": the hole machining is missing, " + joined(machining);
        text += " " + page() + "; without holes the code is SGDT";
        return no(text + head[0] + "N-" + parts[1]);
    }
    if !machining.contains(head[1]) { return no(not_offered(number, "hole machining", head[1], machining) + " " + page()); }
    let lengths = parts_of(table("lists", "lengths", "items"));
    if !lengths.contains(parts[1]) { return no(not_offered(number, "L", parts[1], lengths) + " mm " + page()); }
    #{ wrong: (), size: head[0], holes: head[1], long: parts[1], code: number }
}
fn values_of(typ, got) {
    let count = 0;
    if got.holes != "N" { count = table("lengths", got.long, "holes"); }
    #{ part_type: typ, no_code: got.size, hole_code: got.holes, l_code: got.long, bar_l: parse_int(got.long),
       hole_mode: table("machining", got.holes, "mode"), hole_n: count, first_x: table("lengths", got.long, "X"), pitch_y: table("lengths", got.long, "Y") }
}
fn describe(got) {
    let desc = "MISUMI " + got.code + " steel chain guide for chain No." + got.size;
    desc += ", " + table("machining", got.holes, "meaning") + ", 2019 US catalog p.1534.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.code.to_string().to_upper();
    check_shape(rest, typ + rest);
    let got = reading(typ, rest);
    if got.wrong != () { refuse_reading(typ, rest, got); }
    let props = #{ part_number: got.code, material: "1045 carbon steel or equivalent, hard chrome plating", description: describe(got) };
    #{ configuration: got.size, parameters: values_of(typ, got), properties: props }
}

fn fields(configuration, parameters) {
    let code = parameters.no_code.to_string() + parameters.hole_code;
    #{ part_type: parameters.part_type, code: code + "-" + parameters.l_code }
}
