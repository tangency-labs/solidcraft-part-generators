fn resolve(fields) {
    // Rhai replace mutates its receiver and returns unit, not the string.
    let code = (fields.series + fields.ordering_code).to_upper();
    code.replace(" ", "");
    if code.starts_with("HGR") { return rail(code); }
    block_or_set(code)
}
fn fields(configuration, parameters) {
    #{ series: parameters.ordering_code.sub_string(0, 3), ordering_code: parameters.ordering_code.sub_string(3) }
}

// Standard interchangeable rails: S7 printed p.23, p.37, pp.38-43.
fn num(value) {
    let invalid = value == ();
    reject(invalid, "invalid", "a table value the reader needs is missing: rail has no value, S7 pp.38-43");
    parse_float(value.to_string())
}
fn rail(code) {
    let invalid = code.len() < 7;
    reject(invalid, "invalid", "rail fields: HGR<size><R|T><length>, S7 p.23");
    let size = code.sub_string(3, 2);
    let invalid = table("rails", size, "WR") == ();
    reject(invalid, "invalid", "size: expected 15,20,25,30,35,45,55,65, S7 p.23");
    let mounting = code.sub_string(5, 1);
    let invalid = mounting != "R" && mounting != "T";
    reject(invalid, "invalid", "rail mounting: expected R or T, S7 p.23");
    let pos = 6;
    let digits = "";
    let dots = 0;
    while pos < code.len() {
        let ch = code.sub_string(pos, 1);
        if ch == "." { dots += 1; }
        let digit = "0123456789".contains(ch);
        if ch != "." && !digit { break; }
        digits += ch;
        pos += 1;
    }
    let leading_dot = digits.starts_with(".");
    let trailing_dot = digits.ends_with(".");
    let invalid = digits == "" || dots > 1 || leading_dot || trailing_dot;
    reject(invalid, "invalid", "rail length: expected positive decimal millimeters, S7 pp.23,37");
    let length = parse_float(digits);
    let tail = code.sub_string(pos);
    let invalid = tail.starts_with("E");
    reject(invalid, "not_modelled", "special rail E: geometry unspecified, S7 p.23");
    if tail.starts_with("C") || tail.starts_with("H") || tail.starts_with("P") { tail = tail.sub_string(1); }
    let stainless = false;
    if tail.starts_with("M") { stainless = true; tail = tail.sub_string(1); }
    let invalid = tail == "+RC";
    reject(invalid, "not_modelled", "reinforced cap RC: accessory not modeled, S7 p.23");
    let invalid = tail != "";
    reject(invalid, "invalid", "rail suffix: accuracy C/H/P, material M, option RC only, S7 p.23");
    let limit = 4000.0;
    if stainless {
        let sizes = ["15","20","25"];
        let invalid = !sizes.contains(size);
        reject(invalid, "invalid", "material M: sizes 15,20,25 only, S7 p.23 note 5");
        limit = 2000.0;
    }
    let pitch = num(table("rails", size, "P"));
    let es = num(table("rails", size, "Es"));
    let invalid = length > limit;
    reject(invalid, "invalid", "rail length: exceeds material maximum, S7 p.37 table 2-1-27");
    let invalid = length < 100.0;
    reject(invalid, "invalid", "rail length: below the catalog minimum 100 mm, S7 p.24 Table 2-1-1");
    let span = length-2.0*es;
    let intervals = floor(span/pitch);
    let count = intervals.to_int()+1;
    let holes_span = (count-1)*pitch;
    let remainder = length-holes_span;
    let end_dist = remainder/2.0;
    let invalid = end_dist > pitch/2.0+0.000000001;
    reject(invalid, "invalid", "rail end distance: exceeds P/2, S7 p.37");
    let config = "HGR20R1000";
    if mounting == "T" { config = "HGR25T640"; }
    let params = #{ ordering_code: code };
    params["rail_length"] = length.to_string();
    params["rail_width"] = table("rails", size, "WR").to_string();
    params["rail_height"] = table("rails", size, "HR").to_string();
    params["pitch"] = pitch.to_string();
    params["end_distance"] = end_dist.to_string();
    params["hole_count"] = count.to_string();
    if mounting == "R" {
        params["rail_bore"] = table("rails", size, "d").to_string();
        params["counterbore"] = table("rails", size, "D").to_string();
        params["counterbore_depth"] = table("rails", size, "h").to_string();
    } else {
        params["dynamic_bore"] = table("rails", size, "tap").to_string();
        params["rail_tap_depth"] = table("rails", size, "hT").to_string();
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
        let high_dust = ["SH","ZH","DH","KH","SW","ZW"].contains(token);
        reject(high_dust, "not_modelled", "high dust-proof accessories SH, ZH, DH, KH, SW and ZW are offered (S7 pp.32-33) but not modeled");
        let allowed = ["ZZ","KK","DD","E2","SE","RC"];
        let known = allowed.contains(token);
        let repeated = seen.contains(token);
        let invalid = !known || repeated;
        reject(invalid, "invalid", "suffix: unique ZZ,KK,DD,E2,SE,RC symbols, S7 p.23");
        let is_dust = ["ZZ","KK","DD"].contains(token);
        let invalid = is_dust && dust;
        reject(invalid, "invalid", "dust seal: choose one ZZ,KK,DD, S7 p.23 note 2");
        if is_dust { dust = true; }
        let invalid = token == "RC";
        reject(invalid, "not_modelled", "RC reinforced cap: accessory not modeled, S7 p.23");
        seen.push(token);
    }
    options
}

