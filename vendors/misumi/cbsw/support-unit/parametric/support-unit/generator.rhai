// MISUMI C-BSW and C-BUN square support units: 2019 US catalog pp.804-805. The checker gives the same words (src/catalogue.py).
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
fn uneven(no) { table("sets", no, "level").to_string() == "no" }
// The SET table names a support unit whose bore axis is not as high as that of the fixed unit.
fn refuse_uneven(number, no) {
    let high = table("sets", no, "fixed_h").to_string();
    let text = number + ": not made here: the SET table pairs it with C-BUN";
    text += table("sets", no, "support").to_string();
    text += ", whose bore axis is " + table("sets", no, "support_h").to_string();
    text += " mm above the base, not " + high;
    text += " mm (2019 US catalog pp.804-805); C-BSW" + no + " and C-BUN";
    text += table("sets", no, "near").to_string();
    text += " (" + high + " mm) can be inserted one by one; ask MISUMI about the SET";
    refuse("invalid", text);
}
// The No. without leading zeros, with an S added and with its S taken off.
fn near_numbers(no) {
    let bare = no;
    while bare.starts_with("0") { bare = bare.sub_string(1); }
    let others = [bare, bare + "S"];
    if bare.ends_with("S") { others.push(bare.sub_string(0, bare.len() - 1)); }
    others
}
fn made(listed, other, suffix) {
    if !listed.contains(other) { return false; }
    suffix == "" || !uneven(other)
}
fn refuse_number(typ, number, no, suffix) {
    let listed = listed_for(typ);
    for other in near_numbers(no) {
        if made(listed, other, suffix) {
            let code = typ + other + suffix;
            refuse("invalid", number + ": did you mean " + code + "?");
        }
    }
    let text = number + ": No. " + no + " is not listed for " + typ + "; listed: ";
    text += joined(listed);
    text += " (2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    refuse("invalid", text);
}
fn not_a_code(number) {
    refuse("invalid", "`" + number + "` is not a MISUMI C-BSW and C-BUN square support units ordering code");
}
fn refuse_type(typ, number, rest) {
    if typ == "CBSW" || typ == "CBUN" {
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
fn describe(typ, code, suffix) {
    let desc = "MISUMI " + code;
    desc += if typ == "C-BUN" { " support unit, support side, square" } else { " support unit, fixed side, square" };
    if suffix != "" { desc += ", with its support side unit, set 100 mm apart (chosen, not printed)"; }
    desc += ", 2019 US catalog pp.804-805. The mounting face is the bottom.";
    if typ == "C-BSW" { desc += " The nut is on the end away from the ball screw. Bearings, seal, cover and nut outline are scaled from the drawing, approximate."; }
    if typ == "C-BUN" { desc += " The bearing width is scaled from the drawing, approximate."; }
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    desc
}
fn answer(typ, no, suffix) {
    let code = typ + no + suffix;
    let material = table("types", typ, "material");
    let surface = table("types", typ, "surface");
    let params = #{ part_type: typ, size_no: no + suffix };
    let props = #{ part_number: code, material: material, surface: surface, description: describe(typ, code, suffix) };
    #{ configuration: code, parameters: params, properties: props }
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
    if suffix != "" && typ != "C-BSW" {
        refuse("invalid", number + ": only C-BSW is sold as a -SET (2019 US catalog p.805)");
    }
    if !listed_for(typ).contains(no) { refuse_number(typ, number, no, suffix); }
    if suffix != "" && uneven(no) { refuse_uneven(number, no); }
    answer(typ, no, suffix)
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, code: parameters.size_no.to_string() }
}
