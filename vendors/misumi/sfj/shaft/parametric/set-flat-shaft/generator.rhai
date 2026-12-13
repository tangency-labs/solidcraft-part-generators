// Numeric lookups name incomplete source rows instead of failing in to_float.
fn tnum(tbl, key, column) {
    let cell = table(tbl, key, column);
    if cell == () {
        refuse("invalid", "a table value the reader needs is missing: " + tbl + "/" + key + "/" + column + " has no value");
    }
    if cell.to_string() == "" {
        refuse("invalid", "a table value the reader needs is missing: " + tbl + "/" + key + "/" + column + " has no value");
    }
    cell.to_float()
}
// Dimensions are from the US table; Economy prefixes are always refused.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = fields.size.to_string();
    let alt = "NONE";
    if fields.alts != () { alt = fields.alts.to_upper(); }
    let pn = typ + size + "-" + fields.length.to_string();
    if alt != "NONE" { pn += "-" + alt; }
    if typ.starts_with("E-") || typ.starts_with("C-") {
        let suggestion = table("refusals", pn, "standard");
        let message = "not sold on MISUMI US (2019 US catalog)";
        if suggestion != () && suggestion.to_string() != "NONE" {
            message += "; US standard code: " + suggestion.to_string();
        }
        refuse("invalid", message);
    }
    let material = table("types", typ, "material");
    if material == () {
        let known = table("unmodelled", typ, "source");
        if known != () { refuse("unmodelled", "valid type, not modelled"); }
        if typ.ends_with("PG") || typ.ends_with("PU") || typ.ends_with("PH") || typ.ends_with("HU") {
            refuse("invalid", "stepped types are ordered L-F-P-M[-T]-SC[-LKC] (US pp.248, 252); F, P, T and SC in 1 mm increments");
        }
        for letter in ["T", "C", "W", "Z"] {
            if typ.len() > 1 && typ.ends_with(letter) && table("types", typ.sub_string(0, typ.len() - 1), "material") != () {
                refuse("invalid", "tapped types need a thread after L, for example -M4 (US pp.204-211)");
            }
        }
        refuse("invalid", "type not listed in the modelled US tables");
    }
    let minimum = table("sizes", size, "l_min");
    if minimum == () { refuse("invalid", "diameter not listed on US p.202"); }
    let stock_key = typ + size;
    if typ == "RSFJ" || typ == "ZSFJ" {
        if table("stock", stock_key, "l_min") == () {
            refuse("invalid", "diameter not listed for " + typ + " on US p.202");
        }
    }
    if typ == "ZSFJ" && alt != "NONE" {
        refuse("unmodelled", "ZSFJ stocked fixed dimensions only (US p.202); alterations not modelled");
    }
    let options = alt.split("-");
    for option in options {
        if option.starts_with("WSC") {
            refuse("unmodelled", "CONFLICT: US p.203 prints WSC+W+l1+2<L but the drawing locates two l1 cuts using WSC and X; WSC not modelled pending source clarification");
        }
    }
    let precision = false;
    let fc = "NONE";
    let apos = "NONE";
    for option in options {
        if option == "LKC" {
            if precision { refuse("invalid", "duplicate LKC"); }
            precision = true;
        } else if option.starts_with("FC") && option.len() > 2 {
            if fc != "NONE" { refuse("invalid", "duplicate FC"); }
            fc = option.sub_string(2);
        } else if option.starts_with("A") && option.len() > 1 {
            if apos != "NONE" { refuse("invalid", "duplicate A"); }
            apos = option.sub_string(1);
        } else { refuse("unmodelled", "only FC-A and LKC are supported (US p.203)"); }
    }
    if fc == "NONE" || apos == "NONE" { refuse("invalid", "FC requires one FC length and one A position (US p.203)"); }
    for number in [fc, apos] {
        for digit in number.chars() {
            if !"0123456789".contains(digit.to_string()) { refuse("invalid", "FC and A require nonnegative 1 mm increments (US p.203)"); }
        }
    }
    let cut_length = fc.to_float();
    let cut_start = apos.to_float();
    let scale = 1.0;
    if precision { scale = 10.0; }
    let length = fields.length.to_float();
    let scaled = length * scale;
    if (scaled - scaled.round()).abs() > 0.000001 {
        refuse("invalid", "L requires 1 mm increments, or 0.1 mm with LKC (US pp.202–203)");
    }
    minimum = tnum("sizes", size, "l_min");
    let maximum = tnum("sizes", size, "l_max");
    if typ == "RSFJ" || typ == "ZSFJ" {
        minimum = tnum("stock", stock_key, "l_min");
        maximum = tnum("stock", stock_key, "l_max");
    }
    if typ == "ZSFJ" {
        let allowed = table("stock", stock_key, "fixed_lengths").to_string().split("|");
        let stocked = false;
        for item in allowed {
            if item.to_float() == length { stocked = true; }
        }
        if !stocked { refuse("invalid", "ZSFJ requires a stocked fixed length (US p.202)"); }
    }
    if length < minimum || length > maximum {
        refuse("invalid", "L outside diameter-specific US p.202 range");
    }
    let diameter = fields.size.to_float();
    if cut_length <= 0.0 || cut_length > 3.0*diameter { refuse("invalid", "FC must be positive and <= 3xD (US p.203)"); }
    if 2.0*cut_length > 3.0*diameter && 2.0*cut_length > length { refuse("invalid", "when 1.5xD < FC, FC must be <= L/2 (US p.203)"); }
    if cut_start == 1.0 || cut_start + cut_length > length { refuse("invalid", "A must be 0 or >=2, and A+FC <= L (US p.203)"); }
    let desc = "MISUMI 2019 US pp.202–203. End chamfers not modelled. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, diameter: fields.size, length: fields.length, alts: alt, cut_length: fc, cut_start: apos, cut_depth: table("set-flats", size, "depth").to_string() };
    let finish = table("types", typ, "finish").to_string();
    let props = #{ part_number: pn, finish: finish, material: material.to_string(), description: desc };
    #{ configuration: size.to_string(), parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    let alt = ();
    if parameters.alts != "NONE" { alt = parameters.alts; }
    #{ part_type: parameters.part_type, size: parameters.diameter, length: parameters.length, alts: alt }
}
