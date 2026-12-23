// MISUMI round belt pulleys, double groove: 2019 US catalog p.1330. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.1330)" }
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
fn dot_at(all) {
    for i in 0..all.len() { if all[i] == "." { return i; } }
    all.len()
}
// One to three digits, or these, a dot and one or two digits.
fn number_like(text) {
    let all = chars(text);
    let dot = dot_at(all);
    if dot > 3 || !all_digits(all, 0, dot) { return false; }
    if dot == all.len() { return true; }
    all.len() - dot <= 3 && all_digits(all, dot + 1, all.len())
}
fn bore_like(text) { text.starts_with("P") && number_like(text.sub_string(1)) }
fn suffix_like(text) {
    if text == "" || text.len() > 8 { return false; }
    for c in chars(text) { if !("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789".contains(c)) { return false; } }
    true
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
fn unread(typ, number) {
    let text = "`" + number + "` is not a MISUMI round belt pulley ordering code; ";
    text += "write " + typ + "<P.D.>-<R>-P<bore>, such as ";
    text += typ + "30-1.6-P5";
    #{ wrong: text, loose: true }
}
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
// Why the table has no such size, or "" when it has.
fn size_problem(pitch, radius, number) {
    let radii = parts_of(table("lists", "radii", "items"));
    if !radii.contains(radius) {
        let short = short_form(radius);
        if radii.contains(short) { return number + ": write R as " + short + ", as printed " + page(); }
        let text = number + ": R " + radius + " is not listed; listed: ";
        return text + joined(radii) + " " + page();
    }
    let listed = parts_of(table("radii", radius, "pitches"));
    if listed.contains(pitch) { return ""; }
    let short = short_form(pitch);
    if listed.contains(short) { return number + ": write P.D. as " + short + ", as printed " + page(); }
    let text = number + ": P.D. " + pitch + " is not listed for R ";
    text += radius + "; listed: ";
    text += joined(listed) + " " + page();
    let others = parts_of(table("pitches", pitch, "radii"));
    if others.len() == 0 { return text; }
    text += "; P.D. " + pitch + " is listed for R ";
    text + joined(others)
}
// Why the suffix is not offered, or "" when it is.
fn tail_problem(key, tail, number, plain) {
    if tail == "" { return ""; }
    if tail != "DC" {
        let text = number + ": alteration " + tail;
        return text + " is not printed; printed: DC " + page();
    }
    if table("sizes", key, "cut") == "yes" { return ""; }
    let text = number + ": DC is offered for R ";
    text += joined(parts_of(table("lists", "dc_radii", "items")));
    text += " only " + page();
    text + "; without it the code is " + plain
}
// The offered bores of a size in words: "P5 to P12 in 1 mm steps".
fn bores(key) {
    let text = "P" + table("sizes", key, "bore_min").to_string();
    text += " to P" + table("sizes", key, "bore_max").to_string();
    text + " in 1 mm steps "
}
fn offered(key, short) {
    let all = chars(short);
    if !all_digits(all, 0, all.len()) { return false; }
    let bore = parse_float(short);
    bore >= tnum("sizes", key, "bore_min") && bore <= tnum("sizes", key, "bore_max")
}
// Why the bore is not offered, or "" when it is.
fn bore_problem(parts, key, bore, number) {
    let short = short_form(bore);
    if offered(key, short) {
        if short == bore { return ""; }
        return number + ": write the bore as P" + short + ", as printed " + page();
    }
    let text = number + ": bore P" + bore + " is not offered for P.D. ";
    text += parts[0] + " with R " + parts[1];
    text += "; offered: " + bores(key);
    text + page()
}
fn no_bore(key, number) {
    let text = number + ": the bore is missing, " + bores(key);
    text + page()
}
fn well_shaped(parts) {
    let count = parts.len();
    if count < 2 || count > 4 { return false; }
    if !number_like(parts[0]) || !number_like(parts[1]) { return false; }
    if count > 2 && !bore_like(parts[2]) { return false; }
    count < 4 || suffix_like(parts[3])
}
fn bare_bore(parts) {                   // <P.D.>-<R>-<number>...: the P is missing
    if parts.len() < 3 { return false; }
    number_like(parts[0]) && number_like(parts[1]) && number_like(parts[2])
}
// The code after the type as the catalog offers it, or why it does not.
fn reading(typ, rest) {
    let number = typ + rest;
    let parts = rest.split("-");
    let bare = bare_bore(parts);
    if !bare && !well_shaped(parts) { return unread(typ, number); }
    let key = parts[0] + "-" + parts[1];
    let wrong = size_problem(parts[0], parts[1], number);
    if wrong != "" { return no(wrong); }
    if bare { return no(number + ": write the bore with a P, P" + parts[2] + " " + page()); }
    if parts.len() == 2 { return no(no_bore(key, number)); }
    let bore = parts[2].sub_string(1);
    wrong = bore_problem(parts, key, bore, number);
    if wrong != "" { return no(wrong); }
    let tail = "";
    if parts.len() == 4 { tail = parts[3]; }
    let plain = typ + key + "-P" + bore;
    wrong = tail_problem(key, tail, number, plain);
    if wrong != "" { return no(wrong); }
    #{ wrong: (), key: key, pitch: parts[0], radius: parts[1], bore: parse_int(bore), dc: tail == "DC", code: number }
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
fn check_shape(rest, number) {
    let allowed = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ._/-";
    let all = chars(rest);
    let good = all.len() >= 1 && all.len() <= 40;
    for c in all { if !allowed.contains(c) { good = false; } }
    if !good { refuse("invalid", "`" + number + "` is not a MISUMI round belt pulley or idler ordering code"); }
}
// A type that only an alteration example prints: always refused, with the code of the listed type when there is one.
fn refuse_type(typ, rest) {
    let meant = table("types", typ, "meant");
    let text = typ + rest + ": no table lists the type ";
    text += typ + ", only an alteration example prints it ";
    text += page();
    let got = reading(meant, rest);
    if got.wrong == () { text += "; did you mean " + got.code + "?"; }
    refuse("invalid", text);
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
fn rim_of(got) {
    let key = got.key;
    if got.dc { return tnum("cuts", key, "dc_d"); }
    tnum("sizes", key, "rim_d")
}
fn dc_text(got) {
    if got.dc { return "DC"; }
    "NONE"
}
fn values_of(typ, got) {
    #{ part_type: typ, pd_code: got.pitch, r_code: got.radius, bore_code: "" + got.bore, dc_code: dc_text(got),
       bore: got.bore, rim_d: rim_of(got) }
}
fn answer(typ, got) {
    let desc = "MISUMI " + got.code + " double groove round belt pulley, 2019 US catalog p.1330.";
    desc += " Printed sizes; tap drills are approximate, the hub end chamfer and the set screws are not drawn.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let kind = table("types", typ);
    let belt = table("sizes", got.key, "belt").to_string() + " mm";
    let props = #{ part_number: got.code, material: kind.material, surface: kind.surface, round_belt_diameter: belt, description: desc };
    #{ configuration: got.key, parameters: values_of(typ, got), properties: props }
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.code.to_string().to_upper();
    check_shape(rest, typ + rest);
    if table("types", typ, "meant") != typ { refuse_type(typ, rest); }
    let got = reading(typ, rest);
    if got.wrong != () { refuse_reading(typ, rest, got); }
    answer(typ, got)
}

fn fields(configuration, parameters) {
    let code = parameters.pd_code.to_string() + "-" + parameters.r_code + "-P" + parameters.bore_code;
    if parameters.dc_code.to_string() == "DC" { code += "-DC"; }
    #{ part_type: parameters.part_type, code: code }
}
