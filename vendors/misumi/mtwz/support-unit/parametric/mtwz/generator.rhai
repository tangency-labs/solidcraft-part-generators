// MISUMI lead screw support unit codes, FA catalog 2019 US pp.822 and 823.
// The two designs carry this same reader; only design_name() differs.
fn bad(message) { refuse("invalid", message); }
fn shape() {
    let text = "pp.822-823: a code is MTWZ, MTWZ-S, MTWZ-CP or MTWZ-LP then Q (8, 10, 12 or 15), with -SET for the support side unit too; ";
    text += "or MTUZ then R (8, 10, 12 or 15)";
    bad(text);
}
fn tnum(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () || value.to_string() == "" {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    num(value)
}
fn num(value) {
    let text = value.to_string();
    if text == "" { return 0.0; }
    parse_float(text)
}
fn size_listed(q) { q in ["8", "10", "12", "15"] }
fn after(text, count) {
    if count >= text.len() { return ""; }
    text.sub_string(count)
}
fn all_digits(text) {
    if text == "" { return false; }
    for ch in text.chars() {
        if !"0123456789".contains(ch.to_string()) { return false; }
    }
    true
}
fn drop_hyphen(text) {
    if text.starts_with("-") { return after(text, 1); }
    text
}
// MTWZ written without one of its hyphens: name the code that was meant
fn meant(code, rest, plates) {
    let plate = "";
    let tail = drop_hyphen(rest);
    for name in plates {
        if plate == "" && tail.starts_with(name) {
            plate = "-" + name;
            let beyond = after(tail, name.len());      // apart: nested it passes SolidCraft's expression depth
            tail = drop_hyphen(beyond);
        }
    }
    let set = "";
    if tail.ends_with("SET") {
        set = "-SET";
        tail = tail.sub_string(0, tail.len() - 3);
        if tail.ends_with("-") { tail = tail.sub_string(0, tail.len() - 1); }
    }
    if !all_digits(tail) { return ""; }
    "MTWZ" + plate + tail + set
}
fn read_support(code, rest) {
    let q = rest;
    let set = false;
    if q.ends_with("-SET") { set = true; q = q.sub_string(0, q.len() - 4); }
    if !all_digits(q) { shape(); }
    if set { bad("p.822: the set with the support side unit is ordered from the fixed side. Write MTWZ" + q + "-SET"); }
    if !size_listed(q) { bad("p.823: R of MTUZ is 8, 10, 12 or 15"); }
    #{ kind: "support", q: q, variant: "N", set: false }
}
fn read_fixed(code, rest) {
    let tail = rest;
    let variant = "N";
    for name in ["-CP", "-LP", "-S"] {
        if variant == "N" && tail.starts_with(name) && !tail.starts_with("-SET") {
            variant = after(name, 1);
            tail = after(tail, name.len());
        }
    }
    let set = false;
    if tail.ends_with("-SET") { set = true; tail = tail.sub_string(0, tail.len() - 4); }
    if !all_digits(tail) { wrong_shape(code, rest); }
    if !size_listed(tail) { bad("p.822: Q of MTWZ is 8, 10, 12 or 15"); }
    if variant == "LP" && tail in ["8", "10"] { no_large(tail, set); }
    #{ kind: "fixed", q: tail, variant: variant, set: set }
}
fn no_large(q, set) {
    let swap = "MTWZ-CP" + q;
    if set { swap += "-SET"; }
    let text = "pp.822-823: the LP plate is printed with its screws 30 below the shaft, which only Q 12 and 15 have, and no ";
    text += "large indicator is listed for Q " + q + ". The compact indicator mount is " + swap;
    bad(text);
}
fn wrong_shape(code, rest) {
    let found = meant(code, rest, ["CP", "LP", "S"]);
    if found != "" && found != code { bad(code + ": did you mean " + found + "?"); }
    shape();
}
fn read_code(code) {
    if code.starts_with("MTUZ") { return read_support(code, after(code, 4)); }
    if !code.starts_with("MTWZ") { shape(); }
    read_fixed(code, after(code, 4))
}
fn put(values, name, value) {
    values[name] = value.to_string();
    values
}
fn unit(q, column) { tnum("units", q, column) }
fn plate_key(variant) {
    if variant == "N" { return "S"; }
    variant
}
fn body_values(values, q) {
    let pairs = [["base_w", "A"], ["top_z", "B"], ["boss_w", "C"], ["hole_f", "F"], ["axis_h", "h"], ["shoulder_h", "J"], ["hole_d", "d"], ["body_l", "L"], ["cap_l", "l"], ["shaft_l1", "l1"], ["plate_r", "R"], ["shaft_e", "E"]];
    for pair in pairs {
        values = put(values, pair[0], unit(q, pair[1]));
    }
    values = put(values, "shaft_q", parse_float(q));
    values = put(values, "tap_z", tnum("units", q, "h") - tnum("units", q, "H"));
    values = put(values, "brg_d", tnum("support", q, "V"));
    values = put(values, "brg_w", tnum("support", q, "U"));
    values = put(values, "far_d", (num(table("approx", "far_bore_ratio", "value")) * tnum("support", q, "V") * 10.0).round() / 10.0);
    values = put(values, "sup_t", tnum("support", q, "T"));
    values = put(values, "sup_n", tnum("support", q, "N"));
    values = put(values, "col_od", tnum("accessory", q, "collar_od"));
    values = put(values, "col_t", tnum("accessory", q, "collar_t"));
    values = put(values, "nut_od", tnum("accessory", q, "spanner"));
    values = put(values, "recess_d", tnum("accessory", q, "spanner") + num(table("approx", "recess_add", "value")));
    values
}
fn plate_top(q, key) {
    let from = table("plates", key, "top_from").to_string();
    if from != "" { return unit(q, from); }
    tnum("plates", key, "bottom") + tnum("plates", key, "height")
}
fn or_column(key, column, q, letter) {
    let text = table("plates", key, column).to_string();
    if text != "" { return parse_float(text); }
    unit(q, letter)
}
fn plate_values(values, q, variant) {
    let key = plate_key(variant);
    let width = tnum("plates", key, "width");
    let radius = tnum("plates", key, "notch_r");
    let pin = tnum("plates", key, "pin_up");
    if pin == 0.0 { pin = 22.0; }
    values = put(values, "plate_w", width);
    values = put(values, "plate_top", plate_top(q, key));
    values = put(values, "notch_r", radius);
    values = put(values, "notch_y", tnum("units", q, "E") / 2.0 + or_column(key, "notch_gap", q, "X") + radius);
    values = put(values, "clamp_z", tnum("units", q, "h") + or_column(key, "clamp_up", q, "G"));
    values = put(values, "pin_z", tnum("units", q, "h") + pin);
    values
}
fn design_values(values, item) {
    values = body_values(values, item.q);
    plate_values(values, item.q, item.variant)
}
fn design_row(item) {
    if item.set { return item.variant + "SET"; }
    item.variant
}
fn resolve(fields) {
    let code = "";
    if fields.dashed != () { code = design_series() + "-" + fields.dashed; } else { code = design_series() + fields.plain; }
    code = code.to_upper();
    let item = read_code(code);
    if item.kind != design_name() { bad("`" + code + "` is not a " + design_series() + " ordering code"); }
    let values = #{ ordering: code };
    values = design_values(values, item);
    let row = design_row(item);
    let description = "MISUMI " + design_series() + " lead screw support unit, Q " + item.q + ". Simplified from the 2019 US catalog; not made or endorsed by MISUMI.";
    #{ configuration: row, parameters: values, properties: #{ part_number: code, description: description } }
}
fn fields(configuration, parameters) {
    let code = parameters.ordering.to_string();
    if code.sub_string(4).starts_with("-") { return #{ dashed: code.sub_string(5) }; }
    #{ plain: code.sub_string(4) }
}
fn design_name() { "fixed" }
fn design_series() { "MTWZ" }
