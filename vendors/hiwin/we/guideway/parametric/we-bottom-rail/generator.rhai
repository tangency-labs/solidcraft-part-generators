// Validate p.62 rail fields before consulting the implemented geometry rows.
fn validate_rail(code, mounting) {
    if !code.starts_with("WER") {
        refuse("invalid", "p.62: this design accepts standalone WER rails; blocks and assemblies require their own design");
    }
    if code.len() < 9 {
        refuse("invalid", "p.62: expected WER<size><R|T><length><C|H|P>");
    }
    let size = code.sub_string(3, 2);
    if !["17", "21", "27", "35", "50"].contains(size) {
        refuse("invalid", "p.62: WE sizes are 17, 21, 27, 35 and 50");
    }
    let rail_mount = code.sub_string(5, 1);
    if rail_mount != "R" && rail_mount != "T" {
        refuse("invalid", "p.62: rail mounting must be R (top) or T (bottom)");
    }
    if code.contains("+") {
        refuse("invalid", "p.62: rail options allow RC only; RC caps are omitted; no other rail option is permitted");
    }
    if code.contains("E") && code.sub_string(6).contains("E") {
        refuse("not_modelled", "p.62: special E rails require a customer drawing");
    }
    if code.ends_with("SP") || code.ends_with("UP") {
        refuse("invalid", "p.62: interchangeable rails support accuracy C, H or P only");
    }
    let accuracy = code.sub_string(code.len() - 1, 1);
    if !["C", "H", "P"].contains(accuracy) {
        refuse("invalid", "p.62: interchangeable rails support accuracy C, H or P only");
    }
    let digits = code.sub_string(6, code.len() - 7);
    for digit in digits.chars() {
        if !"0123456789".contains(digit) {
            refuse("invalid", "pp.63,72: rail length must be an integer from 100 to 4000 mm");
        }
    }
    // Bound the text before parsing to avoid integer overflow on malformed input.
    if digits.len() > 4 || digits.len() < 3 || digits.starts_with("0") {
        refuse("invalid", "pp.63,72: rail length must be 100 to 4000 mm, without leading zeros");
    }
    let rail_length = parse_int(digits);
    if rail_length < 100 || rail_length > 4000 {
        refuse("invalid", "pp.63,72: rail length must be 100 to 4000 mm");
    }
    if rail_mount != mounting {
        refuse("invalid", "p.62: use the rail design matching the R or T mounting field");
    }
}

// Equal-end rail lengths, S1 p.72 Eq.2.3.
fn resolve(fields) {
    let tail = fields.code_tail.to_upper();
    let ordering_code = "WER" + tail;
    let code = ordering_code;
    if code.ends_with("+RC") {
        code = code.sub_string(0, code.len() - 3);
    }
    validate_rail(code, "T");
    let configuration = code.sub_string(3, 2);
    let rail_length = parse_int(code.sub_string(6, code.len() - 7));
    let pitch_value = table("bottom_rail_codes", configuration, "pitch");
    let standard_end = table("bottom_rail_codes", configuration, "standard_end");
    let count = 0;
    let end_distance = 0.0;
    if (rail_length - 2 * standard_end) % pitch_value == 0 {
        count = (rail_length - 2 * standard_end) / pitch_value + 1;
        end_distance = standard_end * 1.0;
    } else {
        count = (rail_length - 1) / pitch_value + 1;
        let hole_span = (count - 1) * pitch_value;
        end_distance = (rail_length - hole_span) / 2.0;
    }
    if end_distance * 2.0 <= table("bottom_rail_codes", configuration, "fit_d") * 1.0 {
        refuse("not_modelled", "pp.72-75: selected equal-end layout intersects a nominal mounting hole; custom end distances require HIWIN agreement");
    }
    let params = #{ ordering_code: ordering_code, code_tail: tail, rail_length: rail_length.to_string(), end_distance: end_distance.to_string(), hole_count: count.to_string() };
    let props = #{ part_number: ordering_code, description: "HIWIN WE rail development envelope. S1 pp.72,75. Raceway geometry, rounds and chamfers not modeled. Nominal blind thread envelopes; thread helices not modeled. RC caps are omitted (appearance, approximate). Not made or checked by HIWIN." };
    #{ configuration: configuration.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ code_tail: parameters.code_tail }
}
