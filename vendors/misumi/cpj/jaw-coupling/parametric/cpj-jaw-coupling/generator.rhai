// MISUMI jaw couplings CPJ, CPJK: 2019 US catalog pp.1116 and 1117. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.1116)" }
fn alt_page() { "(2019 US catalog p.1117)" }
fn chars(text) {
    let all = [];
    for c in text.split("") { if c != "" { all.push(c); } }
    all
}
fn digit_value(c) {
    let digits = chars("0123456789");
    for i in 0..10 { if digits[i] == c { return i; } }
    -1
}
fn all_digits(all, from, to) {
    if to <= from { return false; }
    for i in from..to { if digit_value(all[i]) < 0 { return false; } }
    true
}
fn dot_at(all) {
    for i in 0..all.len() { if all[i] == "." { return i; } }
    all.len()
}
// Up to two digits, then optionally a dot and up to three.
fn number_like(text) {
    let all = chars(text);
    let dot = dot_at(all);
    if dot > 2 || !all_digits(all, 0, dot) { return false; }
    if dot == all.len() { return true; }
    all.len() - dot <= 4 && all_digits(all, dot + 1, all.len())
}
fn thousandths(text) {
    let all = chars(text);
    let dot = dot_at(all);
    let value = 0;
    for i in 0..dot { value = value * 10 + digit_value(all[i]); }
    value *= 1000;
    let place = 100;
    for i in (dot + 1)..all.len() {
        value += place * digit_value(all[i]);
        place = place / 10;
    }
    value
}
fn written(value) {
    let whole = value / 1000;
    let rest = value - whole * 1000;
    let text = "" + whole;
    if rest == 0 { return text; }
    text += ".";
    for place in [100, 10, 1] {
        if rest == 0 { break; }
        let digit = rest / place;
        text += "" + digit;
        rest = rest - digit * place;
    }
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
fn refused(number, why, where) {
    let text = number + ": " + why + " " + where;
    refuse("invalid", text);
}
fn not_code(number) {
    let text = "`" + number + "` is not a MISUMI jaw coupling ordering code";
    refuse("invalid", text);
}
fn bad_shape(number) {
    let text = "`" + number + "` is not a MISUMI jaw coupling ordering code; ";
    text += "write <type><D>-<spacer>-<d1>-<d2>, such as CPJ30-WH-8-10";
    refuse("invalid", text);
}
fn tagged(text) { text.starts_with("LDC") || text.starts_with("RDC") }
fn in_range(size, value) {
    let low = 1000 * parse_int(table("sizes", size, "min").to_string());
    let high = 1000 * parse_int(table("sizes", size, "max").to_string());
    value >= low && value <= high
}
fn orderable(size, value) {
    if !in_range(size, value) { return false; }
    if value % 1000 == 0 { return true; }
    parts_of(table("rules", "specials", "value")).contains(written(value))
}
fn not_offered(number, listed, side, field, value) {
    let letter = if side == 0 { "d1" } else { "d2" };
    let tag = if side == 0 { "LDC" } else { "RDC" };
    if listed.contains(written(value)) {
        let why = "write " + letter + " as " + written(value);
        refused(number, why + ", a listed bore, without " + tag, page());
    }
    let why = field + " is not an offered size: the page prints 1 mm steps and ";
    why += joined(parts_of(table("rules", "specials", "value")));
    if written(value) == "3.5" || written(value) == "5.5" {
        why += "; its example writes LDC3.5 and RDC5.5, which are neither";
    }
    refused(number, why, alt_page());
}
// [canonical text, value in thousandths]
fn tagged_bore(number, typ, size, listed, side, field) {
    let tag = if side == 0 { "LDC" } else { "RDC" };
    if typ != "CPJ" { refused(number, "LDC and RDC are printed for CPJ only", alt_page()); }
    if !field.starts_with(tag) { refused(number, "LDC belongs to the first bore and RDC to the second", alt_page()); }
    let text = field.sub_string(3);
    if !number_like(text) { refused(number, field + " is not a bore size", alt_page()); }
    let value = thousandths(text);
    let key = typ + size;
    if !in_range(key, value) {
        let why = field + " is outside the printed range " + table("sizes", key, "min").to_string();
        why += " to " + table("sizes", key, "max").to_string() + " mm for D " + size;
        refused(number, why, alt_page());
    }
    if !orderable(key, value) { not_offered(number, listed, side, field, value); }
    [tag + written(value), value]
}
fn wrong_bore(number, typ, size, listed, side, field) {
    let letter = if side == 0 { "d1" } else { "d2" };
    let tag = if side == 0 { "LDC" } else { "RDC" };
    let value = if number_like(field) { thousandths(field) } else { -1 };
    if value >= 0 && listed.contains(written(value)) {
        let why = "write " + letter + " as " + written(value);
        refused(number, why + ", as printed", page());
    }
    let why = "bore " + letter + " " + field + " mm is not listed for ";
    why += typ + size + "; listed: ";
    why += joined(listed);
    why += " " + page();
    if typ == "CPJ" && value >= 0 && orderable(typ + size, value) {
        why += "; it is ordered as " + tag + written(value);
    }
    let text = number + ": " + why;
    refuse("invalid", text);
}
fn bore(number, typ, size, side, field) {
    let listed = parts_of(table("sizes", typ + size, "bores"));
    if tagged(field) { return tagged_bore(number, typ, size, listed, side, field); }
    if listed.contains(field) { return [field, thousandths(field)]; }
    wrong_bore(number, typ, size, listed, side, field);
}
fn drawn_sizes(typ) {
    if typ == "CPJ" { ["14", "20", "30", "40"] } else { ["30", "40"] }
}
fn check_size(number, typ, size) {
    let undrawn = ["55", "65", "80", "104"];
    if undrawn.contains(size) {
        let drawn = if typ == "CPJ" { "14, 20, 30 and 40" } else { "30 and 40" };
        let why = "D " + size + " is not modeled: the page draws " + typ + " for D " + drawn;
        why += " only, so it does not show where the set screws of D " + size + " are";
        refused(number, why, page());
    }
    let listed = drawn_sizes(typ);
    if !listed.contains(size) {
        for more in undrawn { listed.push(more); }
        let why = "D " + size + " is not listed for " + typ + "; listed: " + joined(listed);
        refused(number, why, page());
    }
}
fn check_spacer(number, size, spacer) {
    if ["BL", "WH", "RD"].contains(spacer) { return; }
    let why = if spacer == "GR" { "is printed for D 55 to 104 only" } else { "is not printed" };
    let text = "spacer " + spacer + " " + why + "; D " + size + " takes BL, WH, RD";
    refused(number, text, page());
}
fn split_code(number, rest) {
    let parts = rest.split("-");
    if parts.len() != 4 { bad_shape(number); }
    for part in parts { if part == "" { bad_shape(number); } }
    let size = chars(parts[0]);
    if size.len() < 2 || size.len() > 3 || !all_digits(size, 0, size.len()) { bad_shape(number); }
    parts
}
fn check_shape(rest, number) {
    let allowed = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ._/-";
    let all = chars(rest);
    if all.len() < 1 || all.len() > 40 { not_code(number); }
    for c in all { if !allowed.contains(c) { not_code(number); } }
}
fn refuse_order(number, typ, size, spacer, first, second) {
    let left = if tagged(second) { "LDC" + second.sub_string(3) } else { second };
    let right = if tagged(first) { "RDC" + first.sub_string(3) } else { first };
    let text = number + ": the smaller bore comes first (d1 ≤ d2): did you mean ";
    text += typ + size + "-" + spacer + "-" + left + "-" + right + "?";
    refuse("invalid", text);
}
// [b, t] of a keyed bore; the recipe's defaults, unused, for a plain one.
fn keyway(typ, bore) {
    if typ != "CPJK" { return [4.0, 1.8]; }
    let key = written(bore);
    [table("keyway", key, "b"), table("keyway", key, "t")]
}
fn properties(code, spacer) {
    let desc = "MISUMI " + code + " jaw coupling with set screws, 2019 US catalog pp.1116-1117.";
    desc += " d1 is the hub at x = 0. The jaws and the spider are approximate shapes; set screws are not drawn.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let spacer_text = "polyurethane, " + table("spacers", spacer, "color");
    spacer_text += ", " + table("spacers", spacer, "hardness");
    #{ part_number: code, material: "aluminum alloy hubs, polyurethane spacer", surface: "clear anodize",
       spacer: spacer_text, description: desc }
}
fn answer(typ, size, spacer, first, second) {
    let code = typ + size + "-" + spacer + "-" + first[0] + "-" + second[0];
    let one = keyway(typ, first[1]);
    let two = keyway(typ, second[1]);
    let params = #{ part_type: typ, size_no: size, spacer: spacer, bore1: first[0], bore2: second[0],
                    d1: first[1] / 1000.0, d2: second[1] / 1000.0, kb1: one[0], kt1: one[1], kb2: two[0], kt2: two[1] };
    let limit = 1000 * parse_int(table("rules", "two_screws_up_to", "value").to_string());
    let row = typ + size;
    if first[1] <= limit && second[1] <= limit { row += "x2"; }
    #{ configuration: row, parameters: params, properties: properties(code, spacer) }
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.code.to_string().to_upper();
    let number = typ + rest;
    check_shape(rest, number);
    let parts = split_code(number, rest);
    let size = parts[0];
    let spacer = parts[1];
    check_size(number, typ, size);
    check_spacer(number, size, spacer);
    let first = bore(number, typ, size, 0, parts[2]);
    let second = bore(number, typ, size, 1, parts[3]);
    if first[1] > second[1] { refuse_order(number, typ, size, spacer, first[0], second[0]); }
    answer(typ, size, spacer, first, second)
}

fn fields(configuration, parameters) {
    let code = parameters.size_no.to_string() + "-" + parameters.spacer + "-" + parameters.bore1 + "-" + parameters.bore2;
    #{ part_type: parameters.part_type, code: code }
}
