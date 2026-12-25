// MISUMI large head locating pins, threaded shank: 2019 US catalog pp.1548 and 1549.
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
fn numeral(text) {                      // 4, 4.5 or 4.00
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) { return false; }
    parts.len() == 1 || digits(parts[1])
}
fn hundredths(text) {                   // of a numeral, or -1 when it is finer than 0.01 or over 999
    let parts = text.split(".");
    if parts[0].len() > 3 { return -1; }
    let value = 100 * parse_int(parts[0]);
    if parts.len() == 1 { return value; }
    if parts[1].len() > 2 && !zeros(parts[1].sub_string(2)) { return -1; }
    let tail = parts[1] + "00";
    value + parse_int(tail.sub_string(0, 2))
}
fn two(value) {
    let rest = value - 100 * (value / 100);
    let text = (value / 100).to_string() + ".";
    if rest < 10 { text += "0"; }
    text + rest.to_string()
}
fn tenths(value) {                      // one decimal, as the page writes B: 4.0
    let rest = value - 100 * (value / 100);
    (value / 100).to_string() + "." + (rest / 10).to_string()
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
fn listed_in(list, item) {
    for entry in list { if entry == item { return true; } }
    false
}
fn refused(code, why, page) { refuse("invalid", code + ": " + why + " (2019 US catalog p." + page + ")"); }
fn not_modeled(code, why) { refuse("not_modelled", code + ": " + why + " (2019 US catalog p.1549)"); }
fn not_a_code() {
    let text = "not a MISUMI large head locating pin ordering code; write it as JPNBB3-3.5, JPNA3-5.20, FPNA5-P6.00-L5-B4.0 ";
    text += "or FPNLA8-P9.51-L8-B4.0-ML8 (2019 US catalog pp.1548-1549)";
    refuse("invalid", text);
}
fn text_or(value) {
    if value == () { return ""; }
    value.to_string().to_upper()
}
fn alt_shaped(text) {                   // letters, then digits
    let counted = false;
    for c in text.split("") {
        if c == "" { continue; }
        if "0123456789".contains(c) { counted = true; }
        else if counted || !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(c)) { return false; }
    }
    !("0123456789".contains(text.sub_string(0, 1)))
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
    out.ml = text_or(fields.ml_code);
    out.alt = text_or(fields.alt);
    if !digits(out.d) || out.d.len() > 2 { not_a_code(); }
    let p = out.p;
    if out.l == "" && p.starts_with("P") { p = p.sub_string(1); }
    if !numeral(p) { not_a_code(); }
    if out.l != "" && !(numeral(out.l) && numeral(out.b)) { not_a_code(); }
    if out.ml != "" && !numeral(out.ml) { not_a_code(); }
    if out.alt != "" && !alt_shaped(out.alt) { not_a_code(); }
    out
}
fn given_code(t) {                      // the code as it was typed
    let text = t.typ + t.shape + t.d;
    if t.l == "" { text += "-" + t.p; } else { text += "-P" + t.p + "-L" + t.l + "-B" + t.b; }
    if t.ml != "" { text += "-ML" + t.ml; }
    if t.alt != "" { text += "-" + t.alt; }
    text
}
fn formed(code, t, name) {              // the sizes the type takes are the ones written, else the code it should be
    let start = t.typ + t.shape + t.d + "-";
    if name == "selectable" || name == "configurable" {
        if t.l != "" { refused(code, "L and B are fixed by D for " + t.typ + "; write it as " + start + t.p, "1548"); }
        if t.p.starts_with("P") {
            let bare = t.p.sub_string(1);
            refused(code, "P is written without its letter for " + t.typ + "; write it as " + start + bare, "1548");
        }
        return;
    }
    if name == "free_ml" {
        if t.ml == "" { refused(code, t.typ + " needs P, L, B and ML, as in FPNLA8-P9.51-L8-B4.0-ML8", "1549"); }
        return;
    }
    if t.l == "" { refused(code, t.typ + " needs P, L and B, as in FPNA5-P6.00-L5-B4.0", "1548"); }
    if t.ml != "" { refused(code, "ML is fixed by D for " + t.typ + "; only FPNL, GFPNL, SFPNL and CFPNL take ML", "1548"); }
}
fn picked(code, t) {                    // P from the list of the BB shape
    let value = hundredths(t.p);
    let list = table("selectable", t.d, "p").to_string().split("|");
    if value < 0 || !listed_in(list, short(value)) {
        let listed = "";
        for entry in list {
            if listed != "" { listed += ", "; }
            listed += entry;
        }
        let text = "P " + t.p + " is not listed for " + t.typ;
        text += "BB" + t.d + "; listed: " + listed;
        refused(code, text, "1548");
    }
    value
}
fn ranged(code, t, name, page) {        // P in 0.01 steps
    let col = "p_max";
    let of = "D ";
    if name == "free" && t.shape == "D" { col = "p_max_diamond"; of = "the diamond D "; }
    let value = hundredths(t.p);
    let low = num(name, t.d, "p_min");
    let high = num(name, t.d, col);
    if value < low || value > high {
        let text = "P " + t.p + " is not offered for " + of + t.d;
        text += ": " + two(low) + " to " + two(high) + " in 0.01 steps";
        refused(code, text, page);
    }
    value
}
fn whole(code, t, name, letter, given, page) {      // L or ML, in 1 mm steps
    let col = letter.to_lower();
    let low = num(name, t.d, col + "_min");
    let high = num(name, t.d, col + "_max");
    let value = hundredths(given);
    if value != 100 * (value / 100) || value < low || value > high {
        let text = letter + " " + given + " is not offered for D " + t.d;
        text += ": " + (low / 100).to_string() + " to " + (high / 100).to_string() + " in 1 mm steps";
        refused(code, text, page);
    }
    value
}
fn straight(code, t, name, page) {      // B, in 0.1 mm steps
    let col = "b_max";
    let of = "D ";
    if name == "free" && t.shape == "D" { col = "b_max_diamond"; of = "the diamond D "; }
    let value = hundredths(t.b);
    let low = num(name, t.d, "b_min");
    let high = num(name, t.d, col);
    if value != 10 * (value / 10) || value < low || value > high {
        let text = "B " + t.b + " is not offered for " + of + t.d;
        text += ": " + tenths(low) + " to " + tenths(high) + " in 0.1 steps";
        refused(code, text, page);
    }
    value
}
fn wrench_flats(code, t, p, b) {        // SC in hundredths, 0 without an alteration
    if t.alt == "" { return 0; }
    if t.alt == "LAC" { not_modeled(code, "the LAC wrench hole is not modeled: its diameter Q is not printed"); }
    if t.alt == "NNC" { not_modeled(code, "the NNC relief is not modeled: its size is not printed"); }
    let size = "";
    if t.alt.starts_with("SC") { size = t.alt.sub_string(2); }
    if size == "" || !digits(size) || size.len() > 2 {
        refused(code, "alteration " + t.alt + " is not printed; printed: SC with its width, LAC, NNC", "1549");
    }
    if t.shape == "D" { refused(code, "SC is not available for the diamond shape", "1549"); }
    let least = (p - limit("flat_less_most") + 99) / 100;
    if parse_int(t.d) > least { least = parse_int(t.d); }
    let most = (p - limit("flat_less_least")) / 100;
    if least > most {
        refused(code, "SC is not offered for D " + t.d + " and P " + two(p) + ": no whole width is at least D and at most P-1", "1549");
    }
    let width = parse_int(size);
    if width < least || width > most {
        let text = "SC " + width.to_string() + " is not offered for D " + t.d;
        text += " and P " + two(p) + ": " + least.to_string() + " to " + most.to_string() + " in 1 mm steps";
        refused(code, text, "1549");
    }
    if b <= limit("flat_over_b") { not_modeled(code, "SC is modeled for B over 11 only: for B 11 or less the page does not say how far the flats run"); }
    100 * width
}
fn numbered(t, name, p, l, b, ml, sc) { // the part number as the page writes it
    let text = t.typ + t.shape + t.d + "-";
    if name == "selectable" { text += short(p); }
    if name == "configurable" { text += two(p); }
    if name == "free" || name == "free_ml" { text += "P" + two(p) + "-L" + (l / 100).to_string() + "-B" + tenths(b); }
    if name == "free_ml" { text += "-ML" + (ml / 100).to_string(); }
    if sc > 0 { text += "-SC" + (sc / 100).to_string(); }
    text
}
fn row_name(shape, sc, d) {
    let row = "round-";
    if shape == "D" { row = "diamond-"; }
    if sc > 0 { row += "SC-"; }
    row + "M" + d
}
fn resolve(fields) {
    let t = read_texts(fields);
    let given = given_code(t);
    let name = table("types", t.typ, "kind").to_string();
    if t.shape == "BB" {
        if table("types", t.typ, "selectable").to_string() != "yes" {
            refused(given, "the P selectable shape BB is printed for JPN, SJPN and CJPN only, not " + t.typ, "1548");
        }
        name = "selectable";
    }
    if t.shape == "D" && table("types", t.typ, "diamond").to_string() != "yes" {
        refused(given, "the diamond shape is not available for " + t.typ + ": the page prints a dash", "1549");
    }
    formed(given, t, name);
    let page = "1548";
    if name == "free_ml" { page = "1549"; }
    let listed = table("series", name, "items").to_string();
    if !listed_in(listed.split(", "), t.d) {
        refused(given, "D " + t.d + " is not listed for " + t.typ + t.shape + "; listed: " + listed, page);
    }
    let p = 0;
    let l = 0;
    let b = 0;
    let ml = 0;
    if name == "selectable" { p = picked(given, t); } else { p = ranged(given, t, name, page); }
    if t.l == "" {
        l = num(name, t.d, "l");
        b = num(name, t.d, "b");
    } else {
        l = whole(given, t, name, "L", t.l, page);
        b = straight(given, t, name, page);
    }
    if t.ml == "" { ml = num(name, t.d, "ml"); } else { ml = whole(given, t, name, "ML", t.ml, page); }
    let sc = wrench_flats(given, t, p, b);

    // "When L < pitch x 2, the incomplete threaded portion (pitch x 2) is included in ML."
    let runout = limit("incomplete") / 100 * num("threads", "M" + t.d, "pitch");
    let full = ml;
    if l < runout { full = ml - runout; }
    let number = numbered(t, name, p, l, b, ml, sc);
    let land = 100;
    if t.shape == "D" { land = num(name, t.d, "w"); }
    let across = p - 100;
    let alt_code = "NONE";
    if sc > 0 { across = sc; alt_code = "SC" + (sc / 100).to_string(); }
    let desc = "MISUMI " + number + " locating pin, 2019 US catalog p." + page + ". D, P, L, B, ML and m are drawn at their nominal values.";
    desc += " The relief at the shoulder, the end chamfer, the center holes, the identification groove and the incomplete thread are not drawn.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: t.typ, shape_code: t.shape, d_code: t.d, alt_code: alt_code, shank_d: parse_int(t.d) * 1.0,
        head_d: p / 100.0, stud_l: ml / 100.0, grip_l: l / 100.0, head_b: b / 100.0, nose_l: num(name, t.d, "nose") / 100.0,
        thread_l: full / 100.0, land_w: land / 100.0, flat_w: across / 100.0 };
    let props = #{ part_number: number, material: table("types", t.typ, "material"), surface: table("types", t.typ, "surface"), description: desc };
    #{ configuration: row_name(t.shape, sc, t.d), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let kind = table("types", parameters.part_type, "kind").to_string();
    let p = (100.0 * parameters.head_d + 0.5).to_int();
    let out = #{ part_type: parameters.part_type, shape_code: parameters.shape_code, d_code: parameters.d_code, p_code: two(p) };
    if parameters.shape_code == "BB" { out.p_code = short(p); }
    if kind != "configurable" {
        out.l_code = ((parameters.grip_l + 0.5).to_int()).to_string();
        out.b_code = tenths((100.0 * parameters.head_b + 0.5).to_int());
    }
    if kind == "free_ml" { out.ml_code = ((parameters.stud_l + 0.5).to_int()).to_string(); }
    if parameters.alt_code != "NONE" { out.alt = parameters.alt_code; }
    out
}
