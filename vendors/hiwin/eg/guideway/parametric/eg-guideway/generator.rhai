fn tnum(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () || value.to_string() == "" {
        refuse("invalid", "a table value the reader needs is missing: "+tbl+"/"+key+"/"+column+" has no value");
    }
    parse_float(value.to_string())
}

fn resolve(fields) {
    let code = (fields.series + fields.ordering_code).to_upper();
    let reason = table("refusals", code, "reason");
    if reason != () { refuse("invalid", reason.to_string()); }
    if code.starts_with("EGR") { return rail(code); }
    block_or_set(code)
}

fn fields(configuration, parameters) {
    // Geometry does not retain precision, preload or material ordering fields.
    refuse("not_modelled", "Formatting an EG ordering code from geometry alone cannot recover precision, preload or material; retain the original part_number property")
}

// The pitch would leave an end hole open at the end face: one hole fewer, with a note (p.56 limits E to P/2, but prints no smallest E).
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
    note += " mm (P/2) that p.56 gives as the maximum for a non-standard rail; HIWIN warns of unstable rail ends above it, so ask HIWIN for another E";
    #{ count: count - 1, ending: farther, note: note }
}

// Printed ordering grammar pp.45-46 and length rule p.56, Eq.2.2.
fn rail(code) {
    let size = code.sub_string(3, 2);
    let pitch = table("rails", size, "P");
    if pitch == () { refuse("invalid", "EG rail sizes are 15, 20, 25, 30, 35 (p.45)"); }
    let mounting = code.sub_string(5, 1);
    if mounting == "T" { refuse("not_modelled", "Bottom rail mounting T has no printed tapped-hole dimensions (pp.57-59)"); }
    if mounting != "R" && mounting != "U" { refuse("invalid", "Rail mounting must be R/U (top) or T (bottom), p.45"); }
    if mounting == "U" { refuse("not_modelled", "U rail mounting is not modeled: p.53 Table 2-2-15 gives bolt and cap sizes, but pp.56-59 do not print U counterbore diameter, depth or through-hole diameter"); }
    let pos = 6;
    let dots = 0;
    let digits = 0;
    while pos < code.len() {
        let ch = code.sub_string(pos, 1);
        if ch == "." { dots += 1; }
        else if "0123456789".contains(ch) { digits += 1; }
        else { break; }
        pos += 1;
    }
    let number = code.sub_string(6, pos-6);
    if digits == 0 || dots > 1 || number.starts_with(".") || number.ends_with(".") {
        refuse("invalid", "Rail length must be a positive decimal in mm (p.45)");
    }
    let length = parse_float(number);
    let suffix = code.sub_string(pos);
    if suffix.starts_with("E") { refuse("not_modelled", "Special rail E requires a separately specified drawing (p.45)"); }
    // Interchangeable rails permit C, H or P, unlike matched assemblies.
    if suffix.starts_with("C") || suffix.starts_with("H") || suffix.starts_with("P") {
        suffix = suffix.sub_string(1);
    }
    let stainless = false;
    if suffix.starts_with("M") { stainless = true; suffix = suffix.sub_string(1); }
    if stainless && size != "15" { refuse("invalid", "Stainless M is available only for EG15C (p.45 note 4)"); }
    if suffix.starts_with("+") { refuse("not_modelled", "Optional rail accessories require separate geometry (p.45)"); }
    if suffix != "" { refuse("invalid", "Interchangeable rail precision must be C, H or P, followed only by material M (p.45)"); }
    let maximum = tnum("params", "max_len", "value");
    if stainless { maximum = tnum("params", "max_len_stainless", "value"); }
    let minimum = tnum("params", "min_len", "value");
    if length < minimum || length > maximum { refuse("invalid", "Rail length outside catalog minimum/maximum (pp.46,56; stainless note 4)"); }
    let step = tnum("rails", size, "P");
    let count = (length/step).ceil().to_int();
    let end_distance = (length-(count-1).to_float()*step)/2.0;
    let placed = whole_holes(tnum("rails", size, "D"), step, count, end_distance);
    let base = "EGR"+size+"R";
    if size == "15" { base += "160"; }
    if size == "20" || size == "30" { base += "1000"; }
    if size == "25" { base += "640"; }
    if size == "35" { base += "840"; }
    let params = #{ rail_length: length.to_string()+" mm",
                   rail_end: placed.ending.to_string()+" mm", rail_count: placed.count.to_string(),
                   shape_revision: "2" };       // the newest shape (docs/designs.md "Shape revisions"); a part saved before it keeps the recipe's 1
    // Size 20 has its own rail drawing (p.46); the other sizes keep the waist of the scaled p.58 profile.
    let waist = table("rail_waist", size, "waist");
    if waist != () { params.rail_waist = waist.to_string()+" mm"; }
    let props = #{ part_number: code, description: "HIWIN EG rail, printed dimensions pp.56-59. Raceway profile not modeled. Not made, endorsed or checked by HIWIN." };
    if placed.note != "" { props.rail_end_note = placed.note; }
    #{ configuration: base.to_string(), parameters: params, properties: props }
}

