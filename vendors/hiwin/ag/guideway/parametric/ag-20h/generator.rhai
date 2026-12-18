// HIWIN AG20H, catalog G99TE24-2410 pp.203, 209, 210.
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
        refuse("invalid", "p.203: the number of rails per axis is a canonical Roman numeral");
    }
    total
}

fn rail_length(text) {
    let value = parse_int(text);
    let maximum = parse_int(table("lengths", "20", "maximum").to_string());
    let pitch = parse_int(table("lengths", "20", "pitch").to_string());
    let end_distance = parse_int(table("lengths", "20", "end").to_string());
    if value < 100 || value > maximum {
        refuse("invalid", "p.203/209: rail length is 100 to 1200 mm; the AG30 entries 1640 and 2040 exceed the printed maximum");
    }
    let span = value - 2 * end_distance;
    if span % pitch != 0 {
        refuse("invalid", "p.209: the standard end distance 20 mm needs L = (n-1)P + 40; other end distances are not in the code");
    }
    value
}

fn unmodeled(fields) {
    if fields.special_block != () {
        refuse("invalid", "p.203: special block or rail (E) needs manufacturer dimensions; not modeled");
    }
    if fields.special_x != () {
        refuse("invalid", "p.203: special block or rail (E) needs manufacturer dimensions; not modeled");
    }
    if fields.special_y != () {
        refuse("invalid", "p.203: special block or rail (E) needs manufacturer dimensions; not modeled");
    }
    if fields.options != () {
        refuse("invalid", "p.203/207: dust protection and lubrication options are not dimensioned for AG; not modeled");
    }
    if fields.x_mounting != "R" {
        refuse("invalid", "p.204: bottom-mounted (T) rail dimensions are in the HG chapter; not modeled");
    }
    if fields.y_mounting != "R" {
        refuse("invalid", "p.204: bottom-mounted (T) rail dimensions are in the HG chapter; not modeled");
    }
}

fn refuse_numeral(fields) {
    let order = "AG20" + fields.load_type.to_upper();
    order += "1R" + fields.x_length.to_string();
    order += "/R" + fields.y_length.to_string();
    order += fields.preload.to_upper() + "P";
    refuse("invalid", "p.203: a single rail per axis has no numeral, as in the other HIWIN series: order " + order);
}

fn resolve(fields) {
    if fields.load_type != "H" {
        refuse("invalid", "p.210: AG20C is not in the dimension table");
    }
    unmodeled(fields);
    let count = parse_int(fields.block_count.to_string());
    if count < 1 {
        refuse("invalid", "p.203: this generator models 1 or 2 blocks per rail");
    }
    if count > 2 {
        refuse("invalid", "p.203: this generator models 1 or 2 blocks per rail");
    }
    let set_text = "I";     // a single rail per axis has no numeral (EG, WE, MG, QH and QW print this rule; AG p.203 leaves it open)
    if fields.matched_set != () {
        set_text = fields.matched_set.to_upper();
        if count == 1 && set_text == "I" {
            refuse_numeral(fields);
        }
    }
    let rails = roman_count(set_text);
    if rails != count {
        refuse("invalid", "p.202/203: each block sits where an X rail crosses a Y rail, so rails per axis must equal blocks per rail");
    }
    let x_length = rail_length(fields.x_length.to_string());
    let y_length = rail_length(fields.y_length.to_string());
    let half_gap = "0";
    let needed = 117;
    if count == 2 {
        half_gap = "68.5";
        needed = 254;
    }
    let shortest = x_length;
    if y_length < shortest { shortest = y_length; }
    if shortest < needed {
        refuse("invalid", "p.210: the blocks (length L plus nipples) do not fit on a rail this short");
    }
    let pitch = parse_int(table("lengths", "20", "pitch").to_string());
    let x_holes = (x_length - 40) / pitch + 1;
    let y_holes = (y_length - 40) / pitch + 1;
    let params = #{ x_length: x_length.to_string(), y_length: y_length.to_string(), half_gap: half_gap,
        x_holes: x_holes.to_string(), y_holes: y_holes.to_string(), block_count: count.to_string(),
        preload_code: fields.preload, set_code: set_text };
    let text = "HIWIN AG20H rails with cross blocks, catalog pp.203-210. Station spacing, end caps, screws and nipples are appearance, approximate.";
    let row = "N" + count.to_string();
    #{ configuration: row, parameters: params, properties: #{ description: text } }
}

fn fields(configuration, parameters) {
    let numeral = ();     // a part inserted with the old numeral I is read as the code without it
    if parameters.set_code != "I" { numeral = parameters.set_code; }
    #{ load_type: "H", special_block: (), block_count: parameters.block_count.to_string(),
        x_mounting: "R", x_length: parameters.x_length.to_string(), special_x: (),
        y_mounting: "R", y_length: parameters.y_length.to_string(), special_y: (),
        preload: parameters.preload_code, matched_set: numeral, options: () }
}
