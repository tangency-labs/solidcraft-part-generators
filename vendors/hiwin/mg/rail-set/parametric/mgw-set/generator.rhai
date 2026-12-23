// MGW model numbers (G99TE24-2410 p.78). A refusal names the first rule the code breaks and, where one exists, the code to order.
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
// The first broken rule is the one reported; later corrections still go into the suggested code.
fn broken(state, kind, message) {
    if state.message == "" { state.kind = kind; state.message = message; }
    state
}
// The suffix without a trailing rails-per-axis numeral (p.78 note 1).
fn without_numeral(suffix) {
    let size = suffix.len();
    while size > 0 && "IVX".contains(suffix.sub_string(size - 1, 1)) { size -= 1; }
    suffix.sub_string(0, size)
}
fn read_material(rest) {
    for material in ["HC", "NC", "M"] {
        if rest.ends_with(material) { return material; }
    }
    ""
}
fn read_preload(rest) {
    for preload in ["ZF", "Z0", "Z1"] {
        if rest.starts_with(preload) { return preload; }
    }
    ""
}
// Special rail E, preload, accuracy, material, rails per axis, accessories, in the printed order.
fn read_suffix(typed) {
    let special = false;
    let rest = typed;
    if rest.contains("+") {
        let parts = rest.split("+");
        rest = parts[0];
        special = true;
    }
    if rest.starts_with("E") { special = true; rest = rest.sub_string(1, rest.len() - 1); }
    let bare = without_numeral(rest);
    if bare != rest { special = true; rest = bare; }
    let preload = read_preload(rest);
    let used = preload.len();
    rest = rest.sub_string(used, rest.len() - used);
    let material = read_material(rest);
    let left = rest.len() - material.len();
    let accuracy = rest.sub_string(0, left);
    let known = false;
    for letter in ["", "C", "H", "P"] { if accuracy == letter { known = true; } }
    #{special: special, preload: preload, accuracy: accuracy, material: material, known: known}
}
fn check_block(state, size) {
    if table("blocks", size + state.block, "L") == () {
        state = broken(state, "invalid", "p.89 table 2-4-19 (2) lists MGW" + size + " with the standard block C only");
        state.block = "C";
    }
    if state.count < 1 || state.count > 4 {
        state = broken(state, "invalid", "supported block count is one to four");
        if state.count < 1 { state.count = 1; } else { state.count = 4; }
    }
    state
}
fn check_suffix(state, size) {
    if state.accuracy != "" && state.accuracy != "C" && state.preload == "ZF" {
        state = broken(state, "invalid", "p.81 table 2-4-6: light clearance ZF is offered with normal accuracy C only");
        state.preload = "Z0";
    }
    if state.preload == "Z1" && (size == "2" || size == "3") {
        state = broken(state, "invalid", "p.78 note 7: preload Z1 is unavailable for MGW2 and MGW3");
        state.preload = "Z0";
    }
    let steel = table("rails", size, "steel");
    if steel == "stainless" && state.material != "M" {
        state = broken(state, "invalid", "p.85 note 6: MGWR" + size + " is only supplied with stainless steel M");
        state.material = "M";
    }
    if steel == "carbon" && state.material == "M" {
        state = broken(state, "invalid", "p.85 note 5: MGWR" + size + " is only supplied with carbon steel");
        state.material = "";
    }
    state
}
fn longest_rail(size, material) {
    // p.85 note 8: the table's 600 mm of MGWR7 is the stainless rail; carbon steel goes to 2000 mm.
    if material != "M" && table("rails", size, "max_len_carbon") != () { return tnum("rails", size, "max_len_carbon"); }
    tnum("rails", size, "max_len")
}
fn check_length(state, size) {
    let maximum = longest_rail(size, state.material).to_int();
    if state.length > maximum {
        let what = "p.85 table 2-4-15: MGWR" + size;
        if size == "7" && state.material == "M" { what += " in stainless steel (note 8)"; }
        state = broken(state, "invalid", what + " max single length is " + maximum.to_string() + " mm");
        state.length = maximum;
    }
    if state.length < 40 {
        state = broken(state, "invalid", "p.79 table 2-4-1: the shortest MGW rail is 40 mm");
        state.length = 40;
    }
    let row = tnum("blocks", size + state.block, "L") * state.count;
    row += (state.count - 1) * 10;
    if row > state.length {
        state = broken(state, "invalid", "blocks do not fit on rail (10 mm illustration spacing)");
        state.length = ceil(row).to_int();
    }
    state
}
fn code_of(state, size) {
    let code = "MGW" + size + state.block;
    code += state.count.to_string() + "R";
    code += state.length.to_string() + state.preload;
    code += state.accuracy + state.material;
    code
}
fn wants_caps(order) {
    if type_of(order) == "map" { if order.caps == true { return 1; } }
    0
}
fn resolve(fields) {
    let size = fields.size.to_string();
    if table("rails", size, "P") == () {
        refuse("invalid", "p.89 table 2-4-19 (2) has no dimensions for MGW" + size + ": the sizes are 2, 3, 7, 9, 12, 14 and 15");
    }
    // Code matching ignores case, but a text field keeps the case typed.
    let typed = "";
    if fields.suffix != () { typed = fields.suffix; typed = typed.to_upper(); }
    let state = read_suffix(typed);
    if !state.known { refuse("invalid", "p.78 MGW set model-number grammar: unsupported suffix"); }
    state.kind = "";
    state.message = "";
    state.block = fields.block_type;
    state.count = fields.blocks;
    state.length = fields.rail_mm;
    if state.special || fields.special_block == true {
        state = broken(state, "not_modelled", "p.78 special geometry, accessories and multiple rails are not modeled; a single rail has no symbol");
    }
    state = check_block(state, size);
    state = check_suffix(state, size);
    state = check_length(state, size);
    let code = code_of(state, size);
    if state.message != "" { refuse(state.kind, state.message + "; order " + code); }
    // Bolt caps come with the rail and have no model-number symbol: an insert option.
    let caps_fitted = wants_caps(fields.options);
    if caps_fitted == 1 && table("caps", size, "D") == () { refuse("invalid", "p.82 table 2-4-9 lists bolt caps for MGW12, MGW14 and MGW15 only"); }
    let length = state.length.to_float();
    let pitch = tnum("rails", size, "P");
    let end_min = tnum("rails", size, "Es");
    let holes = floor((length-2*end_min)/pitch)+1;
    let end_dist = (length-(holes-1)*pitch)/2;
    let params = #{rail_length: length, block_count: state.count, hole_count: holes, end_distance: end_dist, caps_fitted: caps_fitted};
    let props = #{part_number: code, description: "HIWIN MGW, G99TE24-2410 pp.78,85,89. Simplified envelope. End cap section, side groove and nipple are measured from the drawing, not printed dimensions; caps of MGW7 and MGW12, seal lips and bore depth are approximate; raceways not modeled. Not made, endorsed or checked by HIWIN."};
    #{configuration: size + state.block, parameters: params, properties: props}
}
