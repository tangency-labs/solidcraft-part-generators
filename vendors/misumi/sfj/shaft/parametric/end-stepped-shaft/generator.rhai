// Stepped and tapped shafts with wrench flats, US printed pages 248 (one end) and 252 (both ends).
fn whole(text) {
    if text == "" { return false; }
    for digit in text.chars() {
        if !"0123456789".contains(digit.to_string()) { return false; }
    }
    true
}
fn tnum(tbl, key, column) {
    let cell = table(tbl, key, column);
    if cell == () || cell.to_string() == "" {
        refuse("invalid", "a table value the reader needs is missing: " + tbl + "/" + key + "/" + column + " has no value");
    }
    cell.to_string().to_float()
}
fn thread_key(text, row) {
    let listed = false;
    for item in table("step", row, "m_options").to_string().split("|") {
        if item == text { listed = true; }
    }
    if !listed { refuse("invalid", "M" + text + " is not in the thread selection for this diameter (US pp.248, 252)"); }
    text.to_float()
}
fn count(text, message) {
    if !whole(text) { refuse("invalid", message); }
    text.to_float()
}
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = fields.size.to_string();
    let length_text = fields.length.to_string();
    let f_text = fields.step_f.to_string();
    let p_text = fields.step_p.to_string();
    let m_text = fields.thread_m.to_string();
    let t_text = "NONE";
    if fields.step_t != () { t_text = fields.step_t.to_string(); }
    let sc_text = fields.sc.to_string();
    let alt = "NONE";
    if fields.alts != () { alt = fields.alts.to_upper(); }
    let pn = typ + size + "-" + length_text + "-F" + f_text + "-P" + p_text + "-M" + m_text;
    if t_text != "NONE" { pn += "-T" + t_text; }
    pn += "-SC" + sc_text;
    if alt != "NONE" { pn += "-" + alt; }
    if typ.starts_with("E-") || typ.starts_with("C-") {
        let suggestion = table("refusals", pn, "standard");
        let message = "not sold on MISUMI US (2019 US catalog)";
        if suggestion != () && suggestion.to_string() != "NONE" { message += "; US standard code: " + suggestion.to_string(); }
        refuse("invalid", message);
    }
    let base = table("step-types", typ, "base");
    if base == () {
        if table("unmodelled", typ, "source") != () { refuse("unmodelled", "valid type, not modelled"); }
        refuse("invalid", "type not listed in the modelled US stepped tables");
    }
    base = base.to_string();
    let family = table("step-types", typ, "family").to_string();
    let row = family + size;
    if table("step", row, "l_min") == () { refuse("invalid", "diameter not listed for stepped shafts (US pp.248, 252)"); }
    let both = family == "PH";
    if both && t_text == "NONE" { refuse("invalid", "both ends stepped types require T (US p.252)"); }
    if !both && t_text != "NONE" { refuse("invalid", "one end stepped types have no T (US p.248)"); }

    let precision = false;
    if alt != "NONE" {
        for option in alt.split("-") {
            if option == "LKC" {
                if precision { refuse("invalid", "duplicate LKC"); }
                precision = true;
            } else {
                refuse("unmodelled", "alteration not modelled for stepped shafts; only LKC (US pp.249, 253)");
            }
        }
    }
    let g6 = table("types", base, "tolerance").to_string() == "g6";
    let diameter = size.to_float();
    let step_p = count(p_text, "P requires 1 mm increments (US pp.248, 252)");
    let step_f = count(f_text, "F requires 1 mm increments (US pp.248, 252)");
    let step_t = 0.0;
    if both { step_t = count(t_text, "T requires 1 mm increments (US p.252)"); }
    let sc = count(sc_text, "SC requires 1 mm increments of at least 0 (US pp.248, 252)");
    let p_min = tnum("step", row, "p_min");
    if g6 { p_min = tnum("step", row, "p_min_g6"); }
    if step_p < p_min || step_p > tnum("step", row, "p_max") { refuse("invalid", "P outside the diameter-specific range (US pp.248, 252)"); }
    let tap_m = thread_key(m_text, row);
    if tap_m + 3.0 > step_p { refuse("invalid", "P requires M + 3 <= P (US pp.248, 252)"); }
    let factor = tnum("step", row, "f_factor_h5");
    if g6 { factor = tnum("step", row, "f_factor_g6"); }
    if step_f < 2.0 || step_f > factor * step_p { refuse("invalid", "F requires 2 <= F <= P x " + factor.to_int().to_string() + " (US pp.248, 252)"); }
    if both && (step_t < 2.0 || step_t > factor * step_p) { refuse("invalid", "T requires 2 <= T <= P x " + factor.to_int().to_string() + " (US p.252)"); }

    let scale = 1.0;
    if precision { scale = 10.0; }
    let length = length_text.to_float();
    let scaled = length * scale;
    if (scaled - scaled.round()).abs() > 0.000001 { refuse("invalid", "L requires 1 mm increments, or 0.1 mm with LKC (US pp.248, 252)"); }
    if precision && diameter - step_p <= 2.0 { refuse("invalid", "LKC is not applicable when D - P <= 2 (US pp.249, 253)"); }
    let maximum = tnum("step", row, "l_max");
    if base == "RSFJ" {
        if diameter > 30.0 { refuse("invalid", "RSFPG and RSFPH require D <= 30 (US pp.248, 252)"); }
        if maximum > 500.0 { maximum = 500.0; }
    }
    if length < tnum("step", row, "l_min") || length > maximum { refuse("invalid", "L outside diameter-specific US stepped shaft range (pp.248, 252)"); }
    let total = length + step_f + step_t;
    if total > tnum("step", row, "y_max") { refuse("invalid", "total length Y exceeds the printed maximum (US pp.248, 252)"); }
    let tap_n = 0.0;
    if both { tap_n = tap_m; }
    if 2.0 * tap_m + 2.0 * tap_n > total { refuse("invalid", "total length Y requires M x 2 per tapped end (US pp.248, 252)"); }
    if both && 2.5 * tap_m + 2.5 * tap_n >= total { refuse("unmodelled", "tap pilot holes from both ends meet (US p.252); the through bore is not modelled"); }
    let flat_length = table("flats", size, "flat_length").to_string();
    if sc + flat_length.to_float() > length { refuse("invalid", "SC + l1 must be <= L (US pp.248, 252)"); }

    let pilot_l = 2.5 * tap_m;
    if pilot_l > total { pilot_l = total; }
    let pilot_r = 2.5 * tap_n;
    let both_ends = 0;
    let right_length = 1.0;
    if both { both_ends = 1; right_length = step_t; }
    let desc = "MISUMI 2019 US pp.248, 252. Thread is cosmetic on a tap drill bore; chamfers and step relief not modelled. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, diameter: size, length: length_text, alts: alt, tap_m: tap_m, tap_n: tap_n,
        pilot_l: pilot_l, pilot_r: pilot_r, flats: 1, flat_at: sc_text, flat_width: table("flats", size, "width").to_string(),
        flat_length: flat_length, step_d: p_text, step_f: f_text, step_t: right_length, both_ends: both_ends };
    let finish = table("types", base, "finish").to_string();
    let material = table("types", base, "material").to_string();
    let props = #{ part_number: pn, finish: finish, material: material, description: desc };
    #{ configuration: size, parameters: params, properties: props }
}
fn number_text(value) {
    let text = value.to_string();
    if text.ends_with(".0") { text = text.sub_string(0, text.len() - 2); }
    text
}
fn fields(configuration, parameters) {
    let alt = ();
    if parameters.alts != "NONE" { alt = parameters.alts; }
    let second = ();
    if parameters.both_ends.to_string().to_float() > 0.0 { second = number_text(parameters.step_t); }
    #{ part_type: parameters.part_type, size: parameters.diameter, length: parameters.length,
       step_f: number_text(parameters.step_f), step_p: number_text(parameters.step_d), thread_m: number_text(parameters.tap_m),
       step_t: second, sc: number_text(parameters.flat_at), alts: alt }
}
