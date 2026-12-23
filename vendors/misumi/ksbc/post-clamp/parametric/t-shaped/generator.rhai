// MISUMI perpendicular post clamps: 2019 US catalog p.2261. The checker gives the same words (src/catalogue.py).
fn listed(items, wanted) {
    for item in items.to_string().split("|") {
        if item != "" && item == wanted { return true; }
    }
    false
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn not_code(number) {
    refuse("invalid", "`" + number + "` is not a MISUMI perpendicular post clamp ordering code");
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn mark(c) { c == " " || c == "-" || c == "_" || c == "/" || c == "." }
fn head(text, count) { text.sub_string(0, count) }
fn last(text) { text.sub_string(text.len() - 1) }
// The D of a slightly different spelling, or "".
fn lead(tail) { tail != "" && (tail.starts_with("0") || mark(head(tail, 1))) }
fn bare(text) {
    let tail = text;
    if tail.ends_with(".0") { tail = head(tail, tail.len() - 2); }
    for i in 0..tail.len() {
        if lead(tail) { tail = tail.sub_string(1); }
    }
    tail
}
fn unmarked(text) {
    let tail = text;
    for i in 0..text.len() {
        if ends_marked(tail) { tail = head(tail, tail.len() - 1); }
    }
    tail
}
fn ends_marked(tail) {
    if tail == "" { return false; }
    let c = last(tail);
    mark(c)
}
fn clear(typ) { typ == "ASBC" || typ == "ASLC" }
// The code a slightly different spelling stands for, or "".
fn near(typ, rest, offered) {
    if !rest.ends_with("ALW") { return sold(typ, rest, bare(rest), "", offered); }
    if !clear(typ) { return ""; }
    let tail = unmarked(head(rest, rest.len() - 3));
    sold(typ, rest, bare(tail), "-ALW", offered)
}
fn sold(typ, rest, d, alt, offered) {
    if !digits(d) { return ""; }
    if !listed(offered, d) { return ""; }
    let meant = typ + d;
    meant += alt;
    let given = typ + rest;
    if meant == given { return ""; }
    meant
}
// The size and the alteration of the text after the type, or refuses.
fn read(typ, fields, offered) {
    let rest = "";
    if fields.joined != () {
        rest = fields.joined.to_string().to_upper();
    } else {
        rest = fields.size_code.to_string().to_upper();
        if fields.alteration != () { rest += "-" + fields.alteration.to_string().to_upper(); }
    }
    let size = rest;
    let alt = "";
    if rest.ends_with("ALW") {
        alt = "ALW";
        size = head(rest, rest.len() - 3);
        if size != "" && mark(last(size)) { size = head(size, size.len() - 1); }
    }
    if !digits(size) || size.starts_with("0") || size.len() > 3 { unread(typ, rest, offered); }
    #{ size: size, alt: alt }
}
fn unread(typ, rest, offered) {
    let meant = near(typ, rest, offered);
    if meant != "" { refuse("invalid", typ + rest + ": did you mean " + meant + "?"); }
        not_code(typ + rest);
}
fn missing(typ, number, size, offered) {
    let why = "is not listed";
    let known = table("sizes", size, "screw_count");
    if known != () { why = "is not offered as " + typ; }
    let text = number + ": D " + size + " " + why;
    text += " (2019 US catalog p.2261); offered: ";
    let sizes = spelled(offered);
    refuse("invalid", text + sizes);
}
fn no_alteration(typ, number, size) {
    let text = number + ": ALW (clear anodize) applies to ASBC and ASLC only (2019 US catalog p.2260); order ";
    text += typ + size;
    refuse("invalid", text);
}
fn checked(typ, size, alt, offered) {
    let number = typ + size;
    if alt != "" { number += "-ALW"; }
    let known = listed(offered, size);
    if !known { missing(typ, number, size, offered); }
    if alt == "" { return number; }
    if !clear(typ) { no_alteration(typ, number, size); }
    number
}
fn description(number, surface) {
    let desc = "MISUMI " + number + " T-shaped perpendicular post clamp, equal diameter, two halves, 2019 US catalog p.2261.";
    desc += " The front half has the N clearance holes, the back half the M threads (cosmetic, on a tap drill the page does not print).";
    desc += " Screws are not modeled. Surface: " + surface + ".";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let offered = table("types", typ, "sizes");
    let got = read(typ, fields, offered);
    let number = checked(typ, got.size, got.alt, offered);
    let surface = table("types", typ, "surface").to_string();
    let make = "CB";
    if table("types", typ, "screws") == "SCB" { make = "SCB"; }
    let screws = make + "5-" + table("sizes", got.size, "screw_length").to_string();
    screws += ", " + table("sizes", got.size, "screw_count").to_string() + " pcs.";
    let params = #{ part_type: typ, size_code: got.size };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: surface, included_screws: screws, description: description(number, surface) };
    #{ configuration: "t-" + got.size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
