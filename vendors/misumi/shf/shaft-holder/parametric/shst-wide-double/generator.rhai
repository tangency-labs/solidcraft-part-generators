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
fn height_text(text) {
    let pieces = text.split(".");
    if pieces.len() == 1 { return digits(pieces[0]); }
    if pieces.len() != 2 { return false; }
    digits(pieces[0]) && pieces[1].len() == 1 && digits(pieces[1])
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
    for other in ["SHWT", "SHA", "SHF", "SHT", "SHPT", "SHSTBK", "SHSTMK", "SHSTSK"] {
        if code.starts_with(other) { refuse("unsupported", code + ": valid type, not modeled"); }
    }
    let chunks = code.split("-");
    if chunks.len() != 2 { refuse("invalid", "Use type+D-H; no alterations supported"); }
    let typ = "";
    for candidate in ["SHSTBN","SHSTMN","SHSTSN","SHSTAN"] {
        if chunks[0].starts_with(candidate) { typ = candidate; break; }
    }
    if typ == "" { refuse("unsupported", code + ": valid type, not modeled"); }
    let size = chunks[0].sub_string(typ.len());
    if !digits(size) || !height_text(chunks[1]) {
        refuse("invalid", "Use integer D and H with at most one decimal digit; no signs or exponents");
    }
    let values = table("sizes", size, "heights");
    if values == () { refuse("invalid", "D must be a size in the 2019 US p.307 table"); }
    if num(table("sizes", size, "D")) < 30 { refuse("unsupported", "different wide topology"); }
    let h = parse_float(chunks[1]);
    let hs = values.to_string().split("|");
    let mode = table("types", typ, "mode");
    if mode.to_string() == "H" {
        let first_height = parse_float(hs[0]);
        let last_index = hs.len()-1;
        let last_height = parse_float(hs[last_index]);
        let tenths = h*10.0;
        let rounded = round(tenths);
        let fraction = abs(tenths-rounded);
        let outside = h < first_height || h > last_height;
        if outside || fraction > 0.000001 {
            refuse("invalid", "H outside printed range or 0.1 mm increments");
        }
    } else {
        let valid = false;
        for value in hs { if h == parse_float(value) { valid = true; } }
        if !valid { refuse("invalid", "H must be a printed selectable height"); }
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
    params.slit_extension = "0";
    if size == "3" || size == "4" { params.slit_extension = "4"; }
    params.station_x = (num(table("sizes", size, "T"))/4.0).to_string();
    params.station2_x = (num(table("sizes", size, "T"))*0.75).to_string();
    let props = #{ part_number: code, material: table("types",typ,"material"), surface: table("types",typ,"finish"), description: "MISUMI 2019 US p.307. Clamp hardware omitted. https://us.misumi-ec.com/pdf/fa/2019/2019_US_0306.pdf Not made, endorsed or checked by MISUMI." };
    #{ configuration: size.to_string(), parameters: params, properties: props }
}
fn fields(configuration, parameters) { #{ code: parameters.code } }
