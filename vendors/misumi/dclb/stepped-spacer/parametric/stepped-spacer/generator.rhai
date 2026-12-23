// MISUMI DCL and MCL stepped spacers: 2019 US catalog p.2323, one row per printed D range.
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
fn tenths(tbl, row, col) { (10.0 * tnum(tbl, row, col)).round().to_int() }
fn shown(value) {                       // 12 or 12.5, from tenths
    let text = ((value - value % 10) / 10).to_int().to_string();
    if value % 10 != 0 { text += "." + (value % 10).to_int().to_string(); }
    text
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn read_number(text) {                  // tenths of 33 or 33.5; -1 when it is not written like that
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) || parts[0].len() > 4 { return -1; }
    if parts[0].len() > 1 && parts[0].starts_with("0") { return -1; }
    let value = 10 * parse_int(parts[0]);
    if parts.len() == 1 { return value; }
    if !digits(parts[1]) || parts[1].len() != 1 { return -1; }
    value + parse_int(parts[1])
}
fn outside(name, letter, value, low, high) {
    let text = name + ": " + letter + " " + shown(value) + " mm is outside the printed ";
    text + shown(low) + " to " + shown(high) + " mm"
}
fn row_of(d) {
    for key in table("lists", "rows", "items").to_string().split("|") {
        if tenths("sizes", key, "d_min") <= d && d <= tenths("sizes", key, "d_max") { return key; }
    }
    ""
}
fn d_range(name, d, page) {
    let low = 100000;
    let high = 0;
    for key in table("lists", "rows", "items").to_string().split("|") {
        low = if tenths("sizes", key, "d_min") < low { tenths("sizes", key, "d_min") } else { low };
        high = if tenths("sizes", key, "d_max") > high { tenths("sizes", key, "d_max") } else { high };
    }
    outside(name, "D", d, low, high) + " " + page
}
fn not_step(name, d, page) {
    let down = d - d % 5;
    let text = name + ": D " + shown(d) + " mm is not a 0.5 mm step; the nearest are ";
    text + shown(down) + " and " + shown(down + 5) + " " + page
}
fn bad_number(name, letter, written, page) {
    let text = name + ": " + letter;
    text += " " + written;
    text + " is not a number in 0.1 mm steps, such as 12 or 12.5 " + page
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, texts) {
    let page = "(2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    let letters = ["D", "V", "H", "T", "L"];
    let name = typ;
    for i in 0..letters.len() { name += "-" + letters[i] + texts[i]; }
    let values = [];
    for i in 0..letters.len() {
        let value = read_number(texts[i]);
        if value < 0 {
            let letter = letters[i];
            let written = texts[i];
            return bad_number(name, letter, written, page);
        }
        values.push(value);
    }
    let d = values[0];
    if d % 5 != 0 { return not_step(name, d, page); }
    let key = row_of(d);
    if key == "" { return d_range(name, d, page); }
    size_problem(typ, name, page, key, values)
}
fn number_text(part, letter) {         // "12.5" of V12.5; "" when the part is not the letter and a number
    if part.len() < 2 || part.len() > 7 || !part.starts_with(letter) { return ""; }
    let text = part.sub_string(1);
    for c in text.split("") { if c != "" && !("0123456789.".contains(c)) { return ""; } }
    text
}
fn split_code(rest) {                   // rest: -D..-V.. as printed; () when it is not written like that
    let letters = ["D", "V", "H", "T", "L"];
    let parts = rest.split("-");
    if parts.len() != letters.len() + 1 || parts[0] != "" { return (); }
    let texts = [];
    for i in 0..letters.len() {
        let text = number_text(parts[i + 1], letters[i]);
        if text == "" { return (); }
        texts.push(text);
    }
    texts
}
fn suggest(typ, rest) {                 // the code lacks a hyphen: names every real code with one more; always refuses
    let names = "";
    let last = "";
    for i in 0..rest.len() {
        let more = rest.sub_string(0, i);
        more += "-" + rest.sub_string(i);
        let texts = split_code(more);
        if texts == () { continue; }
        if problem(typ, texts) != "" { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + more;
    }
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI DCL, MCL and DWSS spacers ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn not_offered(name, letter, value, d, low, high) {
    let text = name + ": " + letter + " " + shown(value) + " mm is not offered with D " + shown(d);
    text + " mm: 0.5 mm steps from " + shown(low) + " to " + shown(high)
}
fn v_problem(name, page, key, d, v) {
    let low = tenths("sizes", key, "v_min");
    let high = tenths("sizes", key, "v_max");
    let gap = d - tenths("sizes", key, "v_gap");
    if gap < high { high = gap; }
    if v % 5 == 0 && low <= v && v <= high { return ""; }
    let text = not_offered(name, "V", v, d, low, high);
    text += " (printed " + shown(low) + " to " + shown(tenths("sizes", key, "v_max"));
    text + " and V <= D - " + table("sizes", key, "v_gap").to_string() + ") " + page
}
fn h_problem(name, page, key, d, h) {
    let low = tenths("sizes", key, "h_min");
    let high = tenths("sizes", key, "h_max");
    let least = d + tenths("sizes", key, "h_add_min");
    let most = d + tenths("sizes", key, "h_add_max");
    if least > low { low = least; }
    if most < high { high = most; }
    if h % 5 == 0 && low <= h && h <= high { return ""; }
    let text = not_offered(name, "H", h, d, low, high);
    text += " (printed " + shown(tenths("sizes", key, "h_min")) + " to " + shown(tenths("sizes", key, "h_max"));
    text += " and D + " + table("sizes", key, "h_add_min").to_string() + " <= H <= D + ";
    text + table("sizes", key, "h_add_max").to_string() + ") " + page
}
fn size_problem(typ, name, page, key, values) {
    let d = values[0];
    let v = values[1];
    let wrong = v_problem(name, page, key, d, v);
    if wrong != "" { return wrong; }
    wrong = h_problem(name, page, key, d, values[2]);
    if wrong != "" { return wrong; }
    let t = values[3];
    let long = values[4];
    if t < tenths("sizes", key, "t_min") || t > tenths("sizes", key, "t_max") {
        return outside(name, "T", t, tenths("sizes", key, "t_min"), tenths("sizes", key, "t_max")) + " " + page;
    }
    if long < tenths("sizes", key, "l_min") || long > tenths("sizes", key, "l_max") {
        return outside(name, "L", long, tenths("sizes", key, "l_min"), tenths("sizes", key, "l_max")) + " " + page;
    }
    let ratio = tnum("drawing", "length_ratio", "value").to_int();
    if long + t <= ratio * v { return ""; }
    let text = name + ": L + T is " + shown(long + t) + " mm, over V x " + ratio.to_string();
    text += " = " + shown(ratio * v) + " mm; the page prints L + T <= V x ";
    text + ratio.to_string() + " " + page
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let rest = "-" + fields.after.to_upper();
    let texts = split_code(rest);
    if texts == () { suggest(typ, rest); }
    let wrong = problem(typ, texts);
    if wrong != "" { refuse("invalid", wrong); }

    let d = read_number(texts[0]);
    let v = read_number(texts[1]);
    let h = read_number(texts[2]);
    let t = read_number(texts[3]);
    let long = read_number(texts[4]);
    let key = row_of(d);
    let number = typ + "-D" + shown(d) + "-V" + shown(v) + "-H" + shown(h);
    number += "-T" + shown(t) + "-L" + shown(long);
    let ratio = tnum("drawing", "relief_ratio", "value").to_int();
    let land = tnum("drawing", "relief_land", "value").to_int() * v;
    let cut = v >= tenths("drawing", "relief_v_min", "value") && t + long > ratio * v;
    let params = #{ part_type: typ, d_code: shown(d), v_code: shown(v), h_code: shown(h), t_code: shown(t), l_code: shown(long) };
    params.outer_d = d.to_float() / 10.0;
    params.bore_d = v.to_float() / 10.0;
    params.flange_d = h.to_float() / 10.0;
    params.flange_t = t.to_float() / 10.0;
    params.length = long.to_float() / 10.0;
    let middle = (tnum("drawing", "relief_lower", "value") + tnum("drawing", "relief_upper", "value")) / 2.0;
    params.relief_d = (v.to_float() + 10.0 * middle) / 10.0;
    params.relief = if cut { 1 } else { 0 };
    params.relief_at = if cut { land.to_float() / 10.0 } else { 0.0 };
    params.relief_len = if cut { (t + long - 2 * land).to_float() / 10.0 } else { 1.0 };
    let tolerance = "D h7, V H7, H 0/-0.2, T +-0.05, " + table("types", typ, "l_tolerance").to_string() + " mm";
    let desc = "MISUMI " + number + " stepped spacer, 2019 US catalog p." + table("types", typ, "page").to_string();
    desc += ". D, V, H, T and L are drawn at their nominal values; the edge chamfer (C0.5 or less) is not modeled.";
    if cut { desc += " The central relief between the two H7 lengths of V x 2 is drawn at V + 0.3, the middle of the printed +0.1/+0.5."; }
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), tolerances: tolerance, description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let after = "D" + parameters.d_code + "-V" + parameters.v_code + "-H" + parameters.h_code + "-T" + parameters.t_code + "-L" + parameters.l_code;
    #{ part_type: parameters.part_type, after: after }
}
