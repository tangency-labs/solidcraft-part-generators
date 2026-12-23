// MISUMI locating pins, spherical small head, tapped shank: 2019 US catalog pp.1580 and 1581.
// Sizes are compared in hundredths of a millimeter. The checker gives the same words (src/catalogue.py).
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn zeros(text) {
    for c in text.split("") { if c != "" && c != "0" { return false; } }
    true
}
fn hundredths(text) {                   // hundredths of 4, 4.5 or 4.00, else -1
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) || parts[0].len() > 3 { return -1; }
    let value = 100 * parse_int(parts[0]);
    if parts.len() == 1 || parts[1] == "" { return value; }
    if !digits(parts[1]) { return -1; }
    let tail = parts[1] + "00";
    if parts[1].len() > 2 && !zeros(parts[1].sub_string(2)) { return -1; }
    value + parse_int(tail.sub_string(0, 2))
}
fn two(value) {
    let rest = value - 100 * (value / 100);
    let text = (value / 100).to_string() + ".";
    if rest < 10 { text += "0"; }
    text + rest.to_string()
}
fn short(value) {
    let rest = value - 100 * (value / 100);
    let text = (value / 100).to_string();
    if rest == 0 { return text; }
    let tenth = rest / 10;
    let last = rest - 10 * tenth;
    text += "." + tenth.to_string();
    if last != 0 { text += last.to_string(); }
    text
}
fn num(name, key, col) { table(name, key, col).to_int() }
fn limit(key) { num("limits", key, "value") }
fn number_of(d_code) {                  // D without its T
    let text = d_code;
    if text.ends_with("T") { text = text.sub_string(0, text.len() - 1); }
    text
}
fn listed_in(list, item) {
    for one in list { if one == item { return true; } }
    false
}
fn refused(code, why, page) { refuse("invalid", code + ": " + why + " (2019 US catalog p." + page + ")"); }
fn not_a_code() {
    let text = "not a MISUMI locating pin ordering code; write it as JPQSTB6-4, JPQSTA6-4.00 or FPQSTA6-P4.00-L10-B5.5 ";
    refuse("invalid", text + "(2019 US catalog pp.1580-1581)");
}
fn shaped(text, allowed) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !(allowed.contains(c)) { return false; } }
    true
}
fn d_shaped(text) {
    let core = number_of(text);
    digits(core) && core.len() <= 2
}
fn table_of(typ, shape) {
    if shape == "TB" {
        if typ == "JPQS" || typ == "SJPQS" { return "selectable"; }
        return "";
    }
    if table("types", typ, "kind").to_string() == "fixed" { return "configurable"; }
    "free"
}
fn series(code, typ, shape, d_code) {
    let name = table_of(typ, shape);
    if name == "" { refused(code, "the P selectable shape TB is printed for JPQS and SJPQS only, not " + typ, "1580"); }
    let listed = table("series", name, "items").to_string();
    if !listed_in(listed.split(", "), d_code) {
        let page = "1580";
        if name == "free" { page = "1581"; }
        refused(code, "D " + d_code + " is not listed for " + typ + shape + "; listed: " + listed, page);
    }
    name
}
fn picked(code, typ, d_code, text) {
    let value = hundredths(text);
    let list = table("selectable", d_code, "p").to_string().split("|");
    if value < 0 || !listed_in(list, short(value)) {
        let listed = "";
        for one in list {
            if listed != "" { listed += ", "; }
            listed += one;
        }
        let msg1 = "P ";
        msg1 += text;
        msg1 += " is not listed for ";
        msg1 += typ;
        msg1 += "TB";
        msg1 += d_code;
        msg1 += "; listed: ";
        msg1 += listed;
        refused(code, msg1, "1580");
    }
    value
}
fn ranged(code, name, d_code, text) {
    let value = hundredths(text);
    let low = num(name, d_code, "p_min");
    let high = num(name, d_code, "p_max");
    if value < low || value > high {
        let page = "1580";
        if name == "free" { page = "1581"; }
        let msg1 = "P ";
        msg1 += text;
        msg1 += " is not offered for D ";
        msg1 += d_code;
        msg1 += ": ";
        msg1 += two(low);
        msg1 += " to ";
        msg1 += two(high);
        msg1 += " in 0.01 steps";
        refused(code, msg1, page);
    }
    value
}
fn length_of(code, shape, d_code, text) {
    let col = "l_min";
    let of = "D ";
    if shape == "TD" { col = "l_min_diamond"; of = "the diamond D "; }
    let low = num("free", d_code, col) / 100;
    let high = num("free", d_code, "l_max") / 100;
    let value = hundredths(text);
    let whole = value >= 0 && value == 100 * (value / 100);
    if !whole || value / 100 < low || value / 100 > high {
        let head = "L " + text + " is not offered for " + of + d_code;
        refused(code, head + ": " + low.to_string() + " to " + high.to_string() + " in 1 mm steps", "1581");
    }
    value
}
fn head_length(code, shape, d_code, text) {
    let col = "b_max";
    let of = "D ";
    if shape == "TD" { col = "b_max_diamond"; of = "the diamond D "; }
    let low = num("free", d_code, "b_min");
    let high = num("free", d_code, col);
    let value = hundredths(text);
    let stepped = value >= 0 && value == 10 * (value / 10);
    if !stepped || value < low || value > high {
        let head = "B " + text + " is not offered for " + of + d_code;
        refused(code, head + ": " + short(low) + " to " + short(high) + " in 0.1 steps", "1581");
    }
    value
}
fn wrench(code, shape, d_code, p, b) {
    let key = number_of(d_code);
    let which = "lac_round_d";
    if shape == "TD" { which = "lac_diamond_d"; }
    let least = limit(which) / 100;
    if parse_int(key) < least || !listed_in(["8", "10", "12", "13", "16", "20"], key) {
        refused(code, "LAC is printed for D " + least.to_string() + " or more on this head shape", "1581");
    }
    let col = "p_min";
    if shape == "TD" { col = "p_min_diamond"; }
    let low = num("wrench", key, col);
    let high = num("wrench", key, "p_max");
    if p < low || p > high { refused(code, "LAC needs P " + two(low) + " to " + two(high) + " for D " + d_code, "1581"); }
    let need = num("wrench", key, "b_min");
    if b < need { refused(code, "LAC needs B " + short(need) + " or more for D " + d_code, "1581"); }
}
fn alteration(code, shape, d_code, p, b, alt) {
    if alt == "" { return; }
    if alt != "RC" && alt != "LAC" { refused(code, "alteration " + alt + " is not printed; printed: RC, LAC, not both", "1581"); }
    if shape == "TB" { refused(code, "no alteration is available on the P selectable type", "1581"); }
    if alt == "LAC" { wrench(code, shape, d_code, p, b); return; }
    let gap = limit("rc_gap");
    if 100 * parse_int(number_of(d_code)) - p < gap { refused(code, "RC needs D-P " + short(gap) + " or more", "1581"); }
}
fn hole_for(p) {
    let q = 0;
    for i in ["0", "1", "2"] { if p >= num("holes", i, "from") { q = num("holes", i, "q"); } }
    q
}
fn text_or(value) {
    if value == () { return ""; }
    value.to_string().to_upper()
}
fn spelled(free, p_text, l_text) {      // [P text, L text] without the printed letters, or refused
    if !free {
        if l_text != "" || p_text.starts_with("P") { not_a_code(); }
        return [p_text, ""];
    }
    if l_text == "" || p_text.starts_with("P") != l_text.starts_with("L") { not_a_code(); }
    let p = p_text;
    let l = l_text;
    if p.starts_with("P") { p = p.sub_string(1); l = l.sub_string(1); }
    [p, l]
}
fn given_code(typ, shape, d_code, sizes, b_text, alt) {
    let name = typ + shape + d_code;
    let text = name + "-" + sizes[0];
    if sizes[1] != "" { text = name + "-P" + sizes[0] + "-L" + sizes[1] + "-B" + b_text; }
    if alt != "" { text += "-" + alt; }
    text
}
fn led(text, letter) {                  // a number, with or without its printed letter: a digit comes first
    let core = text;
    if letter != "" && core.starts_with(letter) { core = core.sub_string(1); }
    core != "" && "0123456789".contains(core.sub_string(0, 1))
}
fn read_texts(fields) {                 // the fields of the code, checked for their characters
    if fields.joined != () { not_a_code(); }
    let out = #{};
    out.typ = fields.part_type.to_string();
    let shape = fields.shape_code.to_string();
    out.shape = shape.to_upper();
    out.d = text_or(fields.d_code);
    out.p = text_or(fields.p_code);
    out.l = text_or(fields.l_code);
    out.b = text_or(fields.b_code);
    out.alt = text_or(fields.alt);
    if !d_shaped(out.d) || !shaped(out.p, "P0123456789.") { not_a_code(); }
    if out.l != "" && !shaped(out.l, "L0123456789.") { not_a_code(); }
    if out.b != "" && !shaped(out.b, "0123456789.") { not_a_code(); }
    if (out.l == "") != (out.b == "") { not_a_code(); }
    if out.alt != "" && !shaped(out.alt, "ABCDEFGHIJKLMNOPQRSTUVWXYZ") { not_a_code(); }
    if !led(out.p, "P") { not_a_code(); }
    if out.l != "" && !led(out.l, "L") { not_a_code(); }
    if out.l != "" && !led(out.b, "") { not_a_code(); }
    out
}
fn thread_key(m, depth) {
    let name = m;
    if m == "M2.6" { name = "M26"; }
    name + "x" + (depth / 100).to_string()
}
fn row_name(shape, alt, m, depth) {
    let row = "round";
    if shape == "TD" { row = "diamond"; }
    if alt != "" { row += "-" + alt; }
    row + "-" + thread_key(m, depth)
}
fn numbered(t, free, p, l, b) {         // the part number as the page writes it
    let name = t.typ + t.shape + t.d;
    let text = name + "-" + two(p);
    if t.shape == "TB" { text = name + "-" + short(p); }
    if free { text = name + "-P" + two(p) + "-L" + (l / 100).to_string() + "-B" + short(b); }
    if t.alt != "" { text += "-" + t.alt; }
    text
}
fn resolve(fields) {
    let t = read_texts(fields);
    let free = table("types", t.typ, "kind").to_string() == "free" && t.shape != "TB";
    let sizes = spelled(free, t.p, t.l);
    let given = given_code(t.typ, t.shape, t.d, sizes, t.b, t.alt);
    let name = series(given, t.typ, t.shape, t.d);
    let p = 0;
    if t.shape == "TB" { p = picked(given, t.typ, t.d, sizes[0]); } else { p = ranged(given, name, t.d, sizes[0]); }
    let l = 0;
    let b = 0;
    if free {
        l = length_of(given, t.shape, t.d, sizes[1]);
        b = head_length(given, t.shape, t.d, t.b);
    } else {
        if t.b != "" { not_a_code(); }
        l = num(name, t.d, "l");
        b = num(name, t.d, "b");
    }
    alteration(given, t.shape, t.d, p, b, t.alt);

    let m = table(name, t.d, "m").to_string();
    let depth = num(name, t.d, "depth");
    let number = numbered(t, free, p, l, b);
    let land = 200;
    if t.shape == "TD" { land = num(name, t.d, "w"); }
    let q = 200;
    if t.alt == "LAC" { q = hole_for(p); }
    let page = "1580";
    if free { page = "1581"; }
    let desc = "MISUMI " + number + " locating pin, 2019 US catalog p." + page + ". D, P, L, B and the thread depth are drawn at their nominal values.";
    desc += " The tap hole beyond the thread, the relief corner radii and the center hole at the tip are not drawn.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let alt_code = t.alt;
    if alt_code == "" { alt_code = "NONE"; }
    let params = #{ part_type: t.typ, shape_code: t.shape, d_code: t.d, alt_code: alt_code, shank_d: parse_int(number_of(t.d)) * 1.0,
        head_d: p / 100.0, shank_l: l / 100.0, head_b: b / 100.0, land_w: land / 100.0, wrench_q: q / 100.0,
        pilot_d: num("pilots", m, "pilot") / 100.0, tap_depth: depth / 100.0 };
    let props = #{ part_number: number, material: table("types", t.typ, "material"), surface: table("types", t.typ, "surface"), description: desc };
    #{ configuration: row_name(t.shape, t.alt, m, depth), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let free = table("types", parameters.part_type, "kind").to_string() == "free";
    let p = (100.0 * parameters.head_d + 0.5).to_int();
    let out = #{ part_type: parameters.part_type, shape_code: parameters.shape_code, d_code: parameters.d_code, p_code: two(p) };
    if parameters.shape_code == "TB" { out.p_code = short(p); }
    if free {
        out.p_code = "P" + out.p_code;
        out.l_code = "L" + ((parameters.shank_l + 0.5).to_int()).to_string();
        out.b_code = short((100.0 * parameters.head_b + 0.5).to_int());
    }
    if parameters.alt_code != "NONE" { out.alt = parameters.alt_code; }
    out
}
