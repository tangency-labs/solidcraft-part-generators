// MISUMI rigid couplings CPRC and CPRSC (clamping): 2019 US catalog p.1125. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.1125)" }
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
// Digits, or digits, a dot and one or two digits, the whole part at most two.
fn number_like(text) {
    let all = chars(text);
    let dot = dot_at(all);
    if dot > 2 || !all_digits(all, 0, dot) { return false; }
    if dot == all.len() { return true; }
    all.len() - dot <= 3 && all_digits(all, dot + 1, all.len())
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
// A refusal is a map with `wrong` (the message) and `loose` (one more hyphen may make it a real code).
fn no(text) { #{ wrong: text, loose: false } }
fn loose(text) { #{ wrong: text, loose: true } }
// "8.0" and "08" written as printed: "8".
fn short_form(field) {
    let all = chars(field);
    let end = all.len();
    if dot_at(all) < end {
        while end > 0 && all[end - 1] == "0" { end = end - 1; }
        if end > 0 && all[end - 1] == "." { end = end - 1; }
    }
    let start = 0;
    while start < end && all[start] == "0" { start += 1; }
    let text = "";
    for i in start..end { text += all[i]; }
    text
}
fn wrong_bore(typ, size, letter, field, number) {
    let listed = parts_of(table("sizes", size, "bores"));
    let short = short_form(field);
    if listed.contains(short) {
        let text = number + ": write " + letter + " as " + short;
        return no(text + ", as printed " + page());
    }
    let text = number + ": bore " + letter + " " + field + " mm is not listed for " + typ;
    text += size + "; listed: ";
    text += joined(listed);
    no(text + " " + page())
}
fn shaped(parts) {
    if parts.len() != 3 { return false; }
    if parts[0].len() != 2 || !all_digits(chars(parts[0]), 0, 2) { return false; }
    number_like(parts[1]) && number_like(parts[2])
}
fn plain_type(typ) {
    let text = "";
    for c in chars(typ) { if c != "S" { text += c; } }
    text
}
// The same size in the aluminum type, when the stainless one does not offer it.
fn aluminum_offer(typ, size, first, second) {
    let other = plain_type(typ);
    if other == typ || !parts_of(table("types", other, "sizes")).contains(size) { return ""; }
    let listed = parts_of(table("sizes", size, "bores"));
    if !listed.contains(first) || !listed.contains(second) { return ""; }
    if parse_int(first) > parse_int(second) { return ""; }
    let text = "; " + other + size + "-" + first + "-" + second;
    text + " is offered in " + table("types", other, "material")
}
fn unlisted_size(typ, size, first, second, number) {
    let listed = parts_of(table("types", typ, "sizes"));
    let other = plain_type(typ);
    if other != typ && parts_of(table("types", other, "sizes")).contains(size) {
        let text = number + ": " + typ + " is not available for D " + size + " " + page();
        text += "; listed: ";
        text += joined(listed);
        return no(text + aluminum_offer(typ, size, first, second));
    }
    let text = number + ": D " + size + " is not listed for " + typ + "; listed: ";
    text += joined(listed);
    no(text + " " + page())
}
// The code after the type as the catalog offers it, or why it does not.
fn reading(typ, rest) {
    let number = typ + rest;
    let parts = rest.split("-");
    if !shaped(parts) {
        let text = "`" + number + "` is not a MISUMI rigid coupling ordering code; ";
        return loose(text + "write " + typ + "<D>-<d1>-<d2>, such as " + typ + "25-8-10");
    }
    let size = parts[0];
    if !parts_of(table("types", typ, "sizes")).contains(size) {
        return unlisted_size(typ, size, parts[1], parts[2], number);
    }
    let listed = parts_of(table("sizes", size, "bores"));
    if !listed.contains(parts[1]) { return wrong_bore(typ, size, "d1", parts[1], number); }
    if !listed.contains(parts[2]) { return wrong_bore(typ, size, "d2", parts[2], number); }
    let d1 = parse_int(parts[1]);
    let d2 = parse_int(parts[2]);
    if d1 > d2 {
        let text = number + ": the smaller bore comes first (d1 ≤ d2): did you mean ";
        text += typ + size + "-";
        text += parts[2] + "-" + parts[1];
        return no(text + "?");
    }
    #{ wrong: (), size: size, d1: d1, d2: d2 }
}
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
// The groove opposite the slit: scaled from the drawing against D (the row) and against d2, the smaller, in 0.1 mm.
fn relief_of(size, d2) {
    let by_bore = d2 * 10 * table("figure", "clamp_relief", "value") / table("figure", "clamp_d2", "value");
    let by_size = table("sizes", size, "relief_tenths");
    if by_bore < by_size { return by_bore / 10.0; }
    by_size / 10.0
}
fn values_of(typ, got) {
    let stepped = 0;
    if got.d2 > got.d1 { stepped = 1; }
    #{ part_type: typ, size_code: got.size, d1_code: "" + got.d1, d2_code: "" + got.d2,
       d1: got.d1, d2: got.d2, stepped: stepped, relief: relief_of(got.size, got.d2) }
}
fn answer(typ, got) {
    let code = typ + got.size + "-" + got.d1 + "-" + got.d2;
    let desc = "MISUMI " + code + " rigid clamping coupling, 2019 US catalog p.1125.";
    desc += " d1 is the end at x = 0. The chamfers, slit width and groove are approximate; the counterbores for the screw heads and the screws are not modeled.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: code, material: material_of(typ), description: desc };
    #{ configuration: got.size, parameters: values_of(typ, got), properties: props }
}
fn material_of(typ) {
    let text = table("types", typ, "material").to_string();
    let finish = table("types", typ, "finish").to_string();
    if finish != "none stated" { text += ", " + finish; }
    text
}
fn check_shape(rest, number) {
    let allowed = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ._/-";
    let all = chars(rest);
    let good = all.len() >= 1 && all.len() <= 40;
    for c in all { if !allowed.contains(c) { good = false; } }
    if !good {
        let text = "`" + number + "` is not a MISUMI rigid coupling ordering code";
        refuse("invalid", text);
    }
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
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.code.to_string().to_upper();
    let number = typ + rest;
    check_shape(rest, number);
    if table("types", typ, "design") != "clamp" {
        // the other design has the real reason: this shape of message is the one SolidCraft passes over
        refuse("invalid", "`" + number + "` is not a clamping coupling ordering code");
    }
    let got = reading(typ, rest);
    if got.wrong != () { refuse_reading(typ, rest, got); }
    answer(typ, got)
}

fn fields(configuration, parameters) {
    let code = parameters.size_code.to_string() + "-" + parameters.d1_code + "-" + parameters.d2_code;
    #{ part_type: parameters.part_type, code: code }
}
