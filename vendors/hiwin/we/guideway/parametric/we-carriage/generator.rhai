// WE blocks and rails with blocks, S1 p.62. Standalone rails have their own designs.
fn digits_at(text, start) {
    let found = "";
    let pos = start;
    while pos < text.len() {
        let ch = text.sub_string(pos, 1);
        if !"0123456789".contains(ch) { break; }
        found += ch;
        pos += 1;
    }
    found
}

fn starts_at(text, pos, values) {
    for value in values {
        if pos + value.len() <= text.len() && text.sub_string(pos, value.len()) == value { return value; }
    }
    ""
}

fn read_options(pieces) {
    let seen = [];
    let protection = "SS";
    let index = 1;
    while index < pieces.len() {
        let option = pieces[index];
        if !["ZZ", "KK", "DD", "RC"].contains(option) || seen.contains(option) {
            refuse("invalid", "p.62: options are ZZ, KK, DD and RC, without repetition");
        }
        let duplicate_protection = option != "RC" && protection != "SS";
        if duplicate_protection {
            refuse("invalid", "p.62: choose one dust-protection option");
        }
        if option != "RC" {
            protection = option;
        }
        seen.push(option);
        index += 1;
    }
    #{ protection: protection, rc: seen.contains("RC") }
}

fn check_matched(symbol) {
    if symbol == "" { return; }
    let rest = symbol;
    if rest.contains("M") { refuse("invalid", "p.62: WE has no material letter M (stainless steel)"); }
    for group in [["XXX", "XX", "X"],
                  ["IX", "IV", "VIII", "VII", "VI", "V", "III", "II", "I"]] {
        rest = rest.sub_string(starts_at(rest, 0, group).len());
    }
    if rest != "" { refuse("invalid", "p.62: matched rails require a canonical Roman numeral"); }
    if symbol == "I" { refuse("invalid", "p.62: a single matched rail uses no symbol, not I"); }
}

fn read_code(code) {
    if code.len() < 7 { refuse("invalid", "p.62: expected WE block or rail with blocks grammar"); }
    let size = code.sub_string(3, 2);
    if !["17", "21", "27", "35", "50"].contains(size) { refuse("invalid", "p.62: WE sizes are 17, 21, 27, 35 and 50"); }
    let mount = code.sub_string(6, 1);
    if code.sub_string(5, 1) != "C" || (mount != "A" && mount != "C") {
        refuse("invalid", "p.62: expected load type C and mounting A or C");
    }
    let out = #{ size: size, model: code.sub_string(0, 7), assembly: false, count_text: "", mounting: "", length_text: "" };
    let pos = 7;
    let special = false;
    if starts_at(code, pos, ["E"]) != "" { special = true; pos += 1; }
    let count_text = digits_at(code, pos);
    if count_text != "" {
        out.assembly = true;
        out.count_text = count_text;
        pos += count_text.len();
        out.mounting = starts_at(code, pos, ["R", "T"]);
        if out.mounting == "" || count_text.starts_with("0") {
            refuse("invalid", "p.62: expected block count, then rail mounting R or T");
        }
        pos += 1;
        out.length_text = digits_at(code, pos);
        if out.length_text == "" { refuse("invalid", "pp.63,72: rail length must be 100 to 4000 mm"); }
        pos += out.length_text.len();
        if starts_at(code, pos, ["E"]) != "" { special = true; pos += 1; }
    }
    let preload = starts_at(code, pos, ["Z0", "ZA", "ZB"]);
    if preload == "" { refuse("invalid", "p.62: preload is Z0, ZA or ZB"); }
    pos += 2;
    let accuracy = starts_at(code, pos, ["SP", "UP", "C", "H", "P"]);
    if accuracy == "" { refuse("invalid", "p.62: accuracy is C, H, P, SP or UP"); }
    pos += accuracy.len();
    let matched = "";
    if pos < code.len() { matched = code.sub_string(pos); }
    if !out.assembly && matched != "" { refuse("invalid", "p.62: no text follows the accuracy of a block"); }
    check_matched(matched);
    if special { refuse("not_modelled", "p.62: special E parts require a customer drawing"); }
    if !out.assembly && (accuracy == "SP" || accuracy == "UP") {
        refuse("invalid", "p.62: interchangeable blocks support accuracy C, H or P only");
    }
    if !out.assembly && preload == "ZB" { refuse("invalid", "p.62: interchangeable blocks support preload Z0 or ZA only"); }
    if table("blocks", out.model, "block_w") == () {
        refuse("invalid", "pp.73-74: square blocks use CA; flange blocks use CC");
    }
    out
}

// Equal end distances, S1 p.72 Eq.2.3. From 100 mm up every layout has two or more stations.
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
fn rail_layout(key, rail_length) {
    let pitch_value = table("rails", key, "hole_pitch");
    let end_value = table("rails", key, "standard_end");
    let count = 0;
    let end_gap = 0.0;
    if (rail_length - 2 * end_value) % pitch_value == 0 {
        count = (rail_length - 2 * end_value) / pitch_value + 1;
        end_gap = end_value * 1.0;
    } else {
        count = (rail_length - 1) / pitch_value + 1;
        let hole_span = (count - 1) * pitch_value;
        end_gap = (rail_length - hole_span) / 2.0;
    }
    whole_holes(table("rails", key, "fit_d") * 1.0, pitch_value * 1.0, count, end_gap)
}

