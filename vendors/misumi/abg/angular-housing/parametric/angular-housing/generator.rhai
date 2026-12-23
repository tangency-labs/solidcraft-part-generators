// ABGCB and ABGC angular contact bearings with housings: MISUMI 2019 US catalog p.1014 and p.1015.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn letters(text) {
    if text == "" || text.len() > 4 { return false; }
    for c in text.split("") { if c != "" && !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(c)) { return false; } }
    true
}
fn shaped(number, cover, length) {      // the template also takes other text, so the shape is checked here
    if !digits(number) || number.len() != 4 { return false; }
    if !letters(cover) { return false; }
    digits(length) && length.len() < 5 && !length.starts_with("0")
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn whole(value) { value.to_int().to_string() }
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, number, cover, length) {
    let name = typ + number + "-" + cover + "-" + length;
    let page = "(2019 US catalog p.1014)";
    if table("sizes", number, "L_short") == () {
        let text = name + ": bearing No. " + number;
        text += " is not listed " + page;
        return text + "; listed: " + spelled(table("lists", "numbers", "items"));
    }
    if cover != "N" && cover != "S" && cover != "R" {
        let text = name + ": cover selection " + cover;
        return text + " is not printed " + page + "; printed: N, S, R";
    }
    let short = tnum("sizes", number, "L_short");
    let long = tnum("sizes", number, "L_long");
    let value = parse_float(length);
    let near = long;
    if 2.0 * value <= short + long { near = short; }
    if cover == "R" && tnum("sizes", number, "Rb") < tnum("sizes", number, "collar_od") {
        return clash(typ, number, name, near);
    }
    if value != short && value != long {
        let text = name + ": L " + length + " mm is not offered for No. ";
        text += number + " " + page;
        text += "; offered: " + whole(short) + " or " + whole(long);
        text += "; did you mean " + typ + number;
        return text + "-" + cover + "-" + whole(near) + "?";
    }
    ""
}
fn clash(typ, number, name, near) {
    let text = name + ": not made, two sizes on p.1015 cannot both hold: the R cover bore Rb ";
    text += whole(tnum("sizes", number, "Rb"));
    text += " mm is smaller than the collar outer diameter ";
    text += whole(tnum("sizes", number, "collar_od"));
    text += " mm that passes through it (2019 US catalog p.1015); covers N and S are offered, such as ";
    text += typ + number;
    text + "-N-" + whole(near)
}
fn is_code(typ, rest) {                 // rest: <No>-<cover>-<L>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 3 { return false; }
    if !shaped(parts[0], parts[1], parts[2]) { return false; }
    problem(typ, parts[0], parts[1], parts[2]) == ""
}
fn suggest(typ, tail) {                 // not written as printed: names every real code with one more hyphen; always refuses
    let rest = tail;
    if tail.starts_with("-") || tail.starts_with(".") { rest = tail.sub_string(1); }    // the separator after the type
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" {
        let text = "`" + typ + rest + "` is not a MISUMI ABGCB and ABGC angular contact bearings with housings";
        refuse("invalid", text + " ordering code");
    }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn selection(cover) {
    if cover == "S" { return "oil seal cover (the seal is not modeled)"; }
    if cover == "R" { return "O-ring cover (the O-ring is not modeled)"; }
    "standard cover"
}
fn describe(number, part, cover, length) {
    let text = "MISUMI " + number + " angular contact bearings with housing, back-to-back pair and deep groove bearing, ";
    text += selection(cover) + " on the angular end, L " + length + " mm, 2019 US catalog p.1014-1015.";
    text += " Bearings are plain rings; cover screws, oil seal and O-ring are not modeled.";
    text += " The cover screw holes are plain holes at the thread's nominal size, their depth scaled from the drawing, not printed";
    text += " (shallower than the supplied screws reach).";
    if cover == "S" { text += " The depth of the recess in the cover's inner face is scaled from the drawing."; }
    if cover == "R" { text += " The place of the O-ring groove along the axis is scaled from the drawing."; }
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let number = fields.number.to_string();
    let cover = fields.cover.to_string().to_upper();
    let length = fields.length.to_string();
    if !shaped(number, cover, length) {
        let rest = number + "-" + cover;
        rest += "-" + length;
        suggest(typ, rest.to_upper());
    }
    let wrong = problem(typ, number, cover, length);
    if wrong != "" { refuse("invalid", wrong); }
    build(typ, number, cover, length)
}
fn build(typ, number, cover, length) {
    let value = parse_float(length);
    let column = "tap_long";
    if value == tnum("sizes", number, "L_short") { column = "tap_short"; }
    let depth = tnum("sizes", number, column);
    let flags = [0, 0, 0];
    if cover == "N" { flags[0] = 1; }
    if cover == "S" { flags[1] = 1; }
    if cover == "R" { flags[2] = 1; }
    let code = typ + number + "-" + cover + "-" + length;
    let params = #{ part_type: typ, bearing_no: number, cover: cover, length: value, tap_depth: depth, cover_n: flags[0], cover_s: flags[1], cover_r: flags[2] };
    let kind = table("types", typ);
    let desc = describe(code, typ, cover, length);
    let props = #{ part_number: code, material: kind.material, surface: kind.surface, screws: kind.screws, description: desc };
    #{ configuration: "N" + number, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let length = parameters.length.to_string().split(".")[0].split(" ")[0];
    #{ part_type: parameters.part_type, number: parameters.bearing_no, cover: parameters.cover, length: length }
}