fn block_or_set(code) {
    let invalid = code.len() < 7;
    reject(invalid, "invalid", "block fields: HG<type><size><load><mount>, S7 p.23");
    let kind = code.sub_string(2,1);
    let invalid = !["H","W","L"].contains(kind);
    reject(invalid, "invalid", "block type: H, W or L, S7 p.23");
    let size = code.sub_string(3,2);
    let invalid = table("rails",size,"WR") == ();
    reject(invalid, "invalid", "size: 15,20,25,30,35,45,55,65, S7 p.23");
    let load = code.sub_string(5,1);
    let invalid = load != "C" && load != "H";
    reject(invalid, "invalid", "load class: C or H, S7 p.23");
    let mount = code.sub_string(6,1);
    let invalid = !["A","B","C"].contains(mount);
    reject(invalid, "invalid", "block mounting: A, B or C, S7 p.23");
    let invalid = kind != "W" && mount != "A";
    reject(invalid, "invalid", "block mounting: square blocks use A only, S7 pp.38-39");
    let stem = code.sub_string(0,7);
    let invalid = table("blocks",stem,"H") == ();
    reject(invalid, "invalid", "block type/load/size: combination not listed, S7 pp.38-42");
    let tail = code.sub_string(7);
    let invalid = tail.starts_with("E");
    reject(invalid, "not_modelled", "special block E: dimensions unspecified, S7 p.23");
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
        let invalid = digits.len() > 18;       // parse_int() reads no longer run
        reject(invalid, "invalid", "block count: write how many blocks one rail carries, such as 1 or 2, S7 p.23");
        count = parse_int(digits);
        let invalid = count < 1;
        reject(invalid, "invalid", "block count: at least one per rail, S7 p.23");
        mounting = tail.sub_string(0,1);
        let invalid = mounting != "R" && mounting != "T";
        reject(invalid, "invalid", "rail mounting: R or T after block count, S7 p.23");
        tail = tail.sub_string(1);
        let len_text = decimal_prefix(tail);
        let consumed = len_text.len();
        tail = tail.sub_string(consumed);
        // rail() checks decimal syntax, pitch and length bounds.
        let rail_code = "HGR"+size+mounting+len_text;
        rail_result = rail(rail_code);
        length = parse_float(len_text);
        let invalid = tail.starts_with("E");
        reject(invalid, "not_modelled", "special rail E: dimensions unspecified, S7 p.23");
    }
    let preload = take_field(tail,["Z0","ZA","ZB"]);
    tail = tail.sub_string(preload.len());
    let invalid = !assembly && preload == "ZB";
    reject(invalid, "invalid", "preload: interchangeable blocks allow Z0 or ZA, S7 p.23");
    let invalid = tail.starts_with("Z");
    reject(invalid, "invalid", "preload: Z0, ZA, or assembly ZB, S7 p.23");
    let accuracy = take_field(tail,["SP","UP","C","H","P"]);
    tail = tail.sub_string(accuracy.len());
    let invalid = !assembly && (accuracy == "SP" || accuracy == "UP");
    reject(invalid, "invalid", "accuracy: interchangeable blocks allow C/H/P, S7 p.23");
    let material = "carbon steel";
    if tail.starts_with("M") {
        let invalid = !["15","20","25"].contains(size) || load != "C";
        reject(invalid, "invalid", "material M: HG15C,20C,25C only, S7 p.23 note 5");
        material = "stainless steel"; tail = tail.sub_string(1);
        let invalid = length > 2000.0;
        reject(invalid, "invalid", "rail length: stainless maximum 2000 mm, S7 p.37");
    }
    let numeral = tail.starts_with("I") || tail.starts_with("V") || tail.starts_with("X");
    if numeral {
        let invalid = !assembly;
        reject(invalid, "invalid", "matched rails: assembly only, S7 p.23");
        refuse("not_modelled", "Roman numerals denote matched rails, p.23; multi-rail axes are not modeled");
    }
    let options = accessories(tail);
    if tail.starts_with("+") { tail = ""; }
    let invalid = tail != "";
    reject(invalid, "invalid", "accuracy/suffix order: preload, accuracy, material, matched rails, accessories, S7 p.23");
    let topology = "block";
    if assembly { topology = "set"+mounting; }
    // S: square block (HGH, HGL). F: flange block (HGW); its mounting type only changes the hole values.
    if kind == "W" { topology += "F"; } else { topology += "S"; }
    let params = #{ ordering_code: code };
    if assembly {
        params = copy_rail_parameters(params, rail_result.parameters);
    }
    let auxiliary_labels = ["K1","K2","G","H2","H3"];
    for label in auxiliary_labels {
        let key = "block0_"+label;
        let value = table("auxiliary",stem,label);
        params[key] = value.to_string();
    }
    let ordered = ordered_length(size+load, options);
    let step = ordered+10.0;
    let center = 0.0;
    if assembly {
        let gap = block_gap(stem, ordered, count, length);
        step = ordered+gap;
        let gaps = count-1;
        let occupied = gaps*step;
        let remaining = length-occupied;
        center = remaining/2.0;
    }
    params["block0_centre"] = center.to_string();
    params["block_count"] = count.to_string();
    params["block_step"] = step.to_string();
    let mapping = #{ steel_length: "L1", width: "W", top: "H", bottom: "H1", overall_length: "L", spacing_b: "B", spacing_c: "C", tap_depth: "depth" };
    params = mapped_parameters(params, stem, mapping);
    params["block_bore"] = table("blocks",stem,"bore").to_string();
    params["block0_side_step"] = table("blocks",stem,"step").to_string();
    // the newest shape (docs/designs.md "Shape revisions"); a block saved before it keeps the recipe's 1
    params["shape_revision"] = "2";
    params["block0_side_depth"] = table("auxiliary",stem,"T").to_string();
    if kind == "W" {
        let flange = #{ flange_depth: "flange", body_width: "body", end_width: "endw", relief_d: "relief" };
        params = mapped_parameters(params, stem, flange);
    }
    params["block0_channel_width"] = table("rails",size,"WR").to_string();
    params["block0_channel_top"] = table("rails",size,"HR").to_string();
    if preload == "" { preload = "NONE"; }
    if accuracy == "" { accuracy = "NONE"; }
    params["preload_code"] = preload; params["accuracy_code"] = accuracy;
    params["material_code"] = material; params["accessory_code"] = options;
    #{ configuration: topology, parameters: params, properties: #{ part_number: code, description: "HIWIN HG catalog envelopes, S7 pp.23,38-43. Seal and accessory geometry not modeled. End envelopes appearance, approximate. Not made, endorsed or checked by HIWIN." } }
}

