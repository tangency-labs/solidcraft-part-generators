// G99TE24-2410 printed p.133 ordering grammar; p.144 length rule.
// Written by src/recipe.py from src/reader/; edit those files.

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
    check_fit(model, opts, count, length);
    #{ preload: preload, accuracy: accuracy, matched: matched }
}

// p.141 table 2-8-18: overall length with double seals.
fn seal_extra(model, opts) {
    if !opts.contains("DD") { return 0.0; }
    let family = "CG" + model.sub_string(3, 2) + model.sub_string(5, 1);
    let column = "DD";
    if opts.contains("CS") { column = "DD_CS"; }
    let sealed = tnum("seal_lengths", family, column);
    let standard = tnum("blocks", model, "L");
    sealed - standard
}

// Blocks, their grease nipples and one gap before each must fit on the rail.
fn check_fit(model, opts, count, length) {
    let standard = tnum("blocks", model, "L");
    let extra = seal_extra(model, opts);
    let nipple = tnum("blocks", model, "G");
    let each = standard + extra;
    let used = count * each;
    let room = (count + 1) * nipple;
    let needed = used + room;
    let invalid_fit = needed > length;
    reject(invalid_fit, "pp.144–148: blocks and grease nipples cannot fit on the specified rail length");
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


fn dust_options(bits) {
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
    opts
}

fn read_code(text) {
    let code = text.to_upper();
    code.trim();
    let bits = code.split("+");
    let base = bits[0];
    let opts = dust_options(bits);
    let invalid_20 = base.len() < 8 || base.sub_string(0, 2) != "CG";
    reject(invalid_20, "p.133: expected a CG block, rail or assembly code");
    let size = base.sub_string(3, 2);
    let invalid_21 = !["15", "20", "25", "30", "35", "45"].contains(size);
    reject(invalid_21, "p.133: size must be 15, 20, 25, 30, 35 or 45");
    let part = #{ code: code, size: size, opts: opts, kind: "rail", model: "NONE",
                  mounting: "NONE", preload: "NONE", accuracy: "NONE", matched: "NONE",
                  count: 0, length: 0, tail: "" };
    if base.sub_string(2, 1) == "R" {
        part.mounting = base.sub_string(5, 1);
        part.tail = base.sub_string(6);
        return rail_part(part);
    }
    let parsed = block_fields(base, opts);
    part.kind = parsed.kind;
    part.model = parsed.model;
    part.mounting = parsed.mounting;
    part.preload = parsed.preload;
    part.accuracy = parsed.accuracy;
    part.count = parsed.count;
    part.tail = parsed.tail;
    if part.kind == "block" { return part; }
    rail_part(part)
}

fn rail_part(part) {
    let parsed = rail_fields(part.kind, part.model, part.mounting, part.tail, part.opts, part.count, part.size);
    part.length = parsed.length;
    part.preload = parsed.preload;
    part.accuracy = parsed.accuracy;
    part.matched = parsed.matched;
    part
}

fn protection_text(options) {
    if options.len() == 0 { return "NONE"; }
    let result = "";
    for option in options {
        if result != "" { result += "+"; }
        result += option;
    }
    result
}

fn common_parameters(part) {
    let protection = protection_text(part.opts);
    #{ order_code: part.code, part_kind: part.kind, rail_mounting: part.mounting,
       preload_code: part.preload, accuracy_code: part.accuracy,
       matched_set: part.matched, protection: protection }
}

fn station_parameters(part, params) {
    let pitch = tnum("lengths", part.size, "P");
    let end_distance = tnum("lengths", part.size, "E");
    let stations = round((part.length - 2.0 * end_distance) / pitch).to_int() + 1;
    let copies = stations;
    if copies < 2 { copies = 2; }
    let bottom = "0";
    if part.mounting == "T" { bottom = "1"; }
    params.rail_length = part.length.to_string();
    params.bottom_mount = bottom;
    params.station_count = stations.to_string();
    params.station_copies = copies.to_string();
    params
}

fn answer(part, configuration, params, words) {
    let props = #{ part_number: part.code, description: words + ", catalog G99TE24-2410. Raceways and accessories are not modeled." };
    #{ configuration: configuration.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ code: parameters.order_code }
}

fn resolve(fields) {
    let part = read_code(fields.series + fields.ordering_code);
    let other = part.kind != "assembly";
    reject(other, "this design accepts rail-with-block codes");
    let params = station_parameters(part, common_parameters(part));
    params = place_blocks(part, params);
    answer(part, part.model, params, "HIWIN CG rail with blocks")
}

// Equal gaps between blocks and rail ends: positions are not catalog values.
fn place_blocks(part, params) {
    let extra = seal_extra(part.model, part.opts);
    let each = tnum("blocks", part.model, "L") + extra;
    let used = part.count * each;
    let gap = (part.length - used) / (part.count + 1.0);
    let copies = part.count;
    if copies < 2 { copies = 2; }
    params.seal_extra = extra.to_string();
    params.block_count = part.count.to_string();
    params.block_gap = gap.to_string();
    params.block_pitch = (each + gap).to_string();
    params.block_copies = copies.to_string();
    params
}
