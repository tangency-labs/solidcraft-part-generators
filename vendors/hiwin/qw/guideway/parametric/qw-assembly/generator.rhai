// Matched QW rail with blocks (p.120). Block positions along the rail are a display choice.
fn check_size(size) {
    if table("rails", size) == () {
        refuse("invalid", "p.120: the model size must be 17, 21, 27 or 35");
    }
}
fn check_block(fields) {
    let square = fields.block_type == "H" && fields.flange == "A";
    let flange = fields.block_type == "W" && fields.flange == "C";
    if !square && !flange {
        refuse("invalid", "pp.129-130: the square block is QWH-CA and the flange block is QWW-CC");
    }
    if fields.special {
        refuse("not_modelled", "p.120: E is a special block; its dimensions come from the manufacturer");
    }
}
fn check_rail(mounting, special, length_value) {
    if mounting == "T" {
        refuse("not_modelled", "p.120: T (bottom-mounted) rail; the chapter prints no bottom-hole dimensions");
    }
    if special {
        refuse("not_modelled", "p.120: E is a special rail; its dimensions come from the manufacturer");
    }
    if length_value < 100 || length_value > 4000 {
        refuse("invalid", "pp.121,128: the rail length must be 100 to 4000 mm");
    }
}
// The pitch would leave an end hole open at the end face: one hole fewer, with a note (p.128 limits E to P/2, but prints no smallest E).
// Every length from 100 mm has room for two whole holes. src/catalogue.py does the same with the same words.
fn shown(value) {
    let whole = (value * 1000.0 + 0.5).floor();
    let text = (whole / 1000.0).to_string();
    if text.ends_with(".0") { text = text.sub_string(0, text.len() - 2); }
    text
}
fn whole_holes(diameter, pitch, count, ending) {
    if ending > diameter / 2.0 { return #{ count: count, ending: ending, note: "" }; }
    let half = pitch / 2.0;
    let farther = ending + half;
    let note = "One hole fewer than the pitch allows, so that both end holes stay whole: E = " + shown(farther);
    note += " mm, above the " + shown(half);
    note += " mm (P/2) that p.128 gives as the maximum for a non-standard rail; HIWIN warns of unstable rail ends above it, so ask HIWIN for another E";
    #{ count: count - 1, ending: farther, note: note }
}
fn holes(size, length_value) {
    let pitch_value = table("rails", size, "pitch");
    let end_value = table("rails", size, "standard_end");
    let count = (length_value - 2 * end_value) / pitch_value + 1;
    if (length_value - 2 * end_value) % pitch_value != 0 {
        count = (length_value - 1) / pitch_value + 1;
        end_value = (length_value - (count - 1) * pitch_value) / 2.0;
    }
    whole_holes(table("rails", size, "counterbore_d") * 1.0, pitch_value * 1.0, count, end_value * 1.0)
}
fn option_of(fields) {
    if "protection" in fields { fields.protection } else { "SS" }
}
// side_d is 3 in every row and the recipe's own default: SolidCraft takes at most 64 parameters from a reader.
fn block_params(size, model_code, option) {
    let params = #{};
    for column in ["block_width", "assembly_height", "block_base", "body_length", "mount_span_x", "mount_span_y", "mount_d",
        "side_depth", "thread_depth", "hole_depth", "ear", "pocket_d", "cols", "end_offset_k2", "height_h2", "height_h3", "grease_g",
        "s_zc", "s_a", "s_b", "s_zr", "s_c", "s_d", "s_e2x", "s_e2z", "s_ux", "s_uz", "s_p1x", "s_p1z",
        "s_p2x", "s_p2z", "s_p3x", "drill_d", "nipple_d"] {
        params[column] = table("blocks", model_code, column).to_string();
    }
    for column in ["rail_width", "rail_height", "r_s", "r_t", "r_x0", "r_z0", "r_x1", "r_z1", "r_x2", "r_z2",
        "r_x3", "r_z3", "r_x4", "r_z4", "r_x5", "r_z5", "r_x6", "r_z6"] {
        params[column] = table("rails", size, column).to_string();
    }
    params.block_length = table("protection", size + "-" + option, "length").to_string();
    // the newest shape (docs/designs.md "Shape revisions"); a part saved before it has none and keeps the recipe's 1
    params.shape_revision = "2";
    params
}
fn center_note(model) {
    if model == "QWW35CC" { return " The two center-row threads are 8 mm deep: measured from the drawing; not a printed dimension."; }
    if model == "QWW21CC" { return " The two center-row threads are 4.5 mm deep: scaled from the drawing of another size, may differ from the real block."; }
    if model == "QWW27CC" { return " The two center-row threads are 5.7 mm deep: scaled from the drawing of another size, may differ from the real block."; }
    ""
}
fn resolve(fields) {
    let size = fields.size.to_string();
    check_size(size);
    check_block(fields);
    check_rail(fields.mounting, fields.special_rail, fields.rail_length);
    let count = fields.count;
    if count < 1 {
        refuse("invalid", "p.120: the number of blocks per rail is at least 1");
    }
    let model_code = "QW" + fields.block_type + size + "C" + fields.flange;
    let option = option_of(fields);
    let params = block_params(size, model_code, option);
    let block_length = table("protection", size + "-" + option, "length");
    let gap = (fields.rail_length - count * block_length) / (count + 1.0);
    if gap < table("blocks", model_code, "grease_g") {
        refuse("invalid", "p.120: that many blocks with their grease fittings do not fit on this rail length");
    }
    let layout = holes(size, fields.rail_length);
    params.block_start = gap.to_string();
    params.block_count = count.to_string();
    params.block_pitch = (gap + block_length).to_string();
    params.rail_length = fields.rail_length.to_string();
    params.end_distance = layout.ending.to_string();
    params.hole_count = layout.count.to_string();
    for column in ["rail_width", "rail_height", "counterbore_d", "counterbore_depth", "rail_hole_d", "pitch",
        "r_s", "r_t", "r_x0", "r_z0", "r_x1", "r_z1", "r_x2", "r_z2", "r_x3", "r_z3",
        "r_x4", "r_z4", "r_x5", "r_z5", "r_x6", "r_z6"] {
        params[column] = table("rails", size, column).to_string();
    }
    let pn = model_code + count.to_string() + "R" + fields.rail_length.to_string() + fields.preload + fields.accuracy;
    if "axis" in fields { pn += fields.axis; }
    if "protection" in fields { pn += "+" + fields.protection; }
    if fields.rc { pn += "+RC"; }
    let text = "HIWIN QW rail with blocks, printed envelope and holes (pp.129-130). Sections drawn-only, approximate; block spacing is a display choice. One rail of a matched set. Not made, endorsed or checked by HIWIN." + center_note(model_code);
    let props = #{part_number: pn, description: text};
    if layout.note != "" { props.rail_end_note = layout.note; }
    #{configuration: model_code, parameters: params, properties: props}
}
