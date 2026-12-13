// G99TE24-2410 printed p.133 ordering grammar; p.144 length rule.
fn number(text) {
    if text == "" { refuse("invalid", "p.133: a count or length must contain digits"); }
    for ch in text.chars() {
        if !"0123456789".contains(ch) {
            refuse("invalid", "p.133: counts and lengths must be decimal integers");
        }
    }
    parse_int(text)
}

fn tnum(tbl, key, col) {
    let v = table(tbl, key, col);
    if v == () || v.to_string() == "" {
        refuse("invalid", "a table value the reader needs is missing: " + key + " has no value for " + col);
    }
    parse_float(v.to_string())
}

fn resolve(fields) {
    let code = fields.code.to_upper().trim();
    let bits = code.split("+");
    let base = bits[0];
    let opts = [];
    for i in 1..bits.len() {
        let option = bits[i];
        if !["DD", "CS", "RC"].contains(option) || opts.contains(option) {
            refuse("invalid", "p.133: dust options are DD, CS and RC, without duplicates");
        }
        opts.push(option);
    }
    if opts.contains("CS") && opts.contains("RC") {
        refuse("invalid", "p.133: select cover strip CS or reinforced cap RC");
    }
    if base.len() < 8 || base.sub_string(0, 2) != "CG" {
        refuse("invalid", "p.133: expected a CG block, rail or assembly code");
    }
    let size = base.sub_string(3, 2);
    if !["15", "20", "25", "30", "35", "45"].contains(size) {
        refuse("invalid", "p.133: size must be 15, 20, 25, 30, 35 or 45");
    }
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
        kind = "block";
        model = base.sub_string(0, 7);
        if base.sub_string(7, 1) == "E" {
            refuse("invalid", "p.133: special E block requires its own manufacturer drawing");
        }
        if table("blocks", model, "H") == () {
            refuse("invalid", "pp.145–148: block combination has no dimension row");
        }
        tail = base.sub_string(7);
        count = 1;
        if tail.sub_string(0, 1) == "Z" {
            preload = tail.sub_string(0, 2);
            accuracy = tail.sub_string(2);
            if !["Z0", "ZA"].contains(preload) || !["C", "H", "P"].contains(accuracy) {
                refuse("invalid", "p.133: interchangeable block needs Z0/ZA and C/H/P");
            }
            if opts.contains("CS") || opts.contains("RC") {
                refuse("invalid", "p.133: CS and RC apply to rails or assemblies");
            }
        } else {
            kind = "assembly";
            let pos = 0;
            while pos < tail.len() && "0123456789".contains(tail.sub_string(pos, 1)) {
                pos += 1;
            }
            count = number(tail.sub_string(0, pos));
            if count < 1 { refuse("invalid", "p.133: an assembly needs at least one block"); }
            mounting = tail.sub_string(pos, 1);
            tail = tail.sub_string(pos + 1);
        }
    }
    if kind != "block" {
        if !["R", "T"].contains(mounting) {
            refuse("invalid", "p.133: rail mounting must be R or T");
        }
        let pos = 0;
        while pos < tail.len() && "0123456789".contains(tail.sub_string(pos, 1)) {
            pos += 1;
        }
        length = number(tail.sub_string(0, pos));
        tail = tail.sub_string(pos);
        if tail.sub_string(0, 1) == "E" {
            refuse("invalid", "p.133: special E rail requires its own manufacturer drawing");
        }
        if kind == "assembly" {
            preload = tail.sub_string(0, 2);
            if !["Z0", "ZA", "ZB"].contains(preload) {
                refuse("invalid", "p.133: assembly preload must be Z0, ZA or ZB");
            }
            tail = tail.sub_string(2);
            let digits = 1;
            if ["SP", "UP"].contains(tail.sub_string(0, 2)) { digits = 2; }
            accuracy = tail.sub_string(0, digits);
            matched = tail.sub_string(digits);
            if matched == "" { matched = "NONE"; }
            if !["C", "H", "P", "SP", "UP"].contains(accuracy) ||
               !["NONE", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"].contains(matched) {
                refuse("invalid", "p.133: invalid assembly accuracy or matched rail-set numeral");
            }
            if opts.contains("DD") {
                refuse("invalid", "p.141: DD assembly length needs accessory geometry, currently unavailable");
            }
            let block_length = tnum("blocks", model, "L");
            if count * block_length > length {
                refuse("invalid", "pp.144–148: blocks cannot fit on the specified rail length");
            }
        } else {
            accuracy = tail;
            if !["C", "H", "P"].contains(accuracy) {
                refuse("invalid", "p.133: interchangeable rail accuracy must be C, H or P");
            }
            if opts.contains("DD") { refuse("invalid", "p.133: DD is a block seal option"); }
        }
        let pitch = tnum("lengths", size, "P");
        let end_distance = tnum("lengths", size, "E");
        let maximum = tnum("lengths", size, "max_length");
        let intervals = (length - 2.0 * end_distance) / pitch;
        if length > maximum || intervals < 0.0 || abs(intervals - round(intervals)) > 0.000000001 {
            refuse("invalid", "p.144: standard rail requires L=(n-1)P+2E, L<=4000; custom E requires a drawing");
        }
    }
    if kind == "assembly" { refuse("invalid", "Assembly recipe is unfinished; no assembly geometry is claimed"); }
    if kind == "block" { refuse("invalid", "block-only codes use the cg-block design"); }
    let configuration = model;
    if kind == "rail" { let stations = round((length - 2.0 * tnum("lengths", size, "E")) / tnum("lengths", size, "P")).to_int() + 1;
        configuration = "CGR" + size + mounting + "_" + stations.to_string(); }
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
