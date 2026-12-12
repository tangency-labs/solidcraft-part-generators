fn resolve(fields) {
    // Rhai replace mutates its receiver and returns unit, not the string.
    let code = fields.ordering_code.to_upper();
    code.replace(" ", "");
    if code.starts_with("HGR") { return rail(code); }
    let row = table("codes", code, "configuration");
    if row == () {
        let reason = table("refusals", code, "reason");
        if reason != () { refuse("invalid", reason.to_string()); }
        refuse("not_modelled", "Catalog grammar p.22-23: this code has no modelled configuration; see sample codes");
    }
    #{ configuration: row.to_string(), parameters: #{ ordering_code: code }, properties: #{ part_number: code, description: "HIWIN HG draft catalog envelopes, G99TE24-2410 p.38-43. Flange and raceways not modelled; end envelopes appearance, approximate. Not made, endorsed or checked by HIWIN." } }
}
fn fields(configuration, parameters) {
    #{ ordering_code: parameters.ordering_code }
}

// Standard interchangeable rails: S7 printed p.23, p.37, pp.38-43.
fn num(value) {
    if value == () { refuse("invalid", "a table value the reader needs is missing: rail has no value, S7 pp.38-43"); }
    parse_float(value.to_string())
}
fn rail(code) {
    if code.len() < 7 { refuse("invalid", "rail fields: HGR<size><R|T><length>, S7 p.23"); }
    let size = code.sub_string(3, 2);
    if table("rails", size, "WR") == () { refuse("invalid", "size: expected 15,20,25,30,35,45,55,65, S7 p.23"); }
    let mounting = code.sub_string(5, 1);
    if mounting != "R" && mounting != "T" { refuse("invalid", "rail mounting: expected R or T, S7 p.23"); }
    let pos = 6;
    let digits = "";
    let dots = 0;
    while pos < code.len() {
        let ch = code.sub_string(pos, 1);
        if ch == "." { dots += 1; }
        else if !"0123456789".contains(ch) { break; }
        digits += ch;
        pos += 1;
    }
    if digits == "" || dots > 1 || digits.starts_with(".") || digits.ends_with(".") {
        refuse("invalid", "rail length: expected positive decimal millimeters, S7 pp.23,37");
    }
    let length = parse_float(digits);
    let tail = code.sub_string(pos);
    if tail.starts_with("E") { refuse("not_modelled", "special rail E: geometry unspecified, S7 p.23"); }
    if tail.starts_with("C") || tail.starts_with("H") || tail.starts_with("P") { tail = tail.sub_string(1); }
    let stainless = false;
    if tail.starts_with("M") { stainless = true; tail = tail.sub_string(1); }
    if tail == "+RC" { refuse("not_modelled", "reinforced cap RC: accessory not modeled, S7 p.23"); }
    if tail != "" { refuse("invalid", "rail suffix: accuracy C/H/P, material M, option RC only, S7 p.23"); }
    let limit = 4000.0;
    if stainless {
        if size != "15" && size != "20" && size != "25" { refuse("invalid", "material M: sizes 15,20,25 only, S7 p.23 note 5"); }
        limit = 2000.0;
    }
    let pitch = num(table("rails", size, "P"));
    let es = num(table("rails", size, "Es"));
    if length > limit { refuse("invalid", "rail length: exceeds material maximum, S7 p.37 table 2-1-27"); }
    if length < 2.0*es { refuse("invalid", "rail length: below twice Es, S7 p.37 table 2-1-27"); }
    let count = floor((length-2.0*es)/pitch).to_int()+1;
    let end_dist = (length-(count-1)*pitch)/2.0;
    if end_dist > pitch/2.0+0.000000001 { refuse("invalid", "rail end distance: exceeds P/2, S7 p.37"); }
    let prefix = "c3_";
    let config = "HGR20R1000";
    if mounting == "T" { prefix = "c4_"; config = "HGR25T640"; }
    let params = #{ ordering_code: code };
    params[prefix+"rail_length"] = length.to_string();
    params[prefix+"rail_width"] = table("rails", size, "WR").to_string();
    params[prefix+"rail_height"] = table("rails", size, "HR").to_string();
    params[prefix+"pitch"] = pitch.to_string();
    params[prefix+"end_distance"] = end_dist.to_string();
    params[prefix+"hole_count"] = count.to_string();
    if mounting == "R" {
        params[prefix+"rail_bore"] = table("rails", size, "d").to_string();
        params[prefix+"counterbore"] = table("rails", size, "D").to_string();
        params[prefix+"counterbore_depth"] = table("rails", size, "h").to_string();
    } else {
        params[prefix+"dynamic_bore"] = table("rails", size, "tap").to_string();
        params[prefix+"rail_tap_depth"] = table("rails", size, "hT").to_string();
    }
    #{ configuration: config, parameters: params, properties: #{ part_number: code, description: "HIWIN HG standard rail envelope, S7 pp.23,37-43. Raceways not modeled." } }
}
