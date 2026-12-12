// G99TE24-2410 printed p.108. Validation is separate from geometry readiness.
fn take_prefix(text, choices, rule) {
    for choice in choices {
        if text.starts_with(choice) {
            return [choice, text.sub_string(choice.len())];
        }
    }
    refuse("invalid", rule);
}

fn digits(text) {
    let value = "";
    for ch in text.chars() {
        if !"0123456789".contains(ch) { break; }
        value += ch;
    }
    [value, text.sub_string(value.len())]
}

fn catalogue(code) {
    let normalised = code.to_upper();
    normalised.replace(" ", "");
    let pieces = normalised.split("+");
    let core = pieces[0];
    let seen = [];
    let protection = "SS";
    let cap = false;
    for i in 1..pieces.len() {
        let option = pieces[i];
        if seen.contains(option) || !["ZZ", "DD", "KK", "RC"].contains(option) {
            refuse("invalid", "p.108: options must be distinct ZZ, DD, KK or RC");
        }
        seen.push(option);
        if option == "RC" { cap = true; }
        else {
            if protection != "SS" { refuse("invalid", "p.113: choose one dust protection option"); }
            protection = option;
        }
    }
    let prefix = take_prefix(core, ["EGR", "QER", "QEH", "QEW"],
        "p.108: expected QE block or EG/QE rail");
    let rail_only = ["EGR", "QER"].contains(prefix[0]);
    let square = prefix[0] == "QEH";
    let size_field = take_prefix(prefix[1], ["15", "20", "25", "30", "35"],
        "p.108: size must be 15, 20, 25, 30 or 35");
    let size = size_field[0];
    let tail = size_field[1];
    let kind = "rail";
    let block_key = "NONE";
    let special = false;
    if !rail_only {
        let load_field = take_prefix(tail, ["S", "C"], "p.108: load type must be S or C");
        let mount_field = take_prefix(load_field[1], ["A", "B"], "p.108: block mounting must be A or B");
        if square && mount_field[0] == "B" {
            refuse("invalid", "pp.116–118: square blocks have top mounting A only");
        }
        block_key = prefix[0] + size + load_field[0] + mount_field[0];
        tail = mount_field[1];
        if tail.starts_with("E") { special = true; tail = tail.sub_string(1); }
        kind = "block";
    }
    let count = "1";
    let length = "0";
    let mounting = "NONE";
    if !rail_only {
        let number = digits(tail);
        if number[0] != "" {
            if number[0].starts_with("0") { refuse("invalid", "p.108: block count must be positive with no leading zero"); }
            count = number[0];
            tail = number[1];
            kind = "assembly";
        }
    }
    if kind != "block" {
        let mount_field = take_prefix(tail, ["R", "U", "T"], "p.108: rail mounting must be R, U or T");
        mounting = mount_field[0];
        let number = digits(mount_field[1]);
        if number[0] == "" { refuse("invalid", "p.108: rail length is required in millimetres"); }
        length = number[0];
        tail = number[1];
        if tail.starts_with("E") { special = true; tail = tail.sub_string(1); }
    }
    let preload = "NONE";
    if !rail_only {
        let choices = ["Z0", "ZA"];
        if kind == "assembly" { choices.push("ZB"); }
        let preload_field = take_prefix(tail, choices, "p.108: block preload is Z0/ZA; assembly also permits ZB");
        preload = preload_field[0];
        tail = preload_field[1];
    }
    let accuracies = ["C", "H", "P"];
    if kind == "assembly" { accuracies = ["SP", "UP", "C", "H", "P"]; }
    let accuracy_field = take_prefix(tail, accuracies, "p.108: interchangeable accuracy is C/H/P; assembly also permits SP/UP");
    let accuracy = accuracy_field[0];
    tail = accuracy_field[1];
    let material = "carbon steel";
    if tail.starts_with("M") {
        material = "stainless steel";
        tail = tail.sub_string(1);
        if size != "15" { refuse("invalid", "p.108 note 4: stainless steel is available for QE15 only"); }
    }
    let axes = "1";
    if kind == "assembly" && tail != "" {
        let axis_field = take_prefix(tail, ["III", "II", "IV"], "p.108: rail set suffix must be II, III or IV");
        axes = axis_field[0];
        tail = axis_field[1];
    }
    if tail != "" { refuse("invalid", "p.108: unexpected ordering-code suffix"); }
    if rail_only && protection != "SS" { refuse("invalid", "p.108: dust protection applies to blocks"); }
    if kind == "block" && cap { refuse("invalid", "p.108: RC requires a rail"); }
    if special { refuse("invalid", "p.108: special E geometry requires a customer drawing"); }
    if kind != "block" {
        let length_mm = parse_int(length);
        if length_mm < 100 || length_mm > 4000 { refuse("invalid", "p.109: rail length must be 100–4000 mm"); }
        if mounting == "T" { refuse("invalid", "p.109: bottom mounting rail has no dimension table in this chapter"); }
    }
    #{ kind: kind, size: size, block_key: block_key, count: count,
       length: length, mounting: mounting, preload: preload, accuracy: accuracy,
       material: material, axes: axes, protection: protection, cap: cap }
}

fn resolve(fields) {
    let parsed = catalogue(fields.code);
    refuse("not_modelled", "QE geometry and vector proof are incomplete; no insertion available");
}

fn fields(configuration, parameters) {
    #{ code: parameters.code }
}
