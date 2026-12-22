fn num(value) {
    if value == () { refuse("invalid", "a table value the reader needs is missing"); }
    if value.to_string() == "" { refuse("invalid", "a table value has no value"); }
    parse_float(value.to_string())
}
// Keep the ordering grammar identical to the independent catalog reader.
// parse_float alone also accepts exponent notation and signed values.
fn digits(text) {
    if text == "" { return false; }
    for ch in text.chars() {
        if !"0123456789".contains(ch.to_string()) { return false; }
    }
    true
}
fn plain(text) { digits(text) && !text.starts_with("0") }
fn height_text(text) {
    let pieces = text.split(".");
    if pieces.len() == 1 { return plain(pieces[0]); }
    if pieces.len() != 2 { return false; }
    plain(pieces[0]) && pieces[1].len() == 1 && digits(pieces[1])
}
fn type_letters(code) {
    let pos = 0;
    for ch in code.chars() {
        if "-0123456789".contains(ch.to_string()) { break; }
        pos += 1;
    }
    code.sub_string(0, pos)
}
// Every SHST design refuses with the same reason: the offered_* tables list the printed types and heights of all of them.
fn offered_type(code) {
    let typ = type_letters(code);
    let mode = table("offered_types", typ, "mode");
    if mode == () { refuse("invalid", typ + " is not a type in the 2019 US p.307 table"); }
    if mode.to_string() == "not_modeled" {
        let page = table("offered_types", typ, "page").to_string();
        refuse("not_modelled", code + ": valid type, not modeled (2019 US p." + page + ")");
    }
    typ
}
fn check_height(typ, size, height) {
    let series = table("offered_types", typ, "series").to_string();
    let values = table("offered_heights", series + "-" + size, "heights");
    if values == () { refuse("invalid", "D must be a size in the 2019 US p.307 table for " + typ); }
    let hs = values.to_string().split("|");
    let mode = table("offered_types", typ, "mode").to_string();
    if mode == "H" {
        let h = parse_float(height);
        let last_index = hs.len()-1;
        let lowest = parse_float(hs[0]);
        let highest = parse_float(hs[last_index]);
        if h < lowest || h > highest {
            refuse("invalid", "H outside the printed configurable range (0.1 mm increments)");
        }
    } else if !hs.contains(height) {
        refuse("invalid", "H must be a printed selectable height for " + typ + size + " in the 2019 US p.307 table");
    }
}
// US p.307: standard slit supports only.
fn resolve(fields) {
    let code = fields.code;
    code.trim();
    code.make_upper();
    code = "SHST" + code;
    if code.starts_with("E-") || code.starts_with("C-") {
        let standard = table("refused", code, "standard");
        let why = "not sold on MISUMI US (2019 US catalog)";
        if standard != () { why += "; US standard code: " + standard.to_string(); }
        refuse("invalid", why);
    }
    let typ = offered_type(code);
    let chunks = code.split("-");
    if chunks.len() != 2 { refuse("invalid", "Order SHST or SHWT type and D, then -H; alterations are not supported"); }
    let size = chunks[0].sub_string(typ.len());
    if !plain(size) || !height_text(chunks[1]) {
        refuse("invalid", "D and H must be plain numbers without signs, exponents or leading zeros; H has at most one decimal digit");
    }
    check_height(typ, size, chunks[1]);
    // The code is offered; exactly one design of this generator draws it.
    if table("types", typ, "mode") == () {
        refuse("not_modelled", code + ": drawn by another design of this generator");
    }
    let params = #{ code: code, shaft_height: chunks[1] };
    params.shaft_d = num(table("sizes", size, "D")).to_string();
    params.foot_length = num(table("sizes", size, "L")).to_string();
    params.top_extra = num(table("sizes", size, "top_extra")).to_string();
    params.depth = num(table("sizes", size, "T")).to_string();
    params.foot_height = num(table("sizes", size, "S")).to_string();
    params.stem_width = num(table("sizes", size, "W")).to_string();
    params.hole_pitch = num(table("sizes", size, "L1")).to_string();
    params.mount_d = num(table("sizes", size, "mount_d")).to_string();
    params.slit_width = num(table("sizes", size, "slit")).to_string();
    params.clamp_offset = num(table("sizes", size, "E")).to_string();
    params.clearance_d = num(table("sizes", size, "d2")).to_string();
    params.counterbore_d = num(table("sizes", size, "d1")).to_string();
    params.counterbore_depth = num(table("sizes", size, "counter_depth")).to_string();
    params.tap_nominal_d = num(table("sizes", size, "screw_d")).to_string();
    let tap_length = num(table("sizes", size, "tap_depth"));
    if table("sizes", size, "tap_mode").to_string() == "through" {
        tap_length = (num(table("sizes", size, "W"))-num(table("sizes", size, "slit")))/2.0+1.0;
    }
    params.tap_length = tap_length.to_string();
    params.slit_below_center = "0";     // the slit ends inside the bore
    // D3 and D4: 4 mm deeper slit, from the bottom of the bore
    let deeper = num(table("sizes", size, "D"))/2.0+4.0;
    if size == "3" || size == "4" { params.slit_below_center = deeper.to_string(); }
    let props = #{ part_number: code, material: table("types",typ,"material"), surface: table("types",typ,"finish"), description: "MISUMI 2019 US p.307. Clamp hardware omitted. https://us.misumi-ec.com/pdf/fa/2019/2019_US_0306.pdf Not made, endorsed or checked by MISUMI." };
    #{ configuration: size.to_string(), parameters: params, properties: props }
}
// The template prints SHST itself.
fn fields(configuration, parameters) {
    let code = parameters.code;
    #{ code: code.sub_string(4) }
}