fn block_parameters(model_code) {
    let params = #{};
    for column in ["block_w", "body_w", "steel_w", "side_t", "side_setback", "block_h", "under_h", "flange_t", "steel_l", "rail_w", "rail_h", "row_b",
                   "row_c", "thread_d", "thread_len", "lower_d", "lower_len", "nipple_g", "nipple_drop",
                   "nipple_d", "side_off", "side_drop", "side_d", "port_off", "port_d", "seal_t"] {
        params[column] = table("blocks", model_code, column).to_string();
    }
    // new input gets the right side wall as drawn, without the step
    params.shape_revision = "2";
    params
}

// Even spacing. On a short rail the blocks move apart, up to the rail ends, until the gap holds the fitting G (pp.73-74) plus 5 mm.
fn block_spacing(count, total_l, total_max, fitting, rail_length) {
    let pitch = rail_length / count;
    if count == 1 { return pitch; }
    let wanted = total_l + fitting + 5.0;
    let widest = (rail_length - total_max) / (count - 1);
    if wanted > widest { wanted = widest; }
    if pitch < wanted { pitch = wanted; }
    pitch
}

fn rail_parameters(part, total_l, total_max, params) {
    let text = part.length_text;
    if text.len() > 4 || text.starts_with("0") {
        refuse("invalid", "pp.63,72: rail length must be 100 to 4000 mm, without leading zeros");
    }
    let rail_length = parse_int(text);
    if rail_length < 100 || rail_length > 4000 { refuse("invalid", "pp.63,72: rail length must be 100 to 4000 mm"); }
    let rail_key = part.size + "-" + part.mounting;
    let layout = rail_layout(rail_key, rail_length);
    if part.count_text.len() > 3 { refuse("invalid", "p.73/74: block envelopes cannot fit on this rail length"); }
    let count = parse_int(part.count_text);
    if count * total_l * 1.0 > rail_length * 1.0 {
        refuse("invalid", "p.73/74: block envelopes cannot fit on this rail length");
    }
    let protected_span = count * total_max * 1.0;
    if protected_span > rail_length * 1.0 {
        refuse("invalid", "p.69: maximum protected block envelopes cannot fit on this rail length");
    }
    let fitting = table("blocks", part.model, "nipple_g") * 1.0;
    let block_pitch = block_spacing(count, total_l * 1.0, total_max * 1.0, fitting, rail_length * 1.0);
    for column in ["rail_row", "hole_d", "hole_h", "cb_d", "cb_h", "hole_pitch"] {
        params[column] = table("rails", rail_key, column).to_string();
    }
    params.rail_length = rail_length.to_string();
    params.end_distance = layout.ending.to_string();
    params.hole_count = layout.count.to_string();
    params.block_count = count.to_string();
    let block_y = (rail_length - (count - 1) * block_pitch) / 2.0;
    params.block_pitch = block_pitch.to_string();
    params.block_y = block_y.to_string();
    let blocks = if count == 1 { "1" } else { "n" };
    #{ params: params, variant: part.mounting + blocks, note: layout.note }
}

fn center_note(model) {
    if model == "WEW17CC" { return " The two center-row threads are 3.5 mm deep: measured from the drawing; not a printed dimension."; }
    if model == "WEW27CC" { return " The two center-row threads are 5.6 mm deep: measured from the drawing; not a printed dimension."; }
    if model == "WEW21CC" { return " The two center-row threads are 4.1 mm deep: scaled from the drawing of another size, may differ from the real block."; }
    if model == "WEW35CC" { return " The two center-row threads are 5.6 mm deep: scaled from the drawing of another size, may differ from the real block."; }
    if model == "WEW50CC" { return " The two center-row threads are 9.7 mm deep: scaled from the drawing of another size, may differ from the real block."; }
    ""
}
fn resolve(fields) {
    let shape = fields.shape.to_upper();
    let tail = fields.code_tail.to_upper();
    let ordering_code = "WE" + shape + tail;
    let pieces = ordering_code.split("+");
    let options = read_options(pieces);
    let part = read_code(pieces[0]);
    if !part.assembly && options.rc {
        refuse("invalid", "p.62: RC reinforced caps belong to rails or assemblies, not standalone blocks");
    }
    let key = part.size + "-" + options.protection;
    let total_l = table("protection", key, "total_l");
    let total_max = table("protection", key, "total_max");
    let params = block_parameters(part.model);
    params.shape = shape;
    params.code_tail = tail;
    params.total_l = total_l.to_string();
    let variant = "block";
    let props = #{ part_number: ordering_code };
    let description = "HIWIN WE block, S1 pp.62,69,73-74.";
    if part.assembly {
        let rail = rail_parameters(part, total_l, total_max, params);
        params = rail.params;
        variant = rail.variant;
        if rail.note != "" { props.rail_end_note = rail.note; }
        description = "HIWIN WE rail with blocks, S1 pp.62,69,72-75. One rail; block spacing is a display choice. Rectangular rail section.";
    } else {
        params.block_y = "0";
    }
    description += " Sculpted outline, raceways not modeled; seal and scraper profiles are appearance, approximate; nipple, ports and screw recesses are appearance, approximate. Not made, endorsed or checked by HIWIN.";
    description += center_note(part.model);
    let configuration = part.model + "_" + variant;
    if options.protection == "ZZ" || options.protection == "KK" {
        configuration += "_scraper";
    }
    props.description = description;
    #{ configuration: configuration, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ shape: parameters.shape, code_tail: parameters.code_tail }
}
