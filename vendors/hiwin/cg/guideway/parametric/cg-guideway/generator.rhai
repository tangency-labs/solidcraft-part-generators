fn rail_accuracy(accuracy) {
    ["C", "H", "P"].contains(accuracy)
}

fn reject(invalid, message) {
    if invalid { refuse("invalid", message); }
}

fn assembly_fields(tail, opts, model, count, length) {
    let preload = tail.sub_string(0, 2);
    let invalid_1 = !["Z0", "ZA", "ZB"].contains(preload);
    reject(invalid_1, "p.133: assembly preload must be Z0, ZA or ZB");
    tail = tail.sub_string(2);
    let digits = 1;
    let accuracy_prefix = tail.sub_string(0, 2);
    let precise = ["SP", "UP"].contains(accuracy_prefix);
    if precise { digits = 2; }
    let accuracy = tail.sub_string(0, digits);
    let matched = tail.sub_string(digits);
    if matched == "" { matched = "NONE"; }
    let valid_accuracy = ["C", "H", "P", "SP", "UP"].contains(accuracy);
    let valid_set = ["NONE", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"].contains(matched);
    let invalid_2 = !valid_accuracy || !valid_set;
    reject(invalid_2, "p.133: invalid assembly accuracy or matched rail-set numeral");
    let invalid_3 = opts.contains("DD");
    reject(invalid_3, "p.141: DD assembly length needs accessory geometry, currently unavailable");
    let block_length = tnum("blocks", model, "L");
    let invalid_4 = count * block_length > length;
    reject(invalid_4, "pp.144–148: blocks cannot fit on the specified rail length");
    #{ preload: preload, accuracy: accuracy, matched: matched }
}

fn digit_count(text) {
    let pos = 0;
    while pos < text.len() {
        let ch = text.sub_string(pos, 1);
        let digit = "0123456789".contains(ch);
        if !digit { break; }
        pos += 1;
    }
    pos
}

fn block_fields(base, opts) {
    let kind = "block";
    let model = "NONE";
    let mounting = "NONE";
    let preload = "NONE";
    let accuracy = "NONE";
    let count = 1;
    let tail = "";
    model = base.sub_string(0, 7);
    let invalid_5 = base.sub_string(7, 1) == "E";
    reject(invalid_5, "p.133: special E block requires its own manufacturer drawing");
    let invalid_6 = table("blocks", model, "H") == ();
    reject(invalid_6, "pp.145–148: block combination has no dimension row");
    tail = base.sub_string(7);
    let is_block = tail.sub_string(0, 1) == "Z";
    if is_block { return interchangeable(model, tail, opts); }
    kind = "assembly";
    let pos = digit_count(tail);
    count = number(tail.sub_string(0, pos));
    let invalid_7 = count < 1;
    reject(invalid_7, "p.133: an assembly needs at least one block");
    mounting = tail.sub_string(pos, 1);
    tail = tail.sub_string(pos + 1);
    #{ kind: kind, model: model, mounting: mounting, preload: preload, accuracy: accuracy, count: count, tail: tail }
}

fn interchangeable(model, tail, opts) {
    let preload = tail.sub_string(0, 2);
    let accuracy = tail.sub_string(2);
    let valid_preload = ["Z0", "ZA"].contains(preload);
    let valid_accuracy = ["C", "H", "P"].contains(accuracy);
    let invalid_8 = !valid_preload || !valid_accuracy;
    reject(invalid_8, "p.133: interchangeable block needs Z0/ZA and C/H/P");
    let invalid_9 = opts.contains("CS") || opts.contains("RC");
    reject(invalid_9, "p.133: CS and RC apply to rails or assemblies");
    #{ kind: "block", model: model, mounting: "NONE", preload: preload, accuracy: accuracy, count: 1, tail: tail }
}

fn rail_fields(kind, model, mounting, tail, opts, count, size) {
    let length = 0;
    let preload = "NONE";
    let accuracy = "NONE";
    let matched = "NONE";
    let invalid_10 = !["R", "T"].contains(mounting);
    reject(invalid_10, "p.133: rail mounting must be R or T");
    let pos = digit_count(tail);
    length = number(tail.sub_string(0, pos));
    tail = tail.sub_string(pos);
    let invalid_11 = tail.sub_string(0, 1) == "E";
    reject(invalid_11, "p.133: special E rail requires its own manufacturer drawing");
    if kind == "assembly" {
        let parsed = assembly_fields(tail, opts, model, count, length);
        preload = parsed.preload;
        accuracy = parsed.accuracy;
        matched = parsed.matched;
    } else {
        accuracy = tail;
        let valid_accuracy = rail_accuracy(accuracy);
        let invalid_12 = !valid_accuracy;
        reject(invalid_12, "p.133: interchangeable rail accuracy must be C, H or P");
        let invalid_13 = opts.contains("DD");
        reject(invalid_13, "p.133: DD is a block seal option");
    }
    let pitch = tnum("lengths", size, "P");
    let end_distance = tnum("lengths", size, "E");
    let maximum = tnum("lengths", size, "max_length");
    let intervals = (length - 2.0 * end_distance) / pitch;
    let rounded = round(intervals);
    let error = abs(intervals - rounded);
    let invalid_length = length > maximum || intervals < 0.0;
    let invalid_14 = invalid_length || error > 0.000000001;
    reject(invalid_14, "p.144: standard rail requires L=(n-1)P+2E, L<=4000; custom E requires a drawing");
    #{ length: length, preload: preload, accuracy: accuracy, matched: matched }
}

// G99TE24-2410 printed p.133 ordering grammar; p.144 length rule.
fn number(text) {
    let invalid_15 = text == "";
    reject(invalid_15, "p.133: a count or length must contain digits");
    for ch in text.chars() {
        let digit = "0123456789".contains(ch);
        let invalid_16 = !digit;
        reject(invalid_16, "p.133: counts and lengths must be decimal integers");
    }
    parse_int(text)
}

fn tnum(tbl, key, col) {
    let v = table(tbl, key, col);
    let text = v.to_string();
    let message = "a table value the reader needs is missing: " + key;
    message += " has no value for " + col;
    let invalid_17 = v == () || text == "";
    reject(invalid_17, message);
    parse_float(text)
}

fn resolve(fields) {
    let code = fields.code.to_upper();
    code.trim();
    let bits = code.split("+");
    let base = bits[0];
    let opts = [];
    for i in 1..bits.len() {
        let option = bits[i];
        let valid_option = ["DD", "CS", "RC"].contains(option);
        let duplicate = opts.contains(option);
        let invalid_18 = !valid_option || duplicate;
        reject(invalid_18, "p.133: dust options are DD, CS and RC, without duplicates");
        opts.push(option);
    }
    let invalid_19 = opts.contains("CS") && opts.contains("RC");
    reject(invalid_19, "p.133: select cover strip CS or reinforced cap RC");
    let invalid_20 = base.len() < 8 || base.sub_string(0, 2) != "CG";
    reject(invalid_20, "p.133: expected a CG block, rail or assembly code");
    let size = base.sub_string(3, 2);
    let invalid_21 = !["15", "20", "25", "30", "35", "45"].contains(size);
    reject(invalid_21, "p.133: size must be 15, 20, 25, 30, 35 or 45");
    let kind = "rail";
    let model = "NONE";
    let mounting = "NONE";
    let preload = "NONE";
    let accuracy = "NONE";
    let matched = "NONE";
    let count = 0;
    let length = 0;
    let tail = "";
    if base.sub_string(2, 1) == "R" {
        mounting = base.sub_string(5, 1);
        tail = base.sub_string(6);
    } else {
        let parsed = block_fields(base, opts);
        kind = parsed.kind;
        model = parsed.model;
        mounting = parsed.mounting;
        preload = parsed.preload;
        accuracy = parsed.accuracy;
        count = parsed.count;
        tail = parsed.tail;
    }
    let needs_rail = kind != "block";
    if needs_rail {
        let parsed = rail_fields(kind, model, mounting, tail, opts, count, size);
        length = parsed.length;
        preload = parsed.preload;
        accuracy = parsed.accuracy;
        matched = parsed.matched;
    }
    let invalid_22 = kind == "assembly";
    reject(invalid_22, "Assembly recipe is unfinished; no assembly geometry is claimed");
    let invalid_23 = kind == "block";
    reject(invalid_23, "block-only codes use the cg-block design");
    let configuration = model;
    if kind == "rail" { configuration = "CGR" + size + mounting; }
    let protection = "NONE";
    if opts.len() > 0 { protection = opts.join("+"); }
    let params = #{ order_code: code, part_kind: kind, rail_length: length.to_string(),
                   block_count: count.to_string(), rail_mounting: mounting,
                   preload_code: preload, accuracy_code: accuracy,
                   matched_set: matched, protection: protection };
    let props = #{ part_number: code, description: "HIWIN CG guideway; catalog G99TE24-2410. Geometry and drawing verification pending." };
    #{ configuration: configuration.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ code: parameters.order_code }
}
