fn tnum(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () || value.to_string() == "" {
        refuse("invalid", "a table value the reader needs is missing: "+tbl+"/"+key+"/"+column+" has no value");
    }
    parse_float(value.to_string())
}

fn resolve(fields) {
    let code = fields.code.to_upper();
    let reason = table("refusals", code, "reason");
    if reason != () { refuse("invalid", reason.to_string()); }
    if code.starts_with("EGR") { return rail(code); }
    let kind = table("configurations", code, "kind");
    if kind == () { refuse("not_modelled", "Outside the enumerated EG configurations; see p.44-46 ordering rules and codes.txt refusals"); }
    let props = #{ part_number: code, description: "HIWIN EG catalogue envelope, p.57-59. Nominal mounting bores; thread helix, flange profile and raceways not modelled. Not made, endorsed or checked by HIWIN." };
    #{ configuration: code.to_string(), parameters: #{ code: code }, properties: props }
}
fn fields(configuration, parameters) {
    #{ code: parameters.code.to_string() }
}

// Printed ordering grammar pp.45-46 and length rule p.56, Eq.2.2.
fn rail(code) {
    let size = code.sub_string(3, 2);
    let pitch = table("rails", size, "P");
    if pitch == () { refuse("invalid", "EG rail sizes are 15, 20, 25, 30, 35 (p.45)"); }
    let mounting = code.sub_string(5, 1);
    if mounting == "T" { refuse("not_modelled", "Bottom rail mounting T has no printed tapped-hole dimensions (pp.57-59)"); }
    if mounting != "R" && mounting != "U" { refuse("invalid", "Rail mounting must be R/U (top) or T (bottom), p.45"); }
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
    if length < minimum || length > maximum { refuse("invalid", "Rail length outside catalogue minimum/maximum (pp.46,56; stainless note 4)"); }
    let step = tnum("rails", size, "P");
    let es = tnum("rails", size, "Es");
    let count = ((length-2.0*es)/step).floor().to_int()+1;
    let end_distance = (length-(count-1).to_float()*step)/2.0;
    if end_distance < es || end_distance > step/2.0 {
        refuse("invalid", "Symmetric rail end distance must be between Es and P/2 (p.56 Eq.2.2)");
    }
    let base = "EGR"+size+"R";
    if size == "15" { base += "160"; }
    if size == "20" || size == "30" { base += "1000"; }
    if size == "25" { base += "640"; }
    if size == "35" { base += "840"; }
    let params = #{ code: code, rail_length: length.to_string()+" mm",
                   rail_end: end_distance.to_string()+" mm", rail_count: count.to_string() };
    #{ configuration: base.to_string(), parameters: params,
       properties: #{ part_number: code, description: "HIWIN EG rail, printed dimensions pp.56-59. Raceway profile not modelled. Not made, endorsed or checked by HIWIN." } }
}
