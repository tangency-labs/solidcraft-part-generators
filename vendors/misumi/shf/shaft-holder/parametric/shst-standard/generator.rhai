fn num(value) {
    if value == () { refuse("invalid", "a table value the reader needs is missing"); }
    if value.to_string() == "" { refuse("invalid", "a table value has no value"); }
    parse_float(value.to_string())
}
// US p.307: standard slit supports only.
fn resolve(fields) {
    let code = fields.code.to_upper();
    if code.starts_with("E-") || code.starts_with("C-") {
        let standard = table("refused", code, "standard");
        let why = "not sold on MISUMI US (2019 US catalogue)";
        if standard != () { why += "; US standard code: " + standard.to_string(); }
        refuse("invalid", why);
    }
    for other in ["SHWT", "SHA", "SHF", "SHT", "SHPT", "SHSTBN", "SHSTMN", "SHSTSN", "SHSTAN", "SHSTBK", "SHSTMK", "SHSTSK"] {
        if code.starts_with(other) { refuse("unsupported", "valid type, not modeled"); }
    }
    let chunks = code.split("-");
    if chunks.len() != 2 { refuse("invalid", "Use type+D-H; no alterations supported"); }
    let typ = "";
    for candidate in ["SHSTBH","SHSTMH","SHSTSH","SHSTAH","SHSTDH","SHSTB","SHSTM","SHSTS","SHSTA","SHSTD"] {
        if chunks[0].starts_with(candidate) { typ = candidate; break; }
    }
    if typ == "" { refuse("unsupported", "valid type, not modeled"); }
    let size = chunks[0].sub_string(typ.len());
    let values = table("sizes", size, "heights");
    if values == () { refuse("invalid", "D must be a size in the 2019 US p.307 table"); }
    let h = parse_float(chunks[1]);
    let hs = values.to_string().split("|");
    let mode = table("types", typ, "mode");
    if mode == "H" {
        if h < parse_float(hs[0]) || h > parse_float(hs[hs.len()-1]) || abs(h*10.0-round(h*10.0)) > 0.000001 {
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
    params.slit_extension = "0";
    if size == "3" || size == "4" { params.slit_extension = "4"; }
    let props = #{ part_number: code, material: table("types",typ,"material"), surface: table("types",typ,"finish"), description: "MISUMI 2019 US p.307. Clamp hardware omitted. https://us.misumi-ec.com/pdf/fa/2019/2019_US_0306.pdf Not made, endorsed or checked by MISUMI." };
    #{ configuration: size.to_string(), parameters: params, properties: props }
}
fn fields(configuration, parameters) { #{ code: parameters.code } }
