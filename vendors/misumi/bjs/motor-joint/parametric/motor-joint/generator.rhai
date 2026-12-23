// MISUMI motor joint units for AC servo motors: 2019 US catalog p.811. The checker gives the same words (src/catalogue.py).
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
fn digit(c) { c != "" && "0123456789".contains(c) }
fn chars(text) {
    let all = [];
    for c in text.split("") { if c != "" { all.push(c); } }
    all
}
fn number_shape(text) {
    let all = chars(text);
    let n = 0;
    while n < all.len() && digit(all[n]) { n += 1; }
    if n < 1 || n > 2 { return false; }
    if n == all.len() { return true; }
    n + 1 == all.len() && "ABC".contains(all[n])
}
fn listed_for(typ) {
    let listed = [];
    for item in table("types", typ, "offered").to_string().split("|") {
        if item != "" && item != "15B" { listed.push(item); }
    }
    listed
}
fn joined(items, between) {
    let text = "";
    for item in items {
        if text != "" { text += between; }
        text += item;
    }
    text
}
fn not_a_code(number) {
    refuse("invalid", "`" + number + "` is not a MISUMI motor joint units ordering code");
}
fn left_out_text() {
    let text = "p.811 prints the width W1 70 for No. 15B, equal to its pilot bore D1 70, which leaves the motor wall no sides ";
    text + "(every other No. has W1 = K, here 82); ask MISUMI for W1"
}
// Printed No. of this type that the text may mean: leading zeros, or the letter is missing.
fn near(typ, no) {
    let bare = no;
    while bare.starts_with("0") { bare = bare.sub_string(1); }
    let listed = listed_for(typ);
    if listed.contains(bare) { return [bare]; }
    let found = [];
    for n in listed {
        if n.sub_string(0, n.len() - 1) == bare { found.push(n); }
    }
    found
}
fn refuse_near(typ, number, found) {
    let codes = [];
    for n in found { codes.push(typ + n); }
    refuse("invalid", number + ": did you mean " + joined(codes, " or ") + "?");
}
fn refuse_number(typ, number, no) {
    if no == "15B" { refuse("invalid", number + ": not made here: " + left_out_text()); }
    if typ == "BJSM" && listed_for("BJS").contains(no) {
        let text = number + ": No. " + no + " is marked * on p.811 and sold as BJS only; the same dimensions: BJS";
        refuse("invalid", text + no);
    }
    let found = near(typ, no);
    if found.len() > 0 { refuse_near(typ, number, found); }
    let text = number + ": No. " + no + " is not listed for " + typ + "; listed: ";
    refuse("invalid", text + joined(listed_for(typ), ", ") + " (2019 US catalog p.811)");
}
fn describe(code) {
    let desc = "MISUMI " + code + " motor joint unit for AC servo motors, 2019 US catalog p.811.";
    desc += " The support unit is on the ball screw side; the motor mounts on the other end. The support unit is its envelope only;";
    desc += " the collar and bearing nut come loose and are not modeled.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    desc
}
fn answer(typ, no) {
    let code = typ + no;
    let params = #{ part_type: typ, size_no: no };
    params["d"] = parse_float(cell("sizes", no, "d"));
    params["B1"] = parse_float(cell("sizes", no, "B1"));
    params["B2"] = parse_float(cell("sizes", no, "B2"));
    params["D1"] = parse_float(cell("sizes", no, "D1"));
    params["D2"] = parse_float(cell("sizes", no, "D2"));
    params["D3"] = parse_float(cell("sizes", no, "D3"));
    params["E"] = parse_float(cell("sizes", no, "E"));
    params["F"] = parse_float(cell("sizes", no, "F"));
    params["H1"] = parse_float(cell("sizes", no, "H1"));
    params["H2"] = parse_float(cell("sizes", no, "H2"));
    params["dim_J"] = parse_float(cell("sizes", no, "J"));
    params["K"] = parse_float(cell("sizes", no, "K"));
    params["L"] = parse_float(cell("sizes", no, "L"));
    params["dim_N"] = parse_float(cell("sizes", no, "N"));
    params["T1"] = parse_float(cell("sizes", no, "T1"));
    params["T2"] = parse_float(cell("sizes", no, "T2"));
    params["W1"] = parse_float(cell("sizes", no, "W1"));
    params["W2"] = parse_float(cell("sizes", no, "W2"));
    params["X1"] = parse_float(cell("sizes", no, "X1"));
    params["X2"] = parse_float(cell("sizes", no, "X2"));
    params["PCD"] = parse_float(cell("sizes", no, "PCD"));
    params["d1"] = parse_float(cell("sizes", no, "d1"));
    let surface = table("types", typ, "surface").to_string() + " frame; " + table("types", typ, "unit_surface").to_string();
    let props = #{ part_number: code, material: table("types", typ, "material"), surface: surface + " support unit",
        motor_thread: table("sizes", no, "M2"), description: describe(code) };
    #{ configuration: no, parameters: params, properties: props }
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.code.to_string().to_upper();
    if rest != "" && " -_/.".contains(rest.sub_string(0, 1)) { rest = rest.sub_string(1); }
    let number = typ + rest;
    if typ == "BJS" && rest.starts_with("M") && listed_for("BJSM").contains(rest.sub_string(1)) {
        refuse("invalid", number + ": did you mean BJSM" + rest.sub_string(1) + "?");
    }
    if !number_shape(rest) { not_a_code(number); }
    if !listed_for(typ).contains(rest) { refuse_number(typ, number, rest); }
    answer(typ, rest)
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, code: parameters.size_no.to_string() }
}