// Distance between neighboring block centers: the gap is the fitting length G plus 5 mm where the rail has room, otherwise the room there is.
fn block_step(fitting, block_length, count, length) {
    let room = length-count.to_float()*block_length;
    if room < -0.000000001 { refuse("invalid", "the ordered blocks are longer than this rail: order fewer blocks or a longer rail (pp.45,57-59)"); }
    let gap = fitting+5.0;
    if count > 1 {
        if room < 0.0 { room = 0.0; }
        room = room/(count-1).to_float();
        if room < gap { gap = room; }
    }
    block_length+gap
}

// Model-number fields are independent of geometry configurations (printed p.45).
fn block_or_set(code) {
    let series = code.sub_string(0, 3);
    let size = code.sub_string(3, 2);
    if series != "EGH" && series != "EGW" { refuse("invalid", "Block type must be H or W (p.45)"); }
    if table("rails", size, "P") == () { refuse("invalid", "EG sizes are 15, 20, 25, 30, 35 (p.45)"); }
    let load = code.sub_string(5, 1);
    let mounting = code.sub_string(6, 1);
    if load != "S" && load != "C" { refuse("invalid", "Load type must be S or C (p.45)"); }
    if mounting != "A" && mounting != "B" { refuse("invalid", "Block mounting must be A or B (p.45)"); }
    if series == "EGH" && mounting != "A" { refuse("invalid", "EGH supports top mounting A only (p.57)"); }
    let tail = code.sub_string(7);
    if tail.starts_with("E") { refuse("not_modelled", "Special block E requires its specified drawing (p.45)"); }
    let pos = 0;
    while pos < tail.len() && "0123456789".contains(tail.sub_string(pos, 1)) { pos += 1; }
    let assembled = pos > 0;
    let count = 1;
    let rail_result = ();
    let length = 0.0;
    if assembled {
        // parse_int() reads 18 digits, not a longer run
        if pos > 18 { refuse("not_modelled", "Recipe supports at most two blocks per rail; p.45 count is otherwise valid"); }
        count = parse_int(tail.sub_string(0, pos));
        if count < 1 { refuse("invalid", "An assembly requires at least one block (p.45)"); }
        tail = tail.sub_string(pos);
        let rm = tail.sub_string(0, 1);
        if rm == "T" { refuse("not_modelled", "Bottom rail T has no printed tapped-hole dimensions (pp.57-59)"); }
        if rm != "R" && rm != "U" { refuse("invalid", "Rail mounting must be R/U or T (p.45)"); }
        pos = 1;
        while pos < tail.len() && "0123456789.".contains(tail.sub_string(pos, 1)) { pos += 1; }
        let length_text = tail.sub_string(1, pos-1);
        // Reuse rail validation, including decimal syntax and Eq.2.2.
        rail_result = rail("EGR"+size+rm+length_text);
        length = parse_float(length_text);
        tail = tail.sub_string(pos);
        if tail.starts_with("E") { refuse("not_modelled", "Special rail E requires its specified drawing (p.45)"); }
    }
    if tail.starts_with("Z0") || tail.starts_with("ZA") { tail = tail.sub_string(2); }
    else if tail.starts_with("ZB") {
        if !assembled { refuse("invalid", "Interchangeable blocks permit preload Z0 or ZA only (p.45)"); }
        tail = tail.sub_string(2);
    }
    if tail.starts_with("SP") || tail.starts_with("UP") {
        if !assembled { refuse("invalid", "Interchangeable block precision is C, H or P (p.45)"); }
        tail = tail.sub_string(2);
    } else if tail.starts_with("C") || tail.starts_with("H") || tail.starts_with("P") { tail = tail.sub_string(1); }
    if tail.starts_with("M") {
        if size != "15" || load != "C" { refuse("invalid", "Stainless M is available only for EG15C (p.45 note 4)"); }
        if assembled && length > tnum("params", "max_len_stainless", "value") { refuse("invalid", "Stainless rail exceeds maximum length (p.56 note 4)"); }
        tail = tail.sub_string(1);
    }
    if assembled {
        // The symbol counts matched rails; this design inserts one rail.
        if tail.starts_with("I") || tail.starts_with("V") || tail.starts_with("X") { refuse("not_modelled", "Matched multi-rail axis sets require multiple rails (p.45 note 1)"); }
    }
    if tail.starts_with("+") { refuse("not_modelled", "Optional dust protection and accessories require separate geometry (p.45 note 2)"); }
    if tail != "" { refuse("invalid", "Unrecognized or out-of-order model-number fields (p.45)"); }
    let tbl = "egh";
    if series == "EGW" { tbl = "egw"; }
    let variant = "sa";
    if load == "C" { variant = "ca"; }
    let block_length = tnum(tbl, size, "L_"+variant);
    let step = block_length;
    if assembled { step = block_step(tnum(tbl, size, "G"), block_length, count, length); }
    if count > 2 { refuse("not_modelled", "Recipe supports at most two blocks per rail; p.45 count is otherwise valid"); }
    let base = "EGW35SA";
    if load == "C" { base = "EGH20CA"; }
    if assembled {
        base = "EGH15SA1R280ZAC";
        if load == "C" { base = "EGH15CA1R280ZBP"; }
        if count == 2 {
            base = "EGH25SA2R460ZBP";
            if load == "C" { base = "EGH20CA2R1000ZAH"; }
        }
    }
    let params = #{};
    if assembled {
        params = rail_result.parameters;
        for pair in [["rail_d", "d"], ["rail_cb", "D"], ["rail_depth", "h"], ["rail_pitch", "P"]] {
            params[pair[0]] = tnum("rails", size, pair[1]).to_string()+" mm";
        }
    }
    params.shape_revision = "2";
    for pair in [["rail_w", "WR"], ["rail_h", "HR"]] {
        params[pair[0]] = tnum("rails", size, pair[1]).to_string()+" mm";
    }
    for pair in [["fastener_offset", "K2"], ["fastener_drop", "H3"], ["grease_length", "G"], ["grease_drop", "H2"], ["block_w", "W"], ["block_h", "H"], ["block_bottom", "H1"], ["hole_b", "B"]] {
        params[pair[0]] = tnum(tbl, size, pair[1]).to_string()+" mm";
    }
    if series == "EGH" {
        base += "_H";
        params.bottom_corner_run = tnum("egh_bottom_corners", size, "run").to_string()+" mm";
        params.bottom_corner_drop = tnum("egh_bottom_corners", size, "drop").to_string()+" mm";
        params.corner_run = tnum("egh_corners", size, "run").to_string()+" mm";
        params.corner_drop = tnum("egh_corners", size, "drop").to_string()+" mm";
    }
    if series == "EGW" {
        params.flange_thickness = tnum(tbl, size, "T1").to_string()+" mm";
        for pair in [["wall_lower_width", "lower_width"], ["wall_upper_width", "upper_width"], ["wall_lower_height", "lower_height"], ["wall_upper_height", "upper_height"]] {
            params[pair[0]] = tnum("egw_walls", size+mounting, pair[1]).to_string()+" mm";
        }
    }
    params.grease_width = tnum("params", "grease_width", "value").to_string()+" mm";
    params.block_length = block_length.to_string()+" mm";
    params.steel_length = tnum(tbl, size, "L1_"+variant).to_string()+" mm";
    let hole_c = 0.0;
    if load == "C" { hole_c = tnum(tbl, size, "C_ca"); }
    params.hole_c = hole_c.to_string()+" mm";
    params.top_fastener_offset = tnum(tbl, size, "K1_"+variant).to_string()+" mm";
    let diameter = parse_float(table(tbl, size, "M").to_string().sub_string(1));
    if mounting == "B" { diameter = tnum(tbl, size, "hole_d_b"); }
    let depth = 0.0;
    if series == "EGH" { depth = tnum(tbl, size, "l"); }
    else {
        // Flange holes pass through. A clearance pocket ends the EGW-SA/CA thread at the flange underside T1 (p.58).
        depth = tnum(tbl, size, "H")-tnum(tbl, size, "H1");
        if mounting == "A" {
            params.pocket_d = (diameter*tnum("params", "thread_pocket", "value")).to_string()+" mm";
            params.pocket_blocks = count.to_string();
            params.pocket_pairs = "1";
            if load == "C" { params.pocket_pairs = "2"; }
        }
    }
    // T is where the left side step starts (pp.57-59); a flange block gets the step cut from shape revision 2.
    params.ledge_t = tnum(tbl, size, "T").to_string()+" mm";
    if series == "EGW" { params.ledge_blocks = count.to_string(); }
    params.hole_d = diameter.to_string()+" mm";
    params.hole_depth = depth.to_string()+" mm";
    let center = length/2.0;
    let offset = (count-1).to_float()*step/2.0;
    params.centre1 = (center-offset).to_string()+" mm";
    params.centre2 = (center+offset).to_string()+" mm";
    let props = #{ part_number: code, description: "HIWIN EG catalog envelope, pp.57-59. Nominal mounting bores; EGH steel top and bottom corners drawn-only, not printed dimensions (p.57). EGW straight walls drawn-only; corner connectors appearance, approximate; raceways not modeled; end caps, lubrication fitting shape and block spacing appearance, approximate. Not made, endorsed or checked by HIWIN." };
    if assembled && "rail_end_note" in rail_result.properties { props.rail_end_note = rail_result.properties.rail_end_note; }
    #{ configuration: base.to_string(), parameters: params, properties: props }
}
