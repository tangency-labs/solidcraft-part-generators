// G99TE24-2410 printed p.108; block rows cite pp.114,116–118.
fn take_prefix(text, choices, rule) {
    for choice in choices {
        let matches = text.starts_with(choice);
        if matches {
            let prefix_length = choice.len();
            let rest = text.sub_string(prefix_length);
            return [choice, rest];
        }
    }
    refuse("invalid", rule);
}

fn digits(text) {
    let value = "";
    for ch in text.chars() {
        let is_digit = "0123456789".contains(ch);
        if !is_digit { break; }
        value += ch;
    }
    let digit_count = value.len();
    let rest = text.sub_string(digit_count);
    [value, rest]
}

// p.108 note 1: the letters of a matched-rail numeral, and what follows its tens.
fn numeral_of(text) {
    let found = "";
    for ch in text.chars() {
        if !"IVX".contains(ch) { break; }
        found += ch;
    }
    found
}

fn after_tens(numeral) {
    let rest = numeral;
    let tens = 0;
    while tens < 3 && rest.starts_with("X") {
        rest = rest.sub_string(1);
        tens += 1;
    }
    rest
}

fn catalog(code) {
    let normalized = code.to_upper();
    normalized.replace(" ", "");
    let pieces = normalized.split("+");
    let core = pieces[0];
    let seen = [];
    let protection = "SS";
    let cap = false;
    let piece_count = pieces.len();
    for i in 1..piece_count {
        let option = pieces[i];
        let repeated = seen.contains(option);
        let options = ["ZZ", "DD", "KK", "RC"];
        let supported = options.contains(option);
        let invalid_option = repeated || !supported;
        if invalid_option {
            refuse("invalid", "p.108: options must be distinct ZZ, DD, KK or RC");
        }
        seen.push(option);
        if option == "RC" { cap = true; }
        else {
            if protection != "SS" { refuse("invalid", "p.113: choose one dust protection option"); }
            protection = option;
        }
    }
    let prefix = take_prefix(core, ["QEH", "QEW"],
        "p.108: expected QE block");
    let prefix_name = prefix[0];
    let square = prefix_name == "QEH";
    let size_field = take_prefix(prefix[1], ["15", "20", "25", "30", "35"],
        "p.108: size must be 15, 20, 25, 30 or 35");
    let size = size_field[0];
    let tail = size_field[1];
    let kind = "block";
    let block_key = "NONE";
    let special = false;
    let load_field = take_prefix(tail, ["S", "C"], "p.108: load type must be S or C");
    let mount_field = take_prefix(load_field[1], ["A", "B"], "p.108: block mounting must be A or B");
    if square && mount_field[0] == "B" {
        refuse("invalid", "pp.116–118: square blocks have top mounting A only");
    }
    block_key = prefix_name;
    block_key += size;
    block_key += load_field[0];
    block_key += mount_field[0];
    tail = mount_field[1];
    if tail.starts_with("E") { special = true; tail = tail.sub_string(1); }
    let count = "1";
    let length = "0";
    let mounting = "NONE";
    let number = digits(tail);
    if number[0] != "" {
        let count_text = number[0];
        let leading_zero = count_text.starts_with("0");
        if leading_zero { refuse("invalid", "p.108: block count must be positive with no leading zero"); }
        count = number[0];
        tail = number[1];
        kind = "assembly";
    }
    if kind != "block" {
        let mount_field = take_prefix(tail, ["R", "U", "T"], "p.108: rail mounting must be R, U or T");
        mounting = mount_field[0];
        let number = digits(mount_field[1]);
        if number[0] == "" { refuse("invalid", "p.108: rail length is required in millimeters"); }
        length = number[0];
        tail = number[1];
        if tail.starts_with("E") { special = true; tail = tail.sub_string(1); }
    }
    let preload = "NONE";
    let choices = ["Z0", "ZA"];
    if kind == "assembly" { choices.push("ZB"); }
    let preload_field = take_prefix(tail, choices, "p.108: block preload is Z0/ZA; assembly also permits ZB");
    preload = preload_field[0];
    tail = preload_field[1];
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
        axes = numeral_of(tail);
        let letters = axes.len();
        tail = tail.sub_string(letters);
        let rest = after_tens(axes);
        let units = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"];
        let canonical = units.contains(rest);
        if axes == "I" || !canonical {
            refuse("invalid", "p.108 note 1: matched rails are counted with a Roman numeral of I, V and X from II; a single rail has no symbol");
        }
    }
    if tail != "" { refuse("invalid", "p.108: unexpected ordering-code suffix"); }
    if kind == "block" && cap { refuse("invalid", "p.108: RC requires a rail"); }
    if kind == "assembly" && count.len() > 1 { refuse("not_modelled", "p.108: more than four blocks per rail are not modeled"); }
    if kind == "assembly" && parse_int(count) > 4 { refuse("not_modelled", "p.108: more than four blocks per rail are not modeled"); }
    if special { refuse("invalid", "p.108: special E geometry requires a customer drawing"); }
    if kind != "block" {
        // parse_int() reads 18 digits, not a longer run
        if length.len() > 18 { refuse("invalid", "p.109: rail length must be 100–4000 mm"); }
        let length_mm = parse_int(length);
        if length_mm < 100 || length_mm > 4000 { refuse("invalid", "p.109: rail length must be 100–4000 mm"); }
        if material == "stainless steel" && length_mm > 2000 { refuse("invalid", "p.56 note 4: a stainless steel size 15 rail is at most 2000 mm long"); }
        if mounting == "U" { refuse("not_modelled", "pp.108-118: U mounting is offered, but no U counterbore diameter, depth or through-hole diameter is printed (shared EG rail: p.53 Table 2-2-15; pp.56-59)"); }
        if mounting == "T" { refuse("not_modelled", "p.109: bottom mounting rail is offered but no dimension table is supplied in this chapter"); }
    }
    #{ kind: kind, size: size, block_key: block_key, count: count,
       length: length, mounting: mounting, preload: preload, accuracy: accuracy,
       material: material, axes: axes, protection: protection, cap: cap }
}

fn resolve(fields) {
    let code = fields.series + fields.ordering_code;
    let parsed = catalog(code);
    if parsed.kind != "block" {
        refuse("not_modelled", "This design accepts blocks only");
    }
    let configuration = parsed.block_key;
    configuration += ":";
    configuration += parsed.protection;
    // the newest shape (docs/designs.md "Shape revisions"); a part saved before it keeps the recipe's 1
    let params = #{ code: code, shape_revision: "2" };
    params.ledge_depth = table("side_step", code.sub_string(0, 3), "depth").to_string()+" mm";   // left side step, pp.116-118
    let description = "HIWIN QE block, G99TE24-2410 pp.114,116–118. Envelope and rail clearance are appearance, approximate; flange and raceway geometry incomplete. Not made, endorsed or checked by HIWIN.";
    let props = #{ part_number: code, material: parsed.material, description: description };
    #{ configuration: configuration, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let series = parameters.code.sub_string(0, 3);
    let ordering_code = parameters.code.sub_string(3);
    #{ series: series, ordering_code: ordering_code }
}
