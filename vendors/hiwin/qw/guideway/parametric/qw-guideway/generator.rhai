// Top-mounted rails only; special requests need manufacturer dimensions.
fn resolve(fields) {
    let size = fields.size.to_string();
    let length_value = fields.rail_length.to_int();
    if length_value < 100 || length_value > 4000 {
        refuse("invalid", "pp.121,128 rail length must be 100–4000 mm");
    }
    let pitch_value = table("rails", size, "pitch");
    let end_value = table("rails", size, "standard_end");
    let count = (length_value - 2*end_value)/pitch_value + 1;
    if (length_value - 2*end_value) % pitch_value != 0 {
        count = (length_value - 1)/pitch_value + 1;
        end_value = (length_value - (count-1)*pitch_value)/2.0;
    }
    let params = #{rail_length: length_value.to_string(), end_distance: end_value.to_string()};
    for column in ["rail_width", "rail_rows", "rail_height", "counterbore_d", "counterbore_depth", "rail_hole_d", "pitch"] {
        params[column] = table("rails", size, column).to_string();
    }
    let pn = fields.rail_type + size + "R" + fields.rail_length + fields.accuracy;
    #{configuration: count.to_string(), parameters: params, properties: #{part_number: pn, description: "HIWIN QW rail; printed mounting pattern. Raceway section is not modeled; geometry awaits CI. Mass is a declared GAP without cited density."}}
}
fn fields(configuration, parameters) {
    #{rail_length: parameters.rail_length}
}
