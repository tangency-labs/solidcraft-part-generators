// MISUMI universal joints: 2019 US catalog p.1130. The checker gives the same words (src/catalogue.py).
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () || value.to_string() == "" {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn chars(text) {
    let all = [];
    for c in text.split("") { if c != "" { all.push(c); } }
    all
}
fn size_shape(text) {
    let all = chars(text);
    if all.len() < 1 || all.len() > 3 { return false; }
    for c in all {
        if !"0123456789".contains(c) { return false; }
    }
    true
}
fn sizes() { ["10", "12", "14", "16", "20"] }
fn refuse_size(typ, number, size) {
    let bare = size;
    while bare.starts_with("0") { bare = bare.sub_string(1); }
    if sizes().contains(bare) { refuse("invalid", number + ": did you mean " + typ + bare + "?"); }
    let text = number + ": d " + size + " is not listed for " + typ + "; listed: 10, 12, 14, 16, 20";
    refuse("invalid", text + " (2019 US catalog p.1130)");
}
fn refuse_cover(number, size) {
    let text = number + ": the rubber cover is not made here: 2019 US p.1130 prints only its outside diameter KC (";
    text += table("cover", size, "KC").to_string() + " for d " + size + "), not its length or its openings";
    refuse("invalid", text);
}
fn describe(code) {
    let desc = "MISUMI " + code + " universal joint, 2019 US catalog p.1130, drawn straight (0 degrees).";
    desc += " Yokes and cross pins are appearance only. Set screws are not modeled, their tapped holes are.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    desc
}
fn answer(typ, size) {
    let code = typ + size;
    let params = #{ part_type: typ };
    params["d"] = parse_float(cell("sizes", size, "d"));
    params["D"] = parse_float(cell("sizes", size, "D"));
    params["ell"] = parse_float(cell("sizes", size, "ell"));
    params["C"] = parse_float(cell("sizes", size, "C"));
    params["E"] = parse_float(cell("sizes", size, "E"));
    params["b"] = parse_float(cell("sizes", size, "b"));
    params["t"] = parse_float(cell("sizes", size, "t"));
    params["A"] = parse_float(cell("sizes", size, "A"));
    if typ == "UNKW" {
        params["length"] = parse_float(cell("sizes", size, "LD"));
    } else {
        params["length"] = parse_float(cell("sizes", size, "L"));
    }
    let props = #{ part_number: code, material: "SCM415 alloy steel (carburized)", screw_thread: table("sizes", size, "M"),
        description: describe(code) };
    #{ configuration: code, parameters: params, properties: props }
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.code.to_string().to_upper();
    if rest != "" && " -_/.".contains(rest.sub_string(0, 1)) { rest = rest.sub_string(1); }
    let number = typ + rest;
    if !size_shape(rest) {
        refuse("invalid", "`" + number + "` is not a MISUMI universal joints ordering code");
    }
    if !sizes().contains(rest) { refuse_size(typ, number, rest); }
    if typ == "CSC" { refuse_cover(number, rest); }
    answer(typ, rest)
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, code: configuration.sub_string(4) }
}
