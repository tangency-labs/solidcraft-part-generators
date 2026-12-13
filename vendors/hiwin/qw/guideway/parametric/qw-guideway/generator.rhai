// Top-mounted QW/WE rail (p.120). The raceway section is drawn-only appearance.
fn check_size(size) {
    if table("rails", size) == () {
        refuse("invalid", "p.120: the model size must be 17, 21, 27 or 35");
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
fn holes(size, length_value) {
    let pitch_value = table("rails", size, "pitch");
    let end_value = table("rails", size, "standard_end");
    let count = (length_value - 2 * end_value) / pitch_value + 1;
    if (length_value - 2 * end_value) % pitch_value != 0 {
        count = (length_value - 1) / pitch_value + 1;
        end_value = (length_value - (count - 1) * pitch_value) / 2.0;
    }
    if end_value * 2.0 < table("rails", size, "counterbore_d") {
        refuse("invalid", "p.128: this length leaves the end hole breaking out of the rail; a custom E is needed");
    }
    #{count: count.to_string(), end_value: end_value.to_string()}
}
fn resolve(fields) {
    let size = fields.size.to_string();
    check_size(size);
    check_rail(fields.mounting, fields.special, fields.rail_length);
    if "protection" in fields {
        refuse("invalid", "p.120: ZZ, KK and DD are block dust protection, not rail options");
    }
    if fields.accuracy == "SP" || fields.accuracy == "UP" {
        refuse("invalid", "p.120: an interchangeable rail is precision C, H or P");
    }
    let layout = holes(size, fields.rail_length);
    let params = #{rail_length: fields.rail_length.to_string(), end_distance: layout.end_value, hole_count: layout.count};
    for column in ["rail_width", "rail_rows", "rail_height", "counterbore_d", "counterbore_depth", "rail_hole_d", "pitch",
        "r_a", "r_b", "r_d", "r_c", "r_s", "r_t", "r_x0", "r_z0", "r_x1", "r_z1", "r_x2", "r_z2", "r_x3", "r_z3",
        "r_x4", "r_z4", "r_x5", "r_z5", "r_x6", "r_z6"] {
        params[column] = table("rails", size, column).to_string();
    }
    let pn = fields.rail_type + size + "R" + fields.rail_length.to_string() + fields.accuracy;
    if fields.rc { pn += "+RC"; }
    let text = "HIWIN QW wide rail, printed mounting holes (pp.129-130). Raceway section drawn-only, approximate. Reinforced caps not modeled. Not made, endorsed or checked by HIWIN.";
    #{configuration: size, parameters: params, properties: #{part_number: pn, description: text}}
}
