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

// The pitch would leave an end hole open at the end face: one hole fewer, with a note (p.72 limits E to P/2, but prints no smallest E).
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
    note += " mm (P/2) that p.72 gives as the maximum for a non-standard rail; HIWIN warns of unstable rail ends above it, so ask HIWIN for another E";
    #{ count: count - 1, ending: farther, note: note }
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
    let placed = whole_holes(table("bottom_rail_codes", configuration, "fit_d") * 1.0, pitch_value * 1.0, count, end_distance);
    let params = #{ ordering_code: ordering_code, code_tail: tail, rail_length: rail_length.to_string(), end_distance: placed.ending.to_string(), hole_count: placed.count.to_string() };
    let props = #{ part_number: ordering_code, description: "HIWIN WE rail development envelope. S1 pp.72,75. Raceway geometry, rounds and chamfers not modeled. Nominal blind thread envelopes; thread helices not modeled. RC caps are omitted (appearance, approximate). Not made or checked by HIWIN." };
    if placed.note != "" { props.rail_end_note = placed.note; }
    #{ configuration: configuration.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ code_tail: parameters.code_tail }
}
