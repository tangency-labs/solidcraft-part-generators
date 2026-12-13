fn resolve(fields) {
    // Rhai replace mutates its receiver and returns unit, not the string.
    let code = fields.ordering_code.to_upper();
    code.replace(" ", "");
    if code.starts_with("HGR") { return rail(code); }
    block_or_set(code)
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
        if ch != "." && !"0123456789".contains(ch) { break; }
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

// Model number fields: S7 printed pp.22-23. Dimensions: pp.38-43.
fn take_field(tail, values) {
    for value in values {
        if tail.starts_with(value) { return value; }
    }
    ""
}
// Keep accessory validation outside the assembly parser's control flow.
fn accessories(tail) {
    if !tail.starts_with("+") { return "NONE"; }
    let options = tail.sub_string(1);
    let normalized = options;
    normalized.replace("/", "+");
    let seen = [];
    let dust = false;
    for token in normalized.split("+") {
        if !["ZZ","KK","DD","E2","SE","RC"].contains(token) || seen.contains(token) {
            refuse("invalid", "suffix: unique ZZ,KK,DD,E2,SE,RC symbols, S7 p.23");
        }
        let is_dust = ["ZZ","KK","DD"].contains(token);
        if is_dust && dust {
            refuse("invalid", "dust seal: choose one ZZ,KK,DD, S7 p.23 note 2");
        }
        if is_dust { dust = true; }
        if token == "RC" {
            refuse("not_modelled", "RC reinforced cap: accessory not modeled, S7 p.23");
        }
        seen.push(token);
    }
    options
}

fn block_or_set(code) {
    if code.len() < 7 { refuse("invalid", "block fields: HG<type><size><load><mount>, S7 p.23"); }
    let kind = code.sub_string(2,1);
    if !["H","W","L"].contains(kind) { refuse("invalid", "block type: H, W or L, S7 p.23"); }
    let size = code.sub_string(3,2);
    if table("rails",size,"WR") == () { refuse("invalid", "size: 15,20,25,30,35,45,55,65, S7 p.23"); }
    let load = code.sub_string(5,1);
    if load != "C" && load != "H" { refuse("invalid", "load class: C or H, S7 p.23"); }
    let mount = code.sub_string(6,1);
    if !["A","B","C"].contains(mount) { refuse("invalid", "block mounting: A, B or C, S7 p.23"); }
    if kind != "W" && mount != "A" { refuse("invalid", "block mounting: square blocks use A only, S7 pp.38-39"); }
    let stem = code.sub_string(0,7);
    if table("blocks",stem,"H") == () { refuse("invalid", "block type/load/size: combination not listed, S7 pp.38-42"); }
    let tail = code.sub_string(7);
    if tail.starts_with("E") { refuse("not_modelled", "special block E: dimensions unspecified, S7 p.23"); }
    let digits = "";
    while tail.len()>0 {
        let ch = tail.sub_string(0,1);
        if !"0123456789".contains(ch) { break; }
        digits += ch; tail = tail.sub_string(1);
    }
    let assembly = digits != "";
    let count = 1;
    let mounting = "NONE";
    let length = 0.0;
    let rail_result = ();
    if assembly {
        count = parse_int(digits);
        if count < 1 { refuse("invalid", "block count: at least one per rail, S7 p.23"); }
        mounting = tail.sub_string(0,1);
        if mounting != "R" && mounting != "T" { refuse("invalid", "rail mounting: R or T after block count, S7 p.23"); }
        tail = tail.sub_string(1);
        let len_text = "";
        while tail.len()>0 {
            let ch = tail.sub_string(0,1);
            if !"0123456789.".contains(ch) { break; }
            len_text += ch; tail = tail.sub_string(1);
        }
        // rail() checks decimal syntax, pitch and length bounds.
        rail_result = rail("HGR"+size+mounting+len_text);
        length = parse_float(len_text);
        if tail.starts_with("E") { refuse("not_modelled", "special rail E: dimensions unspecified, S7 p.23"); }
    }
    let preload = take_field(tail,["Z0","ZA","ZB"]);
    tail = tail.sub_string(preload.len());
    if !assembly && preload == "ZB" { refuse("invalid", "preload: interchangeable blocks allow Z0 or ZA, S7 p.23"); }
    if tail.starts_with("Z") { refuse("invalid", "preload: Z0, ZA, or assembly ZB, S7 p.23"); }
    let accuracy = take_field(tail,["SP","UP","C","H","P"]);
    tail = tail.sub_string(accuracy.len());
    if !assembly && (accuracy == "SP" || accuracy == "UP") { refuse("invalid", "accuracy: interchangeable blocks allow C/H/P, S7 p.23"); }
    let material = "carbon steel";
    if tail.starts_with("M") {
        if !["15","20","25"].contains(size) || load != "C" { refuse("invalid", "material M: HG15C,20C,25C only, S7 p.23 note 5"); }
        material = "stainless steel"; tail = tail.sub_string(1);
        if length > 2000.0 { refuse("invalid", "rail length: stainless maximum 2000 mm, S7 p.37"); }
    }
    let matched = "NONE";
    if tail.starts_with("I") {
        matched = take_field(tail,["IIII","III","II","I"]);
        tail = tail.sub_string(matched.len());
        if !assembly { refuse("invalid", "matched rails: assembly only, S7 p.23"); }
        refuse("not_modelled", "matched rails: multi-rail axes not modeled, S7 p.23 note 1");
    }
    let options = accessories(tail);
    if tail.starts_with("+") { tail = ""; }
    if tail != "" { refuse("invalid", "accuracy/suffix order: preload, accuracy, material, matched rails, accessories, S7 p.23"); }
    let topology = "block";
    if assembly { topology = "set"+mounting; }
    // S: square block (HGH, HGL). F: flange block (HGW); its mounting type only changes the hole values.
    if kind == "W" { topology += "F"; } else { topology += "S"; }
    let prefix = "g"+topology+"_";
    let params = #{ ordering_code: code };
    if assembly {
        let rp = "c3_";
        if mounting == "T" { rp = "c4_"; }
        params = copy_rail_parameters(params, prefix, rp, rail_result.parameters);
    }
    for label in ["K1","K2","G","H2","H3"] { params[prefix+"block0_"+label] = table("auxiliary",stem,label).to_string(); }
    let overall = num(table("blocks",stem,"L"));
    if assembly && count*overall+(count-1)*10.0 > length { refuse("invalid", "block count fit: envelopes plus 10 mm display gaps exceed rail, S7 pp.23,38-42"); }
    let center = 0.0;
    if assembly { center = (length-(count-1)*(overall+10.0))/2.0; }
    params[prefix+"block0_centre"] = center.to_string();
    params[prefix+"block_count"] = count.to_string();
    params[prefix+"block_step"] = (overall+10.0).to_string();
    let mapping = #{ steel_length: "L1", width: "W", top: "H", bottom: "H1", overall_length: "L", spacing_b: "B", spacing_c: "C", tap_depth: "depth" };
    for key in mapping.keys() { params[prefix+"block0_"+key] = table("blocks",stem,mapping[key]).to_string(); }
    params[prefix+"block_bore"] = table("blocks",stem,"bore").to_string();
    params[prefix+"block0_side_step"] = table("blocks",stem,"step").to_string();
    params[prefix+"block0_side_depth"] = table("auxiliary",stem,"T").to_string();
    if kind == "W" {
        let flange = #{ flange_depth: "flange", body_width: "body", end_width: "endw", relief_d: "relief" };
        for key in flange.keys() { params[prefix+"block0_"+key] = table("blocks",stem,flange[key]).to_string(); }
    }
    params[prefix+"block0_channel_width"] = table("rails",size,"WR").to_string();
    params[prefix+"block0_channel_top"] = table("rails",size,"HR").to_string();
    if preload == "" { preload = "NONE"; }
    if accuracy == "" { accuracy = "NONE"; }
    params["preload_code"] = preload; params["accuracy_code"] = accuracy;
    params["material_code"] = material; params["accessory_code"] = options;
    #{ configuration: topology, parameters: params, properties: #{ part_number: code, description: "HIWIN HG catalog envelopes, S7 pp.23,38-43. Seal and accessory geometry not modeled. End envelopes appearance, approximate. Not made, endorsed or checked by HIWIN." } }
}

fn copy_rail_parameters(params, prefix, rail_prefix, rail_params) {
    for key in rail_params.keys() {
        if key != "ordering_code" {
            params[prefix+key.sub_string(rail_prefix.len())] = rail_params[key];
        }
    }
    params
}
