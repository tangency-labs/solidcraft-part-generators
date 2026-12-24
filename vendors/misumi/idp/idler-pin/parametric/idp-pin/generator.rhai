// MISUMI idler pins: 2019 US catalog p.1526. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.1526)" }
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
    if !good { refuse("invalid", "`" + number + "` is not a MISUMI idler pin ordering code"); }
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
    let text = "`" + number + "` is not a MISUMI idler pin ordering code; write ";
    text += typ + "<bearing No.><S or W>-<A>-<B>, such as ";
    #{ wrong: text + typ + "6000S-16-35", loose: true }
}
// 6000S in its number and its letters, or an empty list.
fn split_head(text) {
    let digits = "";
    let letters = "";
    for c in chars(text) {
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
fn pin_problem(typ, head, number) {
    let listed = parts_of(table("lists", "bearings", "items"));
    if !listed.contains(head[0]) {
        let text = number + ": bearing No. " + head[0];
        text += " is not listed; listed: " + joined(listed);
        return text + " " + page();
    }
    if head[1] == "" { return number + ": the letter after the bearing No. is missing, S for one bearing or W for two " + page(); }
    let kinds = parts_of(table("lists", "kinds", "items"));
    if !kinds.contains(head[1]) {
        let text = number + ": type " + head[1];
        return text + " is not offered; offered: S for one bearing, W for two " + page();
    }
    let own = parts_of(table("types", typ, "kinds"));
    if own.contains(head[1]) { return ""; }
    let text = number + ": " + typ;
    text += " is offered as type S only " + page();
    text + "; in carbon steel the type is IDP" + head[0] + head[1]
}
fn length_problem(pin, a, b, number) {
    let listed = parts_of(table("pins", pin, "lengths"));
    if !listed.contains(a) {
        let text = number + ": A " + a;
        text += " is not offered for " + pin;
        text += "; offered: " + joined(listed);
        return text + " mm " + page();
    }
    let row = table("lengths", pin + "-" + a);
    let long = parse_int(b);
    if long >= row.B_min && long <= row.B_max && (long - row.B_min) % row.B_step == 0 { return ""; }
    let text = number + ": B " + b;
    text += " is not offered for " + pin + " with A " + a;
    text += "; offered: " + row.B_min + " to " + row.B_max;
    text += " mm in " + row.B_step + " mm steps ";
    text + page()
}
// The code after the type as the catalog offers it, or why it does not.
fn reading(typ, rest) {
    let number = typ + rest;
    let parts = rest.split("-");
    if parts.len() != 3 { return unread(typ, number); }
    let head = split_head(parts[0]);
    if head.len() != 2 || !whole_like(parts[1]) || !whole_like(parts[2]) { return unread(typ, number); }
    let wrong = pin_problem(typ, head, number);
    if wrong == "" { wrong = length_problem(parts[0], parts[1], parts[2], number); }
    if wrong != "" { return no(wrong); }
    #{ wrong: (), parts: parts, bearing: head[0], kind: head[1], code: number }
}
fn describe(got, screw) {
    let count = "one bearing ";
    if got.kind == "W" { count = "two bearings "; }
    let desc = "MISUMI " + got.code + " idler pin for " + count;
    desc += got.bearing + "ZZ, 2019 US catalog p.1526. The pin only: the screw " + screw;
    desc += ", washers, spring washer and nut that come with it are not modeled.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.code.to_string().to_upper();
    check_shape(rest, typ + rest);
    let got = reading(typ, rest);
    if got.wrong != () { refuse_reading(typ, rest, got); }
    let screw = table("pins", got.parts[0], "M") + " x " + got.parts[2];
    let values = #{ part_type: typ, pin_code: got.parts[0], a_code: got.parts[1], b_code: got.parts[2], dim_a: parse_int(got.parts[1]) };
    let props = #{ part_number: got.code, material: table("types", typ, "material"), screw: screw, description: describe(got, screw) };
    #{ configuration: got.parts[0], parameters: values, properties: props }
}

fn fields(configuration, parameters) {
    let code = parameters.pin_code.to_string() + "-" + parameters.a_code;
    #{ part_type: parameters.part_type, code: code + "-" + parameters.b_code }
}
