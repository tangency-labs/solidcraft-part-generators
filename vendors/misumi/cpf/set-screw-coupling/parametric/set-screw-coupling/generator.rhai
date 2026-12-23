// MISUMI sleeved set screw couplings CPF: 2019 US catalog p.1120. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.1120)" }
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
fn dot_at(all) {
    for i in 0..all.len() { if all[i] == "." { return i; } }
    all.len()
}
fn digit_value(c) {
    let digits = chars("0123456789");
    for i in 0..10 { if digits[i] == c { return i; } }
    0
}
// Digits, or digits, a dot and one or two digits, the whole part at most two.
fn number_like(text) {
    let all = chars(text);
    let dot = dot_at(all);
    if dot > 2 || !all_digits(all, 0, dot) { return false; }
    if dot == all.len() { return true; }
    all.len() - dot <= 3 && all_digits(all, dot + 1, all.len())
}
fn tagged(text) { text.starts_with("LDC") || text.starts_with("RDC") }
fn bare(text) { if tagged(text) { text.sub_string(3) } else { text } }
// Hundredths of a millimeter of a number_like text.
fn hundredths(text) {
    let all = chars(text);
    let dot = dot_at(all);
    let value = 0;
    for i in 0..dot { value = value * 10 + digit_value(all[i]); }
    value *= 100;
    let place = 10;
    for i in (dot + 1)..all.len() {
        value += place * digit_value(all[i]);
        place = 1;
    }
    value
}
// Tenths of a millimeter of a size written with at most one decimal, or -1.
fn tenths(text) {
    if !number_like(text) { return -1; }
    let all = chars(text);
    if all[0] == "0" || all.len() - dot_at(all) > 2 { return -1; }
    hundredths(text) / 10
}
fn written(value) {
    let whole = value / 10;
    let tenth = value - whole * 10;
    let text = "" + whole;
    if tenth != 0 { text += "." + tenth; }
    text
}
fn parts_of(items) {
    let all = [];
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
// A refusal is a map with `wrong` (the message) and `loose` (one more hyphen may make it a real code); a bore is a map with `text`.
fn no(text) { #{ wrong: text, loose: false } }
fn loose(text) { #{ wrong: text, loose: true } }
fn low_of(size) { table("sizes", size, "min").to_string() }
fn high_of(size) { table("sizes", size, "max").to_string() }
fn in_range(size, value) {
    value >= 10 * parse_int(low_of(size)) && value <= 10 * parse_int(high_of(size))
}
fn tagged_bore(size, side, field, number) {
    let tag = if side == 0 { "LDC" } else { "RDC" };
    if !field.starts_with(tag) {
        return no(number + ": LDC belongs to the first bore and RDC to the second " + page());
    }
    let value = tenths(bare(field));
    if value < 0 || !in_range(size, value) {
        let text = number + ": " + field + " is not in the printed range ";
        text += low_of(size) + " to " + high_of(size) + " mm for D " + size;
        return no(text + ", in 0.1 mm steps " + page());
    }
    #{ text: tag + written(value), value: 10 * value }
}
fn wrong_bore(size, side, field, number) {
    let letter = if side == 0 { "d1" } else { "d2" };
    let tag = if side == 0 { "LDC" } else { "RDC" };
    let listed = parts_of(table("sizes", size, "bores"));
    let value = tenths(field);
    if value >= 0 && listed.contains(written(value)) {
        let text = number + ": write " + letter + " as " + written(value);
        return no(text + ", as printed " + page());
    }
    let text = number + ": bore " + letter + " " + field + " mm is not listed for CPF";
    text += size + "; listed: ";
    text += joined(listed);
    text += " " + page();
    if value >= 0 && in_range(size, value) {
        text += "; another size in 0.1 mm steps is ordered as " + tag + written(value);
    }
    no(text)
}
fn bore(size, side, field, number) {
    if tagged(field) { return tagged_bore(size, side, field, number); }
    if parts_of(table("sizes", size, "bores")).contains(field) { return #{ text: field, value: hundredths(field) }; }
    wrong_bore(size, side, field, number)
}
fn shaped(parts) {
    if parts.len() != 3 { return false; }
    if parts[0].len() != 2 || !all_digits(chars(parts[0]), 0, 2) { return false; }
    number_like(bare(parts[1])) && number_like(bare(parts[2]))
}
fn out_of_order(size, first, second, number) {
    let left = if tagged(second) { "LDC" + bare(second) } else { second };
    let right = if tagged(first) { "RDC" + bare(first) } else { first };
    let text = number + ": the smaller bore comes first (d1 ≤ d2): did you mean ";
    no(text + "CPF" + size + "-" + left + "-" + right + "?")
}
// The code after CPF as the catalog offers it, or why it does not.
fn reading(rest) {
    let number = "CPF" + rest;
    let parts = rest.split("-");
    if !shaped(parts) {
        let text = "`" + number + "` is not a MISUMI sleeved set screw coupling ordering code; ";
        return loose(text + "write CPF<D>-<d1>-<d2>, such as CPF20-10-10");
    }
    let size = parts[0];
    let listed = parts_of(table("lists", "D", "items"));
    if !listed.contains(size) {
        let text = number + ": D " + size + " is not listed for CPF; listed: ";
        text += joined(listed);
        return no(text + " " + page());
    }
    let first = bore(size, 0, parts[1], number);
    if first.wrong != () { return first; }
    let second = bore(size, 1, parts[2], number);
    if second.wrong != () { return second; }
    if first.value > second.value { return out_of_order(size, first.text, second.text, number); }
    #{ size: size, first: first, second: second }
}
fn makes(rest) { reading(rest).wrong == () }
fn starts_zero(text) {
    for digit in chars("0123456789") { if text.contains("-0" + digit) { return true; } }
    false
}
// Every code that reads after one hyphen is added.
fn one_hyphen_more(rest) {
    let found = [];
    let all = chars(rest);
    for i in 1..all.len() {
        if all[i - 1] == "-" || all[i] == "-" { continue; }
        let other = rest.sub_string(0, i) + "-" + rest.sub_string(i);
        if starts_zero(other) || !makes(other) { continue; }
        found.push("CPF" + other);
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
fn answer(size, first, second) {
    let code = "CPF" + size + "-" + first.text + "-" + second.text;
    let params = #{ part_type: "CPF", size_code: size, d1_code: first.text, d2_code: second.text,
                    d1: first.value / 100.0, d2: second.value / 100.0 };
    let desc = "MISUMI " + code + " sleeved set screw coupling, 2019 US catalog p.1120.";
    desc += " d1 is the casing at x = 0. The sleeve teeth and the step of its bore are approximate; the screws are not drawn.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let casing = "aluminum alloy (sintered treatment for CPF32), black electrodeposited coating (steam treatment for CPF32)";
    let props = #{ part_number: code, material: "casing: " + casing + "; sleeve: orange polyurethane", description: desc };
    #{ configuration: size, parameters: params, properties: props }
}
fn check_shape(rest, number) {
    let allowed = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ._/-";
    let all = chars(rest);
    let good = all.len() >= 1 && all.len() <= 40;
    for c in all { if !allowed.contains(c) { good = false; } }
    if !good {
        let text = "`" + number + "` is not a MISUMI sleeved set screw coupling ordering code";
        refuse("invalid", text);
    }
}
// A code that only lacks a hyphen is answered with the codes it stands for.
fn refuse_reading(number, rest, got) {
    let codes = [];
    if got.loose { codes = one_hyphen_more(rest); }
    if codes.len() > 0 {
        let text = number + ": did you mean " + either(codes);
        refuse("invalid", text + "?");
    }
    refuse("invalid", got.wrong);
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.code.to_string().to_upper();
    let number = typ + rest;
    check_shape(rest, number);
    if typ != "CPF" {
        let text = number + ": the " + table("not_modeled", typ, "name") + " " + typ;
        refuse("not_modelled", text + " is not modeled: " + table("not_modeled", typ, "reason"));
    }
    let got = reading(rest);
    if got.wrong != () { refuse_reading(number, rest, got); }
    answer(got.size, got.first, got.second)
}

fn fields(configuration, parameters) {
    let code = parameters.size_code.to_string() + "-" + parameters.d1_code + "-" + parameters.d2_code;
    #{ part_type: parameters.part_type, code: code }
}
