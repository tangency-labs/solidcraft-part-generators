// MISUMI motor joint units for AC servo motors: 2019 US catalog p.811. The checker gives the same words (src/catalogue.py).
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
fn value(no, column) { parse_float(table("sizes", no, column).to_string()) }
fn answer(typ, no) {
    let code = typ + no;
    let params = #{ part_type: typ, size_no: no };
    for column in ["d", "B1", "B2", "D1", "D2", "D3", "E", "F", "H1", "H2", "J", "K", "L", "N", "T1", "T2", "W1", "W2", "X1",
                   "X2", "PCD", "d1"] {
        params[column] = value(no, column);
    }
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
