// Tapped shafts, US printed pages 204-211: one end (T), one end with wrench flats (C), both ends (W), both ends with wrench flats (Z).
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
fn thread_key(text, row, base) {
    let listed = false;
    for item in table("tap", row, "m_options").to_string().split("|") {
        if item == text { listed = true; }
    }
    if !listed { refuse("invalid", "M" + text + " is not in the thread selection for " + row + " (US pp.204-211)"); }
    if table("types", base, "tolerance").to_string() == "h5" && table("tap", row, "m_g6_only").to_string() == text {
        refuse("invalid", "M" + text + " applies to g6 diameter tolerance only (US p.204 note)");
    }
    text.to_float()
}
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = fields.size.to_string();
    let length_text = fields.length.to_string();
    let m_text = fields.thread_m.to_string();
    let n_text = "NONE";
    if fields.thread_n != () { n_text = fields.thread_n.to_string(); }
    let alt = "NONE";
    if fields.alts != () { alt = fields.alts.to_upper(); }
    let pn = typ + size + "-" + length_text + "-M" + m_text;
    if n_text != "NONE" { pn += "-N" + n_text; }
    if alt != "NONE" { pn += "-" + alt; }
    if typ.starts_with("E-") || typ.starts_with("C-") {
        let suggestion = table("refusals", pn, "standard");
        let message = "not sold on MISUMI US (2019 US catalog)";
        if suggestion != () && suggestion.to_string() != "NONE" { message += "; US standard code: " + suggestion.to_string(); }
        refuse("invalid", message);
    }
    let family = "NONE";
    let base = typ;
    for letter in ["T", "C", "W", "Z"] {
        if typ.len() > 1 && typ.ends_with(letter) {
            family = letter;
            base = typ.sub_string(0, typ.len() - 1);
        }
    }
    if family == "NONE" || base == "ZSFJ" || table("types", base, "material") == () {
        if table("unmodelled", typ, "source") != () { refuse("unmodelled", "valid type, not modelled"); }
        if table("types", typ, "material") != () { refuse("invalid", "a thread applies to the tapped types only (T, C, W, Z; US pp.204-211)"); }
        refuse("invalid", "type not listed in the modelled US tables");
    }
    let row = family + size;
    if table("tap", row, "l_min") == () { refuse("invalid", "diameter not listed for this tapped type (US pp.204-211)"); }
    let both = family == "W" || family == "Z";
    let flat = family == "C" || family == "Z";
    if both && n_text == "NONE" { refuse("invalid", "both ends tapped types require M and N (US pp.208-211)"); }
    if !both && n_text != "NONE" { refuse("invalid", "one end tapped types take M only (US pp.204-207)"); }
    let tap_m = thread_key(m_text, row, base);
    let tap_n = 0.0;
    if both { tap_n = thread_key(n_text, row, base); }

    let precision = false;
    let sc = "NONE";
    if alt != "NONE" {
        for option in alt.split("-") {
            if option == "LKC" {
                if precision { refuse("invalid", "duplicate LKC"); }
                precision = true;
            } else if flat && option.starts_with("SC") && whole(option.sub_string(2)) {
                if sc != "NONE" { refuse("invalid", "duplicate SC"); }
                sc = option.sub_string(2);
            } else if option.starts_with("WSC") {
                refuse("unmodelled", "CONFLICT: US p.203 prints WSC+W+l1+2<L but the drawing locates two l1 cuts using WSC and X; WSC not modelled pending source clarification");
            } else {
                refuse("unmodelled", "alteration not modelled for tapped shafts; only LKC, and SC on wrench flat types (US pp.204-211)");
            }
        }
    }
    if flat && sc == "NONE" { refuse("invalid", "wrench flat types require SC (US pp.206, 210)"); }

    let scale = 1.0;
    if precision { scale = 10.0; }
    let length = length_text.to_float();
    let scaled = length * scale;
    if (scaled - scaled.round()).abs() > 0.000001 { refuse("invalid", "L requires 1 mm increments, or 0.1 mm with LKC (US pp.204-211)"); }
    let minimum = tnum("tap", row, "l_min");
    if table("types", base, "tolerance").to_string() == "g6" { minimum = tnum("tap", row, "l_min_g6"); }
    let maximum = tnum("tap", row, "l_max");
    let diameter = size.to_float();
    if base == "RSFJ" {
        if diameter > 30.0 { refuse("invalid", "RSFJ tapped types require D <= 30 (US pp.204-211)"); }
        if maximum > 500.0 { maximum = 500.0; }
    }
    if length < minimum || length > maximum { refuse("invalid", "L outside diameter-specific US tapped shaft range (pp.204-211)"); }
    if 2.0 * tap_m + 2.0 * tap_n > length { refuse("invalid", "L requires M x 2 + N x 2 <= L (US pp.204-211)"); }
    if both && 2.5 * tap_m + 2.5 * tap_n >= length {
        refuse("unmodelled", "tap pilot holes from both ends meet (US pp.208, 210); the through bore is not modelled");
    }

    let flats = 0;
    let flat_at = "0";
    let flat_width = size;
    let flat_length = "1";
    if flat {
        flats = 1;
        flat_at = sc;
        flat_width = table("flats", size, "width").to_string();
        flat_length = table("flats", size, "flat_length").to_string();
        if sc.to_float() + flat_length.to_float() > length { refuse("invalid", "SC + l1 must be <= L (US pp.206, 210)"); }
    }
    let pilot_l = 2.5 * tap_m;
    if pilot_l > length { pilot_l = length; }
    let pilot_r = 2.5 * tap_n;
    if pilot_r > length { pilot_r = length; }
    let desc = "MISUMI 2019 US pp.204-211. Thread is cosmetic on a tap drill bore; end chamfers not modelled. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, diameter: size, length: length_text, alts: alt, tap_m: tap_m, tap_n: tap_n,
        pilot_l: pilot_l, pilot_r: pilot_r, flats: flats, flat_at: flat_at, flat_width: flat_width, flat_length: flat_length };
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
    if parameters.tap_n.to_string().to_float() > 0.0 { second = number_text(parameters.tap_n); }
    #{ part_type: parameters.part_type, size: parameters.diameter, length: parameters.length,
       thread_m: number_text(parameters.tap_m), thread_n: second, alts: alt }
}
