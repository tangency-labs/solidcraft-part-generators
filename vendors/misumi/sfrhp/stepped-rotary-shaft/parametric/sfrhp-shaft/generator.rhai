// MISUMI rotary shafts with one stepped end: 2019 US catalog pp.870-871, one configuration row per printed D.
fn left() { " (2019 US catalog p.870)" }
fn right() { " (2019 US catalog p.871)" }
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn rule(name) { tnum("drawing", name, "value") }
fn whole(name) { table("drawing", name, "value").to_string() }
fn listed(items, wanted) {
    for item in items.to_string().split("|") { if item == wanted { return true; } }
    false
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn plain(text) {                        // digits without a leading zero
    if !digits(text) { return false; }
    text == "0" || !text.starts_with("0")
}
fn tenths(text) {                       // 33 or 33.5 as tenths of a millimeter; -1 when it is not written like that
    let parts = text.split(".");
    if parts.len() > 2 || !plain(parts[0]) { return -1; }
    let value = 10 * parse_int(parts[0]);
    if parts.len() == 1 { return value; }
    if parts[1].len() != 1 || !digits(parts[1]) { return -1; }
    value + parse_int(parts[1])
}
fn shown(value) {
    let units = value / 10;
    let rest = value - 10 * units;
    let text = units.to_string();
    if rest != 0 { text += "." + rest.to_string(); }
    text
}
fn numeric(text) {                      // starts with a digit; digits and points only
    if text == "" || text.starts_with(".") || text.len() > 7 { return false; }
    for c in text.split("") { if c != "" && !("0123456789.".contains(c)) { return false; } }
    true
}
fn alt_shaped(alt) {
    if alt == "" { return true; }
    if alt.len() > 30 || alt.starts_with("-") || alt.starts_with(".") { return false; }
    for c in alt.split("") { if c != "" && !("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-".contains(c)) { return false; } }
    true
}
fn shaped(d, long, step, p, alt) {      // the template also takes letters in a text field, so the shape is checked here
    if !digits(d) || d.len() > 3 { return false; }
    if !digits(p) || p.len() > 3 { return false; }
    if !numeric(long) || !numeric(step) { return false; }
    alt_shaped(alt)
}
fn written(d, long, step, p, alt) {
    let text = d + "-" + long;
    text += "-F" + step;
    text += "-P" + p;
    if alt != "" { text += "-" + alt; }
    text
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn d_problem(typ, d) {
    let offered = table("types", typ, "D_list");
    if listed(offered, d) { return ""; }
    let text = "D " + d + " mm is not offered in ";
    text += typ + left();
    text += "; offered: " + spelled(offered);
    let near = table("near", typ + "-" + d, "types");
    if near != () {
        text += "; D " + d;
        text += " mm in the same material and finish: " + spelled(near);
    }
    text
}
fn not_steps(letter, value) {
    let text = letter + " " + value;
    text + " is not a length in 0.1 mm steps, such as 33 or 33.5" + left()
}
fn l_problem(row, d, long) {
    let value = tenths(long);
    if value < 0 { return not_steps("L", long); }
    if value >= 10.0 * tnum("sizes", row, "l_min") && value <= 10.0 * tnum("sizes", row, "l_max") { return ""; }
    let text = "L " + long + " mm is outside the printed range ";
    text += table("sizes", row, "l_min").to_string() + " to ";
    text += table("sizes", row, "l_max").to_string() + " mm for D ";
    text + d + " mm" + left()
}
fn p_problem(row, d, p) {
    if !plain(p) { return "P " + p + " is not a whole number of millimeters" + left(); }
    let value = parse_int(p);
    if value >= tnum("sizes", row, "p_min") && value < parse_int(d) { return ""; }
    let text = "P " + p + " mm is outside the printed range ";
    text += table("sizes", row, "p_min").to_string() + " to ";
    text += (parse_int(d) - 1).to_string() + " mm for D ";
    text + d + " mm" + left()
}
fn f_problem(step, p) {
    let value = tenths(step);
    if value < 0 { return not_steps("F", step); }
    let text = "F " + step;
    if value < 10.0 * rule("f_min") {
        text += " mm is less than the printed " + whole("f_min");
        return text + " mm" + left();
    }
    let most = parse_int(whole("f_factor")) * parse_int(p);
    if value <= 10 * most { return ""; }
    text += " mm is over the printed P x " + whole("f_factor");
    text += " = " + most.to_string();
    text + " mm" + left()
}
fn y_problem(row, long, step) {
    let value = tenths(long) + tenths(step);
    if value <= 10.0 * tnum("sizes", row, "y_max") { return ""; }
    let text = "L + F is " + shown(value);
    text += " mm, over the printed largest Y " + table("sizes", row, "y_max").to_string();
    text + " mm" + left()
}
fn head_of(token) {                     // the letters an alteration starts with
    let text = "";
    for c in token.split("") {
        if c == "" { continue; }
        if !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(c)) { return text; }
        text += c;
    }
    text
}
fn ckc_longest(d) {
    if parse_int(d) <= rule("ckc_small_d") { return whole("ckc_small_l"); }
    whole("ckc_large_l")
}
fn tolerance_problem(typ, d, long, head, value) {
    if value != "" { return head + " takes no number" + right(); }
    if head == "LKC" {
        if tenths(long) < 10.0 * rule("lkc_below") { return ""; }
        return "LKC is printed for L less than " + whole("lkc_below") + " mm only" + right();
    }
    if table("types", typ, "d_class") == "h9" { return "CKC is not applicable to a D part of h9 (cold-drawn)" + right(); }
    let limit = ckc_longest(d);
    if tenths(long) <= 10 * parse_int(limit) { return ""; }
    let text = "CKC is printed for L up to " + limit;
    text += " mm with D " + d;
    text + " mm" + right()
}
fn cut_problem(d, long, head, value) {
    let width = table("flats", d, "l2");
    let what = " mm flats";
    if head == "UC" { width = table("grooves", d, "l1"); what = " mm groove"; }
    if width == () { return "UC is not applicable to D 13 mm or more" + right(); }
    if !plain(value) {
        let text = head + " needs a whole number of millimeters, such as ";
        return text + head + "10" + right();
    }
    if head == "UC" && parse_int(value) < rule("uc_min") {
        let text = "UC " + value + " mm is less than the printed ";
        return text + whole("uc_min") + " mm" + right();
    }
    if 10 * (parse_int(value) + parse_int(width.to_string())) <= tenths(long) { return ""; }
    let text = head + " " + value;
    text += " mm and the " + width.to_string();
    text += what + " do not fit in L ";
    text + shown(tenths(long)) + " mm" + right()
}
fn alt_problem(typ, d, long, alt) {
    if alt == "" { return ""; }
    let tokens = alt.split("-");
    let head = head_of(tokens[0]);
    let modeled = table("alterations", head, "modeled");
    if modeled == () {
        let text = "alteration " + tokens[0] + " is not printed; printed: ";
        return text + spelled(table("lists", "alterations", "items")) + right();
    }
    if modeled.to_string() == "0" {
        let text = "alteration " + head + " is printed but not modeled: ";
        return text + table("alterations", head, "reason") + right();
    }
    if tokens.len() > 1 { return "only one alteration in a code is modeled" + right(); }
    let value = tokens[0].sub_string(head.len());
    if head == "LKC" || head == "CKC" { return tolerance_problem(typ, d, long, head, value); }
    cut_problem(d, long, head, value)
}
fn problem(typ, d, long, step, p, alt) {
    let text = d_problem(typ, d);
    if text != "" { return text; }
    let row = table("types", typ, "size_table") + "-" + d;
    text = l_problem(row, d, long);
    if text != "" { return text; }
    text = p_problem(row, d, p);
    if text != "" { return text; }
    text = f_problem(step, p);
    if text != "" { return text; }
    text = y_problem(row, long, step);
    if text != "" { return text; }
    alt_problem(typ, d, long, alt)
}
fn is_code(typ, rest) {                 // rest: <D>-<L>-F<F>-P<P> with or without an alteration, exactly as printed
    let parts = rest.split("-");
    if parts.len() < 4 || !parts[2].starts_with("F") || !parts[3].starts_with("P") { return false; }
    let alt = "";
    for i in 4..parts.len() {
        if i > 4 { alt += "-"; }
        alt += parts[i];
    }
    if parts.len() > 4 && alt == "" { return false; }
    let step = parts[2].sub_string(1);
    let p = parts[3].sub_string(1);
    if !shaped(parts[0], parts[1], step, p, alt) { return false; }
    problem(typ, parts[0], parts[1], step, p, alt) == ""
}
fn swapped(typ, rest) {                 // P before F: the code in the printed order, or "" when that is no code either
    let parts = rest.split("-");
    if parts.len() < 4 || !parts[2].starts_with("P") || !parts[3].starts_with("F") { return ""; }
    let code = parts[0] + "-" + parts[1];
    code += "-" + parts[3];
    code += "-" + parts[2];
    for i in 4..parts.len() { code += "-" + parts[i]; }
    if is_code(typ, code) { return typ + code; }
    ""
}
fn suggest(typ, rest) {                 // the code lacks a hyphen: names every real code with one more; always refuses
    let turned = swapped(typ, rest);
    if turned != "" { refuse("invalid", typ + rest + ": did you mean " + turned + "?"); }
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI rotary shafts with one stepped end ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn l_tolerance(long, alt) {
    let value = tenths(long);
    if alt == "LKC" {
        if value < 10.0 * rule("lkc_fine_below") { return "+/-" + whole("lkc_fine") + " mm"; }
        return "+/-" + whole("lkc_coarse") + " mm";
    }
    for band in table("lists", "lengths", "items").split("|") {
        if value > 10.0 * tnum("lengths", band, "over") && value <= 10.0 * tnum("lengths", band, "up_to") {
            return table("lengths", band, "tolerance");
        }
    }
    "none printed"
}
fn description(number, typ, small, alt) {
    let text = "MISUMI " + number + " rotary shaft, one end stepped, 2019 US catalog pp.870-871. ";
    text += "L is the thick part alone, F the step. D and P are drawn at their nominal size; their printed limits are in the part's properties.";
    if small { text += " The chamfer at the shoulder is the largest printed (C0.2 or less)."; }
    if alt == "CKC" { text += " Concentricity 0.02 mm ordered (CKC)."; }
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let d = fields.d_code.to_string();
    let long = fields.length_code.to_string();
    let step = fields.step_l_code.to_string();
    let p = fields.step_d_code.to_string();
    let alt = "";
    if fields.alt != () { alt = fields.alt.to_string().to_upper(); }
    let rest = written(d, long, step, p, alt);
    if !shaped(d, long, step, p, alt) { suggest(typ, rest.to_upper()); }
    let wrong = problem(typ, d, long, step, p, alt);
    if wrong != "" { refuse("invalid", typ + rest + ": " + wrong); }

    let long_text = shown(tenths(long));
    let step_text = shown(tenths(step));
    let number = typ + written(d, long_text, step_text, p, alt);
    let small = parse_int(d) - parse_int(p) <= rule("step_gap");
    let edge = rule("chamfer");
    if small { edge = rule("chamfer_step"); }
    let shown_alt = "NONE";
    if alt != "" { shown_alt = alt; }
    let params = #{ part_type: typ, d_code: d, length_code: long_text, step_l_code: step_text, step_d_code: p, alt_code: shown_alt,
        length: parse_float(long_text), step_l: parse_float(step_text), step_d: parse_float(p), chamfer_step: edge, groove_on: 0, flats_on: 0 };
    let head = head_of(alt);
    if head == "UC" { params.groove_on = 1; params.groove_at = parse_float(alt.sub_string(2)); }
    if head == "SC" { params.flats_on = 1; params.flats_at = parse_float(alt.sub_string(2)); }
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"),
        d_tolerance: table("limits", d, table("types", typ, "d_class")), p_tolerance: table("limits", p, table("types", typ, "p_class")),
        l_tolerance: l_tolerance(long, alt), description: description(number, typ, small, alt) };
    #{ configuration: d, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let alt = ();
    if parameters.alt_code != "NONE" { alt = parameters.alt_code; }
    #{ part_type: parameters.part_type, d_code: parameters.d_code, length_code: parameters.length_code, step_l_code: parameters.step_l_code, step_d_code: parameters.step_d_code, alt: alt }
}
