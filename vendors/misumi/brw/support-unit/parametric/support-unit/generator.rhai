// MISUMI round support units: 2019 US catalog p.802 and pp.808-809. The checker gives the same words (src/catalogue.py).
fn digit(c) { "0123456789".contains(c) && c != "" }
fn number_shape(text) {
    let all = [];
    for c in text.split("") { if c != "" { all.push(c); } }
    let n = 0;
    while n < all.len() && digit(all[n]) { n += 1; }
    if n < 1 || n > 3 { return false; }
    n == all.len() || (n + 1 == all.len() && all[n] == "S")
}
fn joined(items) {
    let text = "";
    for item in items {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn listed_for(typ) {
    let listed = [];
    for item in table("types", typ, "listed").to_string().split("|") {
        if item != "" { listed.push(item); }
    }
    listed
}
fn left_out(typ, no) { typ == "C-BRW" && (no == "15" || no == "15S" || no == "20") }
fn why_left_out(no) {
    if no == "20" {
        let text = "p.808 prints the pilot D 50 for No. 20, but C-BUR20 (p.809) and BRW20 (p.800) print 57 on the same flange; ";
        return text + "ask MISUMI for the diameter";
    }
    let text = "p.808 prints the pilot D 57 for No. 15S and 15, wider than the flange width B 52 that the drawing shows around it; ";
    text + "ask MISUMI for the diameter"
}
// The No. without leading zeros, with an S added and with its S taken off.
fn near_numbers(no) {
    let bare = no;
    while bare.starts_with("0") { bare = bare.sub_string(1); }
    let others = [bare, bare + "S"];
    if bare.ends_with("S") { others.push(bare.sub_string(0, bare.len() - 1)); }
    others
}
fn page_of(series) {
    if series == "brw" { return "808"; }
    if series == "cbur" { return "809"; }
    "802"
}
fn refuse_number(typ, number, no, suffix) {
    let listed = listed_for(typ);
    for other in near_numbers(no) {
        if listed.contains(other) && !left_out(typ, other) {
            let code = typ + other + suffix;
            refuse("invalid", number + ": did you mean " + code + "?");
        }
    }
    let series = table("types", typ, "series").to_string();
    let text = number + ": No. " + no + " is not listed for " + typ + "; listed: ";
    text += joined(listed);
    text += " (2019 US catalog p." + page_of(series) + ")";
    refuse("invalid", text);
}
fn not_a_code(number) {
    refuse("invalid", "`" + number + "` is not a MISUMI round support units ordering code");
}
fn refuse_type(typ, number, rest) {
    if typ == "CBRW" || typ == "CBUR" {
        let meant = "C-" + typ.sub_string(1) + rest;
        refuse("invalid", number + ": did you mean " + meant + "?");
    }
}
// "10SET" and "10 SET" lack the hyphen of "10-SET".
fn refuse_loose_set(typ, number, rest) {
    if !rest.ends_with("SET") { return; }
    let head = rest.sub_string(0, rest.len() - 3);
    if head.ends_with(" ") || head.ends_with(".") || head.ends_with("_") || head.ends_with("/") {
        head = head.sub_string(0, head.len() - 1);
    }
    if number_shape(head) {
        let meant = typ + head + "-SET";
        refuse("invalid", number + ": did you mean " + meant + "?");
    }
}
fn describe(code) {
    let desc = "MISUMI " + code + " support unit, round, 2019 US catalog p.802 and pp.808-809.";
    desc += " The pilot end faces the ball screw. Bearings, seal, cover, collar and nut sizes are approximate.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    desc
}
fn configuration(typ, no, suffix) {
    let series = table("types", typ, "series").to_string();
    if series == "bur" || series == "btr" { return series.to_upper() + no; }
    typ + no + suffix
}
fn answer(typ, no, suffix) {
    let code = typ + no + suffix;
    let material = table("types", typ, "material");
    let surface = table("types", typ, "surface");
    let params = #{ part_type: typ, size_no: no + suffix };
    let props = #{ part_number: code, material: material, surface: surface, description: describe(code) };
    #{ configuration: configuration(typ, no, suffix), parameters: params, properties: props }
}
fn made(typ, number, no, suffix) {
    if !listed_for(typ).contains(no) { refuse_number(typ, number, no, suffix); }
    if left_out(typ, no) {
        refuse("invalid", number + ": not made here: " + why_left_out(no));
    }
    answer(typ, no, suffix)
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.code.to_string().to_upper();
    let number = typ + rest;
    refuse_type(typ, number, rest);
    refuse_loose_set(typ, number, rest);
    let suffix = if rest.ends_with("-SET") { "-SET" } else { "" };
    let no = rest.sub_string(0, rest.len() - suffix.len());
    if !number_shape(no) { not_a_code(number); }
    if suffix != "" && typ != "C-BRW" {
        refuse("invalid", number + ": only C-BRW is sold as a -SET (2019 US catalog p.809)");
    }
    made(typ, number, no, suffix)
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, code: parameters.size_no.to_string() }
}
