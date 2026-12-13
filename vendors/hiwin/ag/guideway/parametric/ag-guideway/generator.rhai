// AG matched assemblies, G99TE24-2410 pp.203,209–210.
// Nominal rail mounting holes; full block geometry remains unfinished.
fn roman_count(text) {
    let tokens = ["M", "CM", "D", "CD", "C", "XC", "L", "XL", "X", "IX", "V", "IV", "I"];
    let values = [1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1];
    let total = 0;
    let rest = text;
    for i in 0..tokens.len() {
        while rest.starts_with(tokens[i]) {
            total += values[i];
            rest = rest.sub_string(tokens[i].len());
        }
    }
    let canonical = "";
    let remaining = total;
    for i in 0..tokens.len() {
        while remaining >= values[i] {
            canonical += tokens[i];
            remaining -= values[i];
        }
    }
    if total == 0 || rest != "" || canonical != text {
        refuse("invalid", "p.203: matched-set count requires a canonical Roman numeral");
    }
    total
}

fn rail_length(size, text) {
    let value = parse_int(text);
    let maximum = parse_int(table("lengths", size, "maximum").to_string());
    let pitch = parse_int(table("lengths", size, "pitch").to_string());
    let end_distance = parse_int(table("lengths", size, "end").to_string());
    if value < 100 || value > maximum {
        refuse("invalid", "p.203/209: rail length must be 100 to 1200 mm; AG30 1640/2040 entries conflict with maximum");
    }
    if (value - 2 * end_distance) % pitch != 0 {
        refuse("invalid", "p.209: standard end distance 20 mm requires L=(n-1)P+40; special end distances not modeled");
    }
    value
}

fn resolve(fields) {
    let model = "AG" + fields.size + fields.load_type;
    if table("dimensions", model, "H") == () {
        refuse("invalid", "p.210: size/load combination is not in the dimension table");
    }
    if fields.special_block != () || fields.special_x != () || fields.special_y != () {
        refuse("invalid", "p.203: special block/rail E requires manufacturer dimensions; not modeled");
    }
    if fields.options != () {
        refuse("invalid", "p.203/207: accessory combination requires separate dimensional validation; not modeled");
    }
    let block_count = parse_int(fields.block_count.to_string());
    if block_count < 1 {
        refuse("invalid", "p.203: number of blocks per rail must be positive");
    }
    let x_length = rail_length(fields.size.to_string(), fields.x_length.to_string());
    let y_length = rail_length(fields.size.to_string(), fields.y_length.to_string());
    let matched_count = roman_count(fields.matched_set.to_upper());
    let params = #{ model_code: model, block_count: block_count, x_length: x_length,
        y_length: y_length, x_mounting: fields.x_mounting, y_mounting: fields.y_mounting,
        preload: fields.preload, matched_set: fields.matched_set.to_upper(), matched_count: matched_count };
    let pitch = parse_int(table("lengths", fields.size.to_string(), "pitch").to_string());
    for i in 0..20 {
        let offset = 20;
        if 40 + i * pitch <= x_length { offset = 20 + i * pitch; }
        params["x_hole_" + i.to_string()] = offset;
        offset = 20;
        if 40 + i * pitch <= y_length { offset = 20 + i * pitch; }
        params["y_hole_" + i.to_string()] = offset;
    }
    let props = #{ description: "HIWIN AG matched perpendicular guideway assembly. Recipe and independent model validation unfinished; no fit guarantee." };
    #{ configuration: model.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ size: parameters.model_code.sub_string(2, 2), load_type: parameters.model_code.sub_string(4),
        special_block: (), block_count: parameters.block_count.to_string(),
        x_mounting: parameters.x_mounting, x_length: parameters.x_length.to_string(), special_x: (),
        y_mounting: parameters.y_mounting, y_length: parameters.y_length.to_string(), special_y: (),
        preload: parameters.preload, matched_set: parameters.matched_set, options: () }
}
