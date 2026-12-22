fn number(value) {
    let text = value.to_string();
    parse_float(text)
}
fn unique_option(used, label) {
    if used { refuse("invalid", "duplicate " + label); }
}
fn sc_first(lkc_seen) {
    if lkc_seen { refuse("invalid", "SC comes before LKC (US pp.207, 211)"); }
}
fn digit_ok(digit) {
    let text = digit.to_string();
    !"0123456789".contains(text)
}
// Tapped shafts, US printed pages 204-211: one end (T), one end with wrench flats (C), both ends (W), both ends with wrench flats (Z).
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
fn thread_key(text, row, base) {
    let listed = false;
    let receiver_2 = table("tap", row, "m_options");
    let receiver_3 = receiver_2.to_string();
    for item in receiver_3.split("|") {
        let rule_4 = item == text;
        if rule_4 { listed = true; }
    }
    let rule_5 = !listed;
    let message = "M" + text;
    message += " is not in the thread selection for " + row;
    message += " (US pp.204-211)";
    if rule_5 { refuse("invalid", message); }
    let receiver_4 = table("types", base, "tolerance");
    let receiver_5 = table("tap", row, "m_g6_only");
    let rule_6 = receiver_4.to_string() == "h5" && receiver_5.to_string() == text;
    if rule_6 {
        refuse("invalid", "M" + text + " applies to g6 diameter tolerance only (US p.204 note)");
    }
    number(text)
}
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = fields.size.to_string();
    let length_text = fields.length.to_string();
    // "" is an absent field: no text in a code can be read as one.
    let m_text = "";
    if fields.thread_m != () { m_text = fields.thread_m.to_upper(); }
    let n_text = "";
    let rule_7 = fields.thread_n != ();
    if rule_7 { n_text = fields.thread_n.to_upper(); }
    let alt = "NONE";
    let options = [];
    let rule_8 = fields.alts != ();
    if rule_8 { alt = fields.alts.to_upper(); options = alt.split("-"); }
    let pn = typ + size + "-" + length_text + "-M" + m_text;
    if rule_7 { pn += "-N" + n_text; }
    if rule_8 { pn += "-" + alt; }
    let family = "NONE";
    let base = typ;
    for letter in ["T", "C", "W", "Z"] {
            let stem = typ.sub_string(0, typ.len() - 1);
            let listed = table("types", stem, "material") != ();
        let rule_13 = typ.len() > 1 && typ.ends_with(letter);
        if rule_13 {
            family = letter;
            base = stem;
        }
    }
    let missing_base = table("types", base, "material") == ();
    let rule_14 = family == "NONE" || base == "ZSFJ" || missing_base;
    if rule_14 {
        let rule_16 = table("types", typ, "material") != ();
        if rule_16 { refuse("invalid", "a thread applies to the tapped types only (T, C, W, Z; US pp.204-211)"); }
        refuse("invalid", "type not listed in the modeled US tables");
    }
    let row = family + size;
    let rule_17 = table("tap", row, "l_min") == ();
    if rule_17 { refuse("invalid", "diameter not listed for this tapped type (US pp.204-211)"); }
    let both = family == "W" || family == "Z";
    let flat = family == "C" || family == "Z";
    let changed = "thread alterations MD, ND, MSC and NSC are not modeled (US pp.205-211)";
    if m_text == "" { refuse("invalid", "tapped types need a thread after L, for example -M4 (US pp.204-211)"); }
    let fine_m = m_text.starts_with("D") || m_text.starts_with("SC");
    if fine_m { refuse("not_modelled", changed); }
    let rule_18 = both && n_text == "";
    if rule_18 { refuse("invalid", "both ends tapped types require M and N (US pp.208-211)"); }
    let rule_19 = !both && n_text != "";
    if rule_19 { refuse("invalid", "one end tapped types take M only (US pp.204-207)"); }
    let fine_n = n_text.starts_with("D") || n_text.starts_with("SC");
    if fine_n { refuse("not_modelled", changed); }
    let tap_m = thread_key(m_text, row, base);
    let tap_n = 0.0;
    let rule_20 = both;
    if rule_20 { tap_n = thread_key(n_text, row, base); }

    let precision = false;
    let sc = "NONE";
    for option in options {
            let rule_22 = option == "LKC";
            if rule_22 {
                let rule_23 = precision;
                unique_option(rule_23, "LKC");
                precision = true;
                continue;
        }
        let sc_value = option.sub_string(2);
        let sc_integer = whole(sc_value);
        let rule_24 = flat && option.starts_with("SC") && sc_integer;
        if rule_24 {
                let rule_25 = sc != "NONE";
                unique_option(rule_25, "SC");
                sc_first(precision);
                sc = option.sub_string(2);
                continue;
        }
        // pp.205, 207 and 211 offer no WSC.
        let rule_26 = family == "W" && option.starts_with("WSC");
        if rule_26 {
                refuse("not_modelled", "CONFLICT: US pp.203, 209 print WSC+W+l1+2<L but the drawing locates two l1 cuts using WSC and X; WSC not modeled pending source clarification");
            }
            refuse("not_modelled", "alteration not modeled for tapped shafts; only LKC, and SC on wrench flat types (US pp.204-211)");
    }
    let rule_27 = flat && sc == "NONE";
    if rule_27 { refuse("invalid", "wrench flat types require SC (US pp.206, 210)"); }

    let scale = 1.0;
    let rule_28 = precision;
    if rule_28 { scale = 10.0; }
    let length = number(length_text);
    let scaled = length * scale;
    let receiver_6 = (scaled - scaled.round());
    let rule_29 = receiver_6.abs() > 0.000001;
    if rule_29 { refuse("invalid", "L requires 1 mm increments, or 0.1 mm with LKC (US pp.204-211)"); }
    let minimum = tnum("tap", row, "l_min");
    let receiver_7 = table("types", base, "tolerance");
    let rule_30 = receiver_7.to_string() == "g6";
    if rule_30 { minimum = tnum("tap", row, "l_min_g6"); }
    let maximum = tnum("tap", row, "l_max");
    let diameter = number(size);
    let rule_31 = base == "RSFJ";
    if rule_31 {
        let rule_32 = diameter > 30.0;
        if rule_32 { refuse("invalid", "RSFJ tapped types require D <= 30 (US pp.204-211)"); }
        let rule_33 = maximum > 500.0;
        if rule_33 { maximum = 500.0; }
    }
    let rule_34 = length < minimum || length > maximum;
    if rule_34 { refuse("invalid", "L outside diameter-specific US tapped shaft range (pp.204-211)"); }
    let rule_35 = 2.0 * tap_m + 2.0 * tap_n > length;
    if rule_35 { refuse("invalid", "L requires M x 2 + N x 2 <= L (US pp.204-211)"); }
    let rule_36 = both && 2.5 * tap_m + 2.5 * tap_n >= length;
    if rule_36 {
        refuse("not_modelled", "tap pilot holes from both ends meet (US pp.208, 210); the through bore is not modeled");
    }

    let flats = 0;
    let flat_at = "0";
    let flat_width = size;
    let flat_length = "1";
    let rule_37 = flat;
    if rule_37 {
        flats = 1;
        flat_at = sc;
        let receiver_8 = table("flats", size, "width");
        flat_width = receiver_8.to_string();
        let receiver_9 = table("flats", size, "flat_length");
        flat_length = receiver_9.to_string();
        let rule_38 = number(sc) + number(flat_length) > length;
        if rule_38 { refuse("invalid", "SC + l1 must be <= L (US pp.206, 210)"); }
    }
    let pilot_l = 2.5 * tap_m;
    let rule_39 = pilot_l > length;
    if rule_39 { pilot_l = length; }
    let pilot_r = 2.5 * tap_n;
    let rule_40 = pilot_r > length;
    if rule_40 { pilot_r = length; }
    let desc = "MISUMI 2019 US pp.204-211. Thread is cosmetic on a tap drill bore; end chamfers not modeled. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, diameter: size, length: length_text, alts: alt, tap_m: tap_m, tap_n: tap_n,
        pilot_l: pilot_l, pilot_r: pilot_r, flats: flats, flat_at: flat_at, flat_width: flat_width, flat_length: flat_length };
    let receiver_10 = table("types", base, "finish");
    let finish = receiver_10.to_string();
    let receiver_11 = table("types", base, "material");
    let material = receiver_11.to_string();
    let props = #{ part_number: pn, finish: finish, material: material, description: desc };
    #{ configuration: size, parameters: params, properties: props }
}
fn number_text(value) {
    let text = value.to_string();
    let rule_41 = text.ends_with(".0");
    if rule_41 { text = text.sub_string(0, text.len() - 2); }
    text
}
fn fields(configuration, parameters) {
    let alt = ();
    let rule_42 = parameters.alts != "NONE";
    if rule_42 { alt = parameters.alts; }
    let second = ();
    let receiver_12 = parameters.tap_n.to_string();
    let rule_43 = number(receiver_12) > 0.0;
    if rule_43 { second = number_text(parameters.tap_n); }
    #{ part_type: parameters.part_type, size: parameters.diameter, length: parameters.length,
       thread_m: number_text(parameters.tap_m), thread_n: second, alts: alt }
}
