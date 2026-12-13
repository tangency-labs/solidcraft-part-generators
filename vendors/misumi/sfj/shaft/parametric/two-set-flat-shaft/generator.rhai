fn number(value) {
    let text = value.to_string();
    parse_float(text)
}
fn require_integer(number, message) {
    for digit in number.chars() {
        let bad = digit_ok(digit);
        if bad { refuse("invalid", message); }
    }
}
fn unique_option(used, label) {
    if used { refuse("invalid", "duplicate " + label); }
}
fn digit_ok(digit) {
    let text = digit.to_string();
    !"0123456789".contains(text)
}
fn unknown_type(typ) {
        let known = table("unmodelled", typ, "source");
        let rule_8 = known != ();
        if rule_8 { refuse("not_modelled", "valid type, not modeled"); }
        let rule_9 = typ.ends_with("PG") || typ.ends_with("PU") || typ.ends_with("PH") || typ.ends_with("HU");
        if rule_9 {
            refuse("invalid", "stepped types are ordered L-F-P-M[-T]-SC[-LKC] (US pp.248, 252); F, P, T and SC in 1 mm increments");
        }
        for letter in ["T", "C", "W", "Z"] {
            let stem = typ.sub_string(0, typ.len() - 1);
            let listed = table("types", stem, "material") != ();
            let rule_10 = typ.len() > 1 && typ.ends_with(letter) && listed;
            if rule_10 {
                refuse("invalid", "tapped types need a thread after L, for example -M4 (US pp.204-211)");
            }
        }
        refuse("invalid", "type not listed in the modeled US tables");
}
// Numeric lookups name incomplete source rows instead of failing in to_float.
fn tnum(tbl, key, column) {
    let label = tbl + "/" + key;
    label += "/" + column;
    let missing = "a table value the reader needs is missing: " + label;
    missing += " has no value";
    let cell = table(tbl, key, column);
    let rule_1 = cell == ();
    if rule_1 {
        refuse("invalid", missing);
    }
    let rule_2 = cell.to_string() == "";
    if rule_2 {
        refuse("invalid", missing);
    }
    number(cell)
}
// Dimensions are from the US table; Economy prefixes are always refused.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = fields.size.to_string();
    let alt = "NONE";
    let rule_3 = fields.alts != ();
    if rule_3 { alt = fields.alts.to_upper(); }
    let pn = typ + size + "-" + fields.length.to_string();
    let rule_4 = alt != "NONE";
    if rule_4 { pn += "-" + alt; }
    let rule_5 = typ.starts_with("E-") || typ.starts_with("C-");
    if rule_5 {
        let suggestion = table("refusals", pn, "standard");
        let message = "not sold on MISUMI US (2019 US catalog)";
        let rule_6 = suggestion != () && suggestion.to_string() != "NONE";
        if rule_6 {
            message += "; US standard code: "; message += suggestion.to_string();
        }
        refuse("invalid", message);
    }
    let material = table("types", typ, "material");
    let rule_7 = material == ();
    if rule_7 {
        unknown_type(typ);
    }
    let minimum = table("sizes", size, "l_min");
    let rule_11 = minimum == ();
    if rule_11 { refuse("invalid", "diameter not listed on US p.202"); }
    let stock_key = typ + size;
    let rule_12 = typ == "RSFJ" || typ == "ZSFJ";
    if rule_12 {
        let rule_13 = table("stock", stock_key, "l_min") == ();
        if rule_13 {
            refuse("invalid", "diameter not listed for this type on US p.202");
        }
    }
    let rule_14 = typ == "ZSFJ" && alt != "NONE";
    if rule_14 {
        refuse("not_modelled", "ZSFJ stocked fixed dimensions only (US p.202); alterations not modeled");
    }
    let options = alt.split("-");
    for option in options {
        let rule_15 = option.starts_with("WSC");
        if rule_15 {
            refuse("not_modelled", "CONFLICT: US p.203 prints WSC+W+l1+2<L but the drawing locates two l1 cuts using WSC and X; WSC not modeled pending source clarification");
        }
    }
    let precision = false;
    let fc = "NONE";
    let apos = "NONE";
    let epos = "NONE";
    for option in options {
        let rule_16 = option == "LKC";
        if rule_16 {
            let rule_17 = precision;
            unique_option(rule_17, "LKC");
            precision = true;
            continue;
        }
        let rule_18 = option.starts_with("WFC") && option.len() > 3;
        if rule_18 {
            let rule_19 = fc != "NONE";
            unique_option(rule_19, "WFC");
            fc = option.sub_string(3);
            continue;
        }
        let rule_20 = option.starts_with("A") && option.len() > 1;
        if rule_20 {
            let rule_21 = apos != "NONE";
            unique_option(rule_21, "A");
            apos = option.sub_string(1);
            continue;
        }
        let rule_22 = option.starts_with("E") && option.len() > 1;
        if rule_22 {
            let rule_23 = epos != "NONE";
            unique_option(rule_23, "E");
            epos = option.sub_string(1);
            continue;
        }
        { refuse("not_modelled", "only WFC-A-E and LKC are supported (US p.203)"); }
    }
    let rule_24 = fc == "NONE" || apos == "NONE" || epos == "NONE";
    if rule_24 { refuse("invalid", "WFC requires one length, A and E (US p.203)"); }
    for number in [fc, apos, epos] {
        require_integer(number, "WFC, A and E require nonnegative 1 mm increments (US p.203)");
    }
    let cut_length = number(fc);
    let cut_start = number(apos);
    let scale = 1.0;
    let rule_26 = precision;
    if rule_26 { scale = 10.0; }
    let length = number(fields.length);
    let scaled = length * scale;
    let receiver_1 = (scaled - scaled.round());
    let rule_27 = receiver_1.abs() > 0.000001;
    if rule_27 {
        refuse("invalid", "L requires 1 mm increments, or 0.1 mm with LKC (US pp.202–203)");
    }
    minimum = tnum("sizes", size, "l_min");
    let maximum = tnum("sizes", size, "l_max");
    let rule_28 = typ == "RSFJ" || typ == "ZSFJ";
    if rule_28 {
        minimum = tnum("stock", stock_key, "l_min");
        maximum = tnum("stock", stock_key, "l_max");
    }
    let rule_29 = typ == "ZSFJ";
    if rule_29 {
        let receiver_2 = table("stock", stock_key, "fixed_lengths");
        let receiver_3 = receiver_2.to_string();
        let allowed = receiver_3.split("|");
        let stocked = false;
        for item in allowed {
            let rule_30 = number(item) == length;
            if rule_30 { stocked = true; }
        }
        let rule_31 = !stocked;
        if rule_31 { refuse("invalid", "ZSFJ requires a stocked fixed length (US p.202)"); }
    }
    let rule_32 = length < minimum || length > maximum;
    if rule_32 {
        refuse("invalid", "L outside diameter-specific US p.202 range");
    }
    let diameter = number(fields.size);
    let rule_33 = cut_length <= 0.0 || cut_length > 3.0*diameter;
    if rule_33 { refuse("invalid", "WFC must be positive and <= 3xD (US p.203)"); }
    let rule_34 = 2.0*cut_length > 3.0*diameter && 4.0*cut_length > length;
    if rule_34 { refuse("invalid", "when 1.5xD < WFC, 2WFC must be <= L/2 (US p.203)"); }
    let rule_35 = cut_start == 1.0 || cut_start + cut_length > length;
    if rule_35 { refuse("invalid", "A must be 0 or >=2, and A+FC <= L (US p.203)"); }
    let cut_end = number(epos);
    let separation_end = cut_start + 2.0*cut_length + cut_end + 2.0;
    let rule_36 = cut_end == 1.0 || separation_end >= length;
    if rule_36 {
        refuse("invalid", "A and E must be 0 or >=2; machined areas require >2 mm separation (US p.203)");
    }
    let desc = "MISUMI 2019 US pp.202–203. End chamfers not modeled. Relative flat orientation is random in the catalog; coplanar depiction is appearance only. Not made, endorsed or checked by MISUMI.";
    let receiver_4 = table("set_flats", size, "depth");
    let params = #{ part_type: typ, diameter: fields.size, length: fields.length, alts: alt, cut_length: fc, cut_start: apos, cut_end: epos, cut_depth: receiver_4.to_string() };
    let receiver_5 = table("types", typ, "finish");
    let finish = receiver_5.to_string();
    let props = #{ part_number: pn, finish: finish, material: material.to_string(), description: desc };
    #{ configuration: size.to_string(), parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    let alt = ();
    let rule_37 = parameters.alts != "NONE";
    if rule_37 { alt = parameters.alts; }
    #{ part_type: parameters.part_type, size: parameters.diameter, length: parameters.length, alts: alt }
}
