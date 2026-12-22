fn number(value) {
    let text = value.to_string();
    parse_float(text)
}
fn unique_option(used, label) {
    if used { refuse("invalid", "duplicate " + label); }
}
fn digit_ok(digit) {
    let text = digit.to_string();
    !"0123456789".contains(text)
}
// Stepped and tapped shafts with wrench flats, US printed pages 248 (one end) and 252 (both ends).
fn whole(text) {
    let padded = text.len() > 1 && text.starts_with("0");
    let rule_1 = text == "" || padded;
    if rule_1 { return false; }
    for digit in text.chars() {
        let rule_2 = digit_ok(digit);
        if rule_2 { return false; }
    }
    true
}
fn tnum(tbl, key, column) {
    let label = tbl + "/" + key;
    label += "/" + column;
    let missing = "a table value the reader needs is missing: " + label;
    missing += " has no value";
    let cell = table(tbl, key, column);
    let rule_3 = cell == () || cell.to_string() == "";
    if rule_3 {
        refuse("invalid", missing);
    }
    let receiver_1 = cell.to_string();
    number(receiver_1)
}
fn thread_key(text, row) {
    let listed = false;
    let receiver_2 = table("step", row, "m_options");
    let receiver_3 = receiver_2.to_string();
    for item in receiver_3.split("|") {
        let rule_4 = item == text;
        if rule_4 { listed = true; }
    }
    let rule_5 = !listed;
    if rule_5 { refuse("invalid", "M" + text + " is not in the thread selection for this diameter (US pp.248, 252)"); }
    number(text)
}
fn count(text, message) {
    let rule_6 = !whole(text);
    if rule_6 { refuse("invalid", message); }
    number(text)
}
fn numeral(text) {
    for digit in text.chars() {
        let bad = digit.to_string() != "." && digit_ok(digit);
        if bad { return false; }
    }
    true
}
fn refuse_order(family, tail) {
    let text = "-";
    if tail != () { text += tail.to_upper(); }
    if text.contains("-MD") { refuse("not_modelled", "thread alteration MD is not modeled (US pp.249, 253)"); }
    let order = "L-F-P-M-SC[-LKC]";
    if family == "PH" { order = "L-F-P-M-T-SC[-LKC]"; }
    refuse("invalid", "stepped types are ordered " + order + " (US pp.248, 252); F, P, T and SC in 1 mm increments");
}
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = fields.size.to_string();
    let base = table("step_types", typ, "base");
    let rule_13 = base == ();
    if rule_13 {
        refuse("invalid", "type not listed in the modeled US stepped tables");
    }
    base = base.to_string();
    let receiver_4 = table("step_types", typ, "family");
    let family = receiver_4.to_string();
    if fields.step_f == () { refuse_order(family, fields.tail); }
    let m_text = fields.thread_m.to_upper();
    let plain = numeral(m_text);
    if !plain { refuse_order(family, "M" + m_text); }
    let length_text = fields.length.to_string();
    let f_text = fields.step_f.to_string();
    let p_text = fields.step_p.to_string();
    let t_text = "NONE";
    let rule_7 = fields.step_t != ();
    if rule_7 { t_text = fields.step_t.to_string(); }
    let sc_text = fields.sc.to_string();
    let alt = "NONE";
    let options = [];
    let rule_8 = fields.alts != ();
    if rule_8 { alt = fields.alts.to_upper(); options = alt.split("-"); }
    let pn = typ + size + "-" + length_text;
    pn += "-F" + f_text + "-P" + p_text;
    pn += "-M" + m_text;
    let rule_9 = t_text != "NONE";
    if rule_9 { pn += "-T" + t_text; }
    pn += "-SC" + sc_text;
    if rule_8 { pn += "-" + alt; }
    let row = family + size;
    let rule_15 = table("step", row, "l_min") == ();
    if rule_15 { refuse("invalid", "diameter not listed for stepped shafts (US pp.248, 252)"); }
    let both = family == "PH";
    let rule_16 = both && t_text == "NONE";
    if rule_16 { refuse("invalid", "both ends stepped types require T (US p.252)"); }
    let rule_17 = !both && t_text != "NONE";
    if rule_17 { refuse("invalid", "one end stepped types have no T (US p.248)"); }

    let precision = false;
    for option in options {
            let rule_19 = option == "LKC";
            if rule_19 {
                let rule_20 = precision;
                unique_option(rule_20, "LKC");
                precision = true;
                continue;
            }
            refuse("not_modelled", "alteration not modeled for stepped shafts; only LKC (US pp.249, 253)");
    }
    let receiver_5 = table("types", base, "tolerance");
    let g6 = receiver_5.to_string() == "g6";
    let diameter = number(size);
    let step_p = count(p_text, "P requires 1 mm increments (US pp.248, 252)");
    let step_f = count(f_text, "F requires 1 mm increments (US pp.248, 252)");
    let step_t = 0.0;
    let rule_21 = both;
    if rule_21 { step_t = count(t_text, "T requires 1 mm increments (US p.252)"); }
    let sc = count(sc_text, "SC requires 1 mm increments of at least 0 (US pp.248, 252)");
    let p_min = tnum("step", row, "p_min");
    let rule_22 = g6;
    if rule_22 { p_min = tnum("step", row, "p_min_g6"); }
    let rule_23 = step_p < p_min || step_p > tnum("step", row, "p_max");
    if rule_23 { refuse("invalid", "P outside the diameter-specific range (US pp.248, 252)"); }
    let tap_m = thread_key(m_text, row);
    let rule_24 = tap_m + 3.0 > step_p;
    if rule_24 { refuse("invalid", "P requires M + 3 <= P (US pp.248, 252)"); }
    let factor = tnum("step", row, "f_factor_h5");
    let times = table("step", row, "f_factor_h5");
    let rule_25 = g6;
    if rule_25 { factor = tnum("step", row, "f_factor_g6"); times = table("step", row, "f_factor_g6"); }
    times = times.to_string();
    let rule_26 = step_f < 2.0 || step_f > factor * step_p;
    if rule_26 { refuse("invalid", "F requires 2 <= F <= P x " + times + " (US pp.248, 252)"); }
    let t_bad = step_t < 2.0 || step_t > factor * step_p;
    let rule_27 = both && t_bad;
    if rule_27 { refuse("invalid", "T requires 2 <= T <= P x " + times + " (US p.252)"); }

    let scale = 1.0;
    let rule_28 = precision;
    if rule_28 { scale = 10.0; }
    let length = number(length_text);
    let scaled = length * scale;
    let receiver_6 = (scaled - scaled.round());
    let rule_29 = receiver_6.abs() > 0.000001;
    if rule_29 { refuse("invalid", "L requires 1 mm increments, or 0.1 mm with LKC (US pp.248, 252)"); }
    let rule_30 = precision && diameter - step_p <= 2.0;
    if rule_30 { refuse("invalid", "LKC is not applicable when D - P <= 2 (US pp.249, 253)"); }
    let maximum = tnum("step", row, "l_max");
    let rule_31 = base == "RSFJ";
    if rule_31 {
        let rule_32 = diameter > 30.0;
        if rule_32 { refuse("invalid", "RSFPG and RSFPH require D <= 30 (US pp.248, 252)"); }
        let rule_33 = maximum > 500.0;
        if rule_33 { maximum = 500.0; }
    }
    let rule_34 = length < tnum("step", row, "l_min") || length > maximum;
    if rule_34 { refuse("invalid", "L outside diameter-specific US stepped shaft range (pp.248, 252)"); }
    let total = length + step_f + step_t;
    let rule_35 = total > tnum("step", row, "y_max");
    if rule_35 { refuse("invalid", "total length Y exceeds the printed maximum (US pp.248, 252)"); }
    let tap_n = 0.0;
    let rule_36 = both;
    if rule_36 { tap_n = tap_m; }
    let rule_37 = 2.0 * tap_m + 2.0 * tap_n > total;
    if rule_37 { refuse("invalid", "total length Y requires M x 2 per tapped end (US pp.248, 252)"); }
    let rule_38 = both && 2.5 * tap_m + 2.5 * tap_n >= total;
    if rule_38 { refuse("not_modelled", "tap pilot holes from both ends meet (US p.252); the through bore is not modeled"); }
    let receiver_7 = table("flats", size, "flat_length");
    let flat_length = receiver_7.to_string();
    let rule_39 = sc + number(flat_length) > length;
    if rule_39 { refuse("invalid", "SC + l1 must be <= L (US pp.248, 252)"); }

    let pilot_l = 2.5 * tap_m;
    let rule_40 = pilot_l > total;
    if rule_40 { pilot_l = total; }
    let pilot_r = 2.5 * tap_n;
    let both_ends = 0;
    let right_length = 1.0;
    let rule_41 = both;
    if rule_41 { both_ends = 1; right_length = step_t; }
    let desc = "MISUMI 2019 US pp.248, 252. Thread is cosmetic on a tap drill bore; chamfers and step relief not modeled. Not made, endorsed or checked by MISUMI.";
    let receiver_8 = table("flats", size, "width");
    let params = #{ part_type: typ, diameter: size, length: length_text, alts: alt, tap_m: tap_m, tap_n: tap_n,
        pilot_l: pilot_l, pilot_r: pilot_r, flats: 1, flat_at: sc_text, flat_width: receiver_8.to_string(),
        flat_length: flat_length, step_d: p_text, step_f: f_text, step_t: right_length, both_ends: both_ends };
    let receiver_9 = table("types", base, "finish");
    let finish = receiver_9.to_string();
    let receiver_10 = table("types", base, "material");
    let material = receiver_10.to_string();
    let props = #{ part_number: pn, finish: finish, material: material, description: desc };
    #{ configuration: size, parameters: params, properties: props }
}
fn number_text(value) {
    let text = value.to_string();
    let rule_42 = text.ends_with(".0");
    if rule_42 { text = text.sub_string(0, text.len() - 2); }
    text
}
fn fields(configuration, parameters) {
    let alt = ();
    let rule_43 = parameters.alts != "NONE";
    if rule_43 { alt = parameters.alts; }
    let second = ();
    let receiver_11 = parameters.both_ends.to_string();
    let rule_44 = number(receiver_11) > 0.0;
    if rule_44 { second = number_text(parameters.step_t); }
    #{ part_type: parameters.part_type, size: parameters.diameter, length: parameters.length,
       step_f: number_text(parameters.step_f), step_p: number_text(parameters.step_d), thread_m: number_text(parameters.tap_m),
       step_t: second, sc: number_text(parameters.flat_at), alts: alt }
}
