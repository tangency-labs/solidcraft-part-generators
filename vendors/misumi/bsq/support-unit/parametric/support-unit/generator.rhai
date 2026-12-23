// MISUMI square support units, fixed side: 2019 US catalog pp.796-797. The checker gives the same words (src/catalogue.py).
fn digit(c) { "0123456789".contains(c) && c != "" }
fn number_shape(text) {
    let all = [];
    for c in text.split("") { if c != "" { all.push(c); } }
    let n = 0;
    while n < all.len() && digit(all[n]) { n += 1; }
    if n < 1 || n > 4 { return false; }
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
// The No. without leading zeros, with an S added and with its S taken off.
fn near_numbers(no) {
    let bare = no;
    while bare.starts_with("0") { bare = bare.sub_string(1); }
    let others = [bare, bare + "S"];
    if bare.ends_with("S") { others.push(bare.sub_string(0, bare.len() - 1)); }
    others
}
fn refuse_number(typ, number, no, listed) {
    for other in near_numbers(no) {
        if listed.contains(other) {
            let code = typ + other;
            refuse("invalid", number + ": did you mean " + code + "?");
        }
    }
    let series = table("types", typ, "series").to_string();
    let page = if series.starts_with("bsw") { "797" } else { "796" };
    let text = number + ": No. " + no + " is not listed for " + typ + "; listed: ";
    text += joined(listed);
    text += " (2019 US catalog p." + page + ")";
    refuse("invalid", text);
}
fn describe(code) {
    let desc = "MISUMI " + code + " support unit, square, fixed side, 2019 US catalog pp.796-797.";
    desc += " The mounting face is the bottom; the nut is on the far end from the ball screw. Bearings, nut length and cover are approximate.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    desc
}
fn answer(typ, no) {
    let code = typ + no;
    let series = table("types", typ, "series").to_string().to_upper();
    let material = table("types", typ, "material");
    let surface = table("types", typ, "surface");
    let params = #{ part_type: typ, size_no: no };
    let props = #{ part_number: code, material: material, surface: surface, description: describe(code) };
    #{ configuration: series + no, parameters: params, properties: props }
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let no = fields.code.to_string().to_upper();
    let number = typ + no;
    if !number_shape(no) {
        let wrong = "`" + number + "` is not a MISUMI square support units, fixed side, ordering code";
        refuse("invalid", wrong);
    }
    let listed = listed_for(typ);
    if !listed.contains(no) { refuse_number(typ, number, no, listed); }
    answer(typ, no)
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, code: parameters.size_no.to_string() }
}