fn copy_rail_parameters(params, rail_params) {
    for key in rail_params.keys() {
        if key == "ordering_code" { continue; }
        let value = rail_params[key];
        params[key] = value;
    }
    params
}

fn decimal_prefix(tail) {
    let text = "";
    while tail.len() > 0 {
        let ch = tail.sub_string(0, 1);
        if !"0123456789.".contains(ch) { break; }
        text += ch;
        tail = tail.sub_string(1);
    }
    text
}
fn reject(condition, category, message) {
    if condition { refuse(category, message); }
}

// Overall block length with the ordered dust protection and E2 unit: S7 p.34 Table 2-1-20, p.213 table (1).
fn ordered_length(key, options) {
    let column = "SS";
    for token in ["ZZ","KK","DD"] {
        if options.contains(token) { column = token; }
    }
    if options.contains("E2") { column = "E2_"+column; }
    num(table("lengths", key, column))
}
// Gap between neighboring blocks: the fitting length G plus 5 mm where the rail has room, otherwise the room there is.
fn block_gap(stem, ordered, count, length) {
    let room = length-count*ordered;
    let invalid = room < -0.000000001;
    reject(invalid, "invalid", "the ordered blocks with their dust protection and E2 unit are longer than this rail: order fewer blocks or a longer rail, S7 pp.23,34,38-42,213");
    let fitting = num(table("auxiliary", stem, "G"));
    let gap = fitting+5.0;
    if count == 1 { return gap; }
    if room < 0.0 { room = 0.0; }
    room = room/(count-1);
    if room < gap { gap = room; }
    gap
}

fn mapped_parameters(params, stem, mapping) {
    for key in mapping.keys() {
        let column = mapping[key];
        let value = table("blocks", stem, column);
        let target = "block0_"+key;
        params[target] = value.to_string();
    }
    params
}
