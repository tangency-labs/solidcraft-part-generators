// Split enumeration across functions to stay below the host expression depth limit.
fn material_suffixes(prefix, suffix) {
    for material in ["", "M", "HC", "NC"] {
        let candidate = prefix + material;
        if suffix == candidate { return true; }
    }
    false
}
fn known_suffix(suffix) {
    if suffix == () { return true; }
    for preload in ["", "ZF", "Z0", "Z1"] {
        for precision in ["", "C", "H", "P"] {
            let prefix = preload + precision;
            if material_suffixes(prefix, suffix) { return true; }
        }
    }
    false
}
// The suffix without a trailing rails-per-axis numeral (p.78 note 1).
fn without_numeral(suffix) {
    let size = suffix.len();
    while size > 0 && "IVX".contains(suffix.sub_string(size - 1, 1)) { size -= 1; }
    suffix.sub_string(0, size)
}
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    // Numeric table cells already carry a number; preserve its runtime type.
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn resolve(fields) {
    let size = fields.size.to_string();
    let key = size + fields.block_type;
    let length = fields.rail_mm.to_float();
    let count = fields.blocks;
    if count < 1 || count > 4 { refuse("invalid", "supported block count is one to four"); }
    let maximum = tnum("rails", size, "max_len");
    if length > maximum { refuse("invalid", "MGNR" + size + " max single length is " + maximum.to_int().to_string() + " mm"); }
    if length < 30.0 { refuse("invalid", "p.79 table 2-4-1: the shortest MGN rail is 30 mm"); }
    let pitch = tnum("rails", size, "P");
    let end_min = tnum("rails", size, "Es");
    let holes = floor((length-2*end_min)/pitch)+1;
    let end_dist = (length-(holes-1)*pitch)/2;
    // Code matching ignores case, but a text field keeps the case typed.
    let suffix = fields.suffix;
    let ordered = "";
    if suffix != () { suffix = suffix.to_upper(); ordered = suffix; }
    let standard_suffix = known_suffix(suffix);
    let matched = !standard_suffix && known_suffix(without_numeral(suffix));
    if !standard_suffix && (suffix.starts_with("E") || matched) {
        refuse("not_modelled", "p.78 special geometry, accessories and multiple rails are not modeled; a single rail has no symbol");
    }
    if !standard_suffix { refuse("invalid", "p.78 MGN set model-number grammar: unsupported suffix"); }
    if material_suffixes("ZFH", ordered) || material_suffixes("ZFP", ordered) {
        refuse("invalid", "p.81 table 2-4-6: light clearance ZF is offered with normal accuracy C only; order Z0 or Z1 for H and P");
    }
    let bl = tnum("blocks", key, "L");
    if count*bl+(count-1)*10 > length { refuse("invalid", "blocks do not fit on rail (10 mm illustration spacing)"); }
    // Bolt caps come with the rail and have no model-number symbol: an insert option.
    let caps_fitted = 0;
    let order = fields.options;
    if type_of(order) == "map" { if order.caps == true { caps_fitted = 1; } }
    if caps_fitted == 1 && size != "12" && size != "15" { refuse("invalid", "p.82 table 2-4-9 lists bolt caps for MGN12 and MGN15 only"); }
    let params = #{rail_length: length, block_count: count, hole_count: holes, end_distance: end_dist, caps_fitted: caps_fitted};
    let props = #{part_number: "MGN"+key+fields.blocks.to_string()+"R"+fields.rail_mm.to_string()+ordered, description: "HIWIN MGN, G99TE24-2410 pp.78,85,88. Simplified envelope; seal lips and nipple are appearance, approximate; raceways not modeled. Not made, endorsed or checked by HIWIN."};
    #{configuration: key.to_string(), parameters: params, properties: props}
}
