// MISUMI disc couplings CPDW, CPDT, CPDD, CPDS: 2019 US catalog p.1096. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.1096)" }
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
fn not_code(number) {
    let text = "`" + number + "` is not a MISUMI disc coupling ordering code";
    refuse("invalid", text);
}
fn bad_shape(number) {
    let text = "`" + number + "` is not a MISUMI disc coupling ordering code; ";
    text += "write <type><D>-<d1>-<d2>, such as CPDW40-12-14";
    refuse("invalid", text);
}
fn keyway(parts) {
    let n = parts.len();
    if n < 4 || n > 5 { return false; }
    let first = parts[3].starts_with("LK");
    if n == 4 { return first || parts[3].starts_with("RK"); }
    first && parts[4].starts_with("RK")
}
fn low_of(key) { table("sizes", key, "min").to_string() }
fn high_of(key) { table("sizes", key, "max").to_string() }
fn in_range(key, value) {
    value >= 10 * parse_int(low_of(key)) && value <= 10 * parse_int(high_of(key))
}
// [canonical text, value in hundredths]
fn tagged_bore(key, size, side, field, number) {
    let tag = if side == 0 { "LDC" } else { "RDC" };
    if !field.starts_with(tag) {
        refuse("invalid", number + ": LDC belongs to the first bore and RDC to the second " + page());
    }
    let value = tenths(bare(field));
    if value < 0 || !in_range(key, value) {
        let text = number + ": " + field + " is not in the printed range ";
        text += low_of(key) + " to " + high_of(key) + " mm for D " + size;
        text += ", in 0.1 mm steps " + page();
        refuse("invalid", text);
    }
    [tag + written(value), 10 * value]
}
fn wrong_bore(typ, key, size, side, field, number) {
    let letter = if side == 0 { "d1" } else { "d2" };
    let tag = if side == 0 { "LDC" } else { "RDC" };
    let listed = parts_of(table("sizes", key, "bores"));
    let value = tenths(field);
    if value >= 0 && listed.contains(written(value)) {
        let text = number + ": write " + letter + " as " + written(value);
        refuse("invalid", text + ", as printed " + page());
    }
    let text = number + ": bore " + letter + " " + field + " mm is not listed for ";
    text += typ + size + "; listed: ";
    text += joined(listed);
    text += " " + page();
    if value >= 0 && in_range(key, value) {
        text += "; another size in 0.1 mm steps is ordered as " + tag + written(value);
    }
    refuse("invalid", text);
}
fn bore(typ, size, side, field, number) {
    let key = typ + size;
    if tagged(field) { return tagged_bore(key, size, side, field, number); }
    if parts_of(table("sizes", key, "bores")).contains(field) { return [field, hundredths(field)]; }
    wrong_bore(typ, key, size, side, field, number);
}
fn split_code(number, rest) {
    let parts = rest.split("-");
    if keyway(parts) {
        let text = number + ": keyways (LK, RK) are not modeled; order codes with ";
        refuse("not_modelled", text + "plain bores, LDC and RDC are " + page());
    }
    if parts.len() != 3 { bad_shape(number); }
    if parts[0].len() != 2 || !all_digits(chars(parts[0]), 0, 2) { bad_shape(number); }
    if !number_like(bare(parts[1])) || !number_like(bare(parts[2])) { bad_shape(number); }
    parts
}
fn describe(code) {
    let desc = "MISUMI " + code + " disc coupling, clamping, 2019 US catalog p.1096.";
    desc += " d1 is the hub at x = 0. Slits, screw head bores, disc pack and spacer thickness are approximate; pins are not drawn.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    desc
}
fn answer(typ, size, first, second) {
    let code = typ + size + "-" + first[0] + "-" + second[0];
    let params = #{ part_type: typ, size_no: size, bore1: first[0], bore2: second[0],
                    d1: first[1] / 100.0, d2: second[1] / 100.0 };
    let props = #{ part_number: code, material: "aluminum alloy; stainless steel disc",
                   surface: "clear anodize", description: describe(code) };
    #{ configuration: typ + size, parameters: params, properties: props }
}
fn check_shape(rest, number) {
    let allowed = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ._/-";
    let all = chars(rest);
    if all.len() < 1 || all.len() > 40 { not_code(number); }
    for c in all { if !allowed.contains(c) { not_code(number); } }
}
fn refuse_order(typ, size, first, second, number) {
    let left = if tagged(second) { "LDC" + bare(second) } else { second };
    let right = if tagged(first) { "RDC" + bare(first) } else { first };
    let text = number + ": the smaller bore comes first (d1 ≤ d2): did you mean ";
    refuse("invalid", text + typ + size + "-" + left + "-" + right + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.code.to_string().to_upper();
    let number = typ + rest;
    check_shape(rest, number);
    let parts = split_code(number, rest);
    let size = parts[0];
    let listed = parts_of(table("types", typ, "sizes"));
    if !listed.contains(size) {
        let text = number + ": D " + size + " is not listed for " + typ + "; listed: ";
        text += joined(listed);
        refuse("invalid", text + " " + page());
    }
    let first = bore(typ, size, 0, parts[1], number);
    let second = bore(typ, size, 1, parts[2], number);
    if first[1] > second[1] { refuse_order(typ, size, first[0], second[0], number); }
    answer(typ, size, first, second)
}

fn fields(configuration, parameters) {
    let code = parameters.size_no.to_string() + "-" + parameters.bore1 + "-" + parameters.bore2;
    #{ part_type: parameters.part_type, code: code }
}
