// MISUMI timing belt guides: 2019 US catalog p.1446. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.1446)" }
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
    if !good { refuse("invalid", "`" + number + "` is not a MISUMI timing belt guide ordering code"); }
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
    let text = "`" + number + "` is not a MISUMI timing belt guide ordering code; ";
    text += "write BTG<nominal>-<L>, such as BTG150-300, ";
    text += "or BTGZ<nominal>-<L>-P<pitch>-H<holes>-K<screw>, such as BTGZ200A-1200-P160-H8-K5";
    #{ wrong: text, loose: true }
}
// One to four digits, or these and one letter: 150, 150A.
fn nominal_like(text) {
    let all = chars(text);
    let last = all.len();
    if last < 2 { return whole_like(text); }
    if is_digit(all[last - 1]) { return whole_like(text); }
    if !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(all[last - 1])) { return false; }
    whole_like(text.sub_string(0, last - 1))
}
fn tagged(text, letter) { text.starts_with(letter) && whole_like(text.sub_string(1)) }
fn well_shaped(parts) {
    let count = parts.len();
    if count != 2 && count != 5 { return false; }
    if !nominal_like(parts[0]) || !whole_like(parts[1]) { return false; }
    if count == 2 { return true; }
    tagged(parts[2], "P") && tagged(parts[3], "H") && tagged(parts[4], "K")
}
// Why the printed range has no such value, or "" when it has.
fn range_problem(name, text, number) {
    let row = table("ranges", name);
    let value = parse_int(text);
    if value >= row.low && value <= row.high && (value - row.low) % row.step == 0 { return ""; }
    let words = number + ": " + name;
    words += " " + text + " is not offered; offered: ";
    words + row.offered + " " + page()
}
fn plain(parts) { "; without holes the code is BTG" + parts[0] + "-" + parts[1] }
fn size_problem(typ, parts, number) {
    let nominals = parts_of(table("lists", "nominals", "items"));
    if !nominals.contains(parts[0]) {
        let text = number + ": nominal " + parts[0];
        text += " is not listed; listed: " + joined(nominals);
        return text + " " + page();
    }
    let wrong = range_problem("L", parts[1], number);
    if wrong != "" { return wrong; }
    let drilled = parts.len() == 5;
    if table("types", typ, "holes") == "no" {
        if drilled { return number + ": BTG has no holes " + page() + "; with holes the type is BTGZ"; }
        return "";
    }
    if table("sizes", parts[0], "holes") == "no" {
        let text = number + ": nominal " + parts[0];
        text += " is not available for BTGZ " + page();
        return text + plain(parts);
    }
    if drilled { return ""; }
    let text = number + ": BTGZ needs the holes, -P<pitch>-H<holes>-K<screw> ";
    text + page() + plain(parts)
}
fn digits_of(part) { part.sub_string(1) }
fn hole_problem(parts, number) {
    let pitch = digits_of(parts[2]);
    let count = digits_of(parts[3]);
    let screw = digits_of(parts[4]);
    let wrong = range_problem("P", pitch, number);
    if wrong == "" { wrong = range_problem("H", count, number); }
    if wrong != "" { return wrong; }
    let screws = parts_of(table("lists", "screws", "items"));
    if !screws.contains(screw) {
        let text = number + ": K " + screw;
        text += " is not offered; offered: " + joined(screws);
        return text + " " + page();
    }
    let least = parse_int(table("lists", "f_min", "items").to_string());
    let needed = parse_int(pitch) * (parse_int(count) - 1) + 2 * least;
    if parse_int(parts[1]) >= needed { return ""; }
    let text = number + ": the hole row needs L " + needed.to_string();
    text += " mm or more, F " + least.to_string();
    text + " mm at both ends " + page()
}
// The code after the type as the catalog offers it, or why it does not.
fn reading(typ, rest) {
    let number = typ + rest;
    let parts = rest.split("-");
    if !well_shaped(parts) { return unread(typ, number); }
    let wrong = size_problem(typ, parts, number);
    if wrong == "" && parts.len() == 5 { wrong = hole_problem(parts, number); }
    if wrong != "" { return no(wrong); }
    #{ wrong: (), parts: parts, code: number }
}
fn plain_values(typ, parts) {
    #{ part_type: typ, nom_code: parts[0], l_code: parts[1], p_code: "NONE", h_code: "NONE", k_code: "NONE",
       bar_l: parse_int(parts[1]), drilled: 0, hole_count: 2, hole_pitch: 50, hole_d: 4.5, cb_d: 8, cb_h: 5 }
}
fn drilled_values(typ, parts) {
    let screw = digits_of(parts[4]);
    let count = digits_of(parts[3]);
    let pitch = digits_of(parts[2]);
    #{ part_type: typ, nom_code: parts[0], l_code: parts[1], p_code: pitch, h_code: count, k_code: screw,
       bar_l: parse_int(parts[1]), drilled: 1, hole_count: parse_int(count), hole_pitch: parse_int(pitch),
       hole_d: tnum("screws", screw, "d"), cb_d: tnum("screws", screw, "d1"), cb_h: tnum("screws", screw, "h") }
}
fn describe(typ, got) {
    let desc = "MISUMI " + got.code + " timing belt guide, ";
    desc += table("types", typ, "meaning") + ", 2019 US catalog p.1446.";
    desc += " The lead-in slope at both ends of the channel is drawn on the page without a size and is left out.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.code.to_string().to_upper();
    check_shape(rest, typ + rest);
    let got = reading(typ, rest);
    if got.wrong != () { refuse_reading(typ, rest, got); }
    let values = plain_values(typ, got.parts);
    if got.parts.len() == 5 { values = drilled_values(typ, got.parts); }
    let belts = table("sizes", got.parts[0], "belts");
    let props = #{ part_number: got.code, material: table("types", typ, "material"), applicable_belts: belts, description: describe(typ, got) };
    #{ configuration: got.parts[0], parameters: values, properties: props }
}

fn fields(configuration, parameters) {
    let code = parameters.nom_code.to_string() + "-" + parameters.l_code;
    if parameters.p_code.to_string() != "NONE" {
        code += "-P" + parameters.p_code;
        code += "-H" + parameters.h_code + "-K" + parameters.k_code;
    }
    #{ part_type: parameters.part_type, code: code }
}
