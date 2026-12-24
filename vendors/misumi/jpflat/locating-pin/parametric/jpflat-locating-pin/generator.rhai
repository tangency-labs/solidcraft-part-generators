// MISUMI flat head locating pins, press fit: 2019 US catalog pp.1586 and 1587.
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
fn letters(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(c)) { return false; } }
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
fn tenths(value) {                      // one decimal, as the page writes B: 5.0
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
fn joined_by_comma(list) {
    let text = "";
    for entry in list {
        if text != "" { text += ", "; }
        text += entry;
    }
    text
}
fn refused(code, why, page) { refuse("invalid", code + ": " + why + " (2019 US catalog p." + page + ")"); }
fn not_a_code() {
    let text = "not a MISUMI flat head locating pin ordering code; write it as JPDA8-12, SJPDPC10-14.01 or CFPDC12-P15.97-L12-B3.5 ";
    refuse("invalid", text + "(2019 US catalog pp.1586-1587)");
}
fn text_or(value) {
    if value == () { return ""; }
    value.to_string().to_upper()
}
fn read_texts(fields) {                 // the fields of the code, checked for their characters
    if fields.joined != () { not_a_code(); }
    let out = #{};
    out.typ = fields.part_type.to_string();
    out.tol = fields.tol_code.to_string();
    out.d = text_or(fields.d_code);
    out.p = text_or(fields.p_code);
    out.l = text_or(fields.l_code);
    out.b = text_or(fields.b_code);
    out.alt = text_or(fields.alt);
    out.alt2 = text_or(fields.alt2);
    if !digits(out.d) || out.d.len() > 2 { not_a_code(); }
    let p = out.p;
    if out.l == "" && p.starts_with("P") { p = p.sub_string(1); }
    if !numeral(p) { not_a_code(); }
    if out.l != "" && !(numeral(out.l) && numeral(out.b)) { not_a_code(); }
    if out.alt != "" && !letters(out.alt) { not_a_code(); }
    if out.alt2 != "" && !letters(out.alt2) { not_a_code(); }
    if out.alt == "" && out.alt2 != "" { out.alt = out.alt2; out.alt2 = ""; }
    out
}
fn given_code(t) {                      // the code as it was typed
    let text = t.typ + t.tol + t.d;
    if t.l == "" { text += "-" + t.p; } else { text += "-P" + t.p + "-L" + t.l + "-B" + t.b; }
    if t.alt != "" { text += "-" + t.alt; }
    if t.alt2 != "" { text += "-" + t.alt2; }
    text
}
fn form_of(code, t) {                   // the printed table the code asks for
    let form = table("fits", t.tol, "form").to_string();
    if table("types", t.typ, "kind").to_string() == "free" {
        if form == "selectable" {
            let text = "DA and DPA, with P from the list, are printed for the JP types only, not " + t.typ;
            refused(code, text + "; " + t.typ + " takes DC and DPC", "1586");
        }
        if t.l == "" { refused(code, t.typ + " needs P, L and B, as in CFPDC12-P15.97-L12-B3.5", "1587"); }
        return "free";
    }
    let start = t.typ + t.tol + t.d + "-";
    if t.l != "" { refused(code, "L and B are fixed by D for " + t.typ + "; write it as " + start + t.p, "1586"); }
    if t.p.starts_with("P") {
        let bare = t.p.sub_string(1);
        refused(code, "P is written without its letter for " + t.typ + "; write it as " + start + bare, "1586");
    }
    form
}
fn picked(code, t) {                    // P from the list
    let value = hundredths(t.p);
    let list = table("selectable", t.d, "p").to_string().split("|");
    if value < 0 || !listed_in(list, short(value)) {
        let text = "P " + t.p + " is not listed for " + t.typ + t.tol;
        text += t.d + "; listed: " + joined_by_comma(list);
        refused(code, text, "1586");
    }
    value
}
fn ranged(code, t, name, page) {        // P in 0.01 steps
    let value = hundredths(t.p);
    let low = num(name, t.d, "p_min");
    let high = num(name, t.d, "p_max");
    if value < low || value > high {
        let text = "P " + t.p + " is not offered for D " + t.d;
        text += ": " + two(low) + " to " + two(high) + " in 0.01 steps";
        refused(code, text, page);
    }
    value
}
fn length_of(code, t) {                 // L in 1 mm steps
    let value = hundredths(t.l);
    let low = num("free", t.d, "l_min");
    let high = num("free", t.d, "l_max");
    if value != 100 * (value / 100) || value < low || value > high {
        let text = "L " + t.l + " is not offered for D " + t.d;
        text += ": " + (low / 100).to_string() + " to " + (high / 100).to_string() + " in 1 mm steps";
        refused(code, text, "1587");
    }
    value
}
fn head_length(code, t) {               // B in 0.1 mm steps
    let value = hundredths(t.b);
    let low = num("free", t.d, "b_min");
    let high = num("free", t.d, "b_max");
    if value != 10 * (value / 10) || value < low || value > high {
        let text = "B " + t.b + " is not offered for D " + t.d;
        text += ": " + tenths(low) + " to " + tenths(high) + " in 0.1 steps";
        refused(code, text, "1587");
    }
    value
}
fn alteration(code, t, p, b) {
    if t.alt == "" { return; }
    if t.alt2 != "" { refused(code, "only one alteration is made on a pin; the page shows no code with two", "1587"); }
    if !listed_in(["MH", "RC", "CN"], t.alt) { refused(code, "alteration " + t.alt + " is not printed; printed: MH, RC, CN", "1587"); }
    if t.alt == "MH" {
        let listed = table("series", "taps", "items").to_string();
        if !listed_in(listed.split(", "), t.d) { refused(code, "MH is printed for D " + listed + " only", "1587"); }
        let need = num("taps", t.d, "depth") + limit("mh_wall");
        if b < need { refused(code, "MH needs B " + short(need) + " or more for D " + t.d, "1587"); }
    }
    let gap = limit("rc_gap");
    if t.alt == "RC" && p - 100 * parse_int(t.d) < gap { refused(code, "RC needs P-D " + short(gap) + " or more", "1587"); }
    let least = limit("cn_d");
    if t.alt == "CN" && 100 * parse_int(t.d) < least { refused(code, "CN is printed for D " + short(least) + " or more", "1587"); }
}
fn numbered(t, name, p, l, b) {         // the part number as the page writes it
    let text = t.typ + t.tol + t.d + "-";
    if name == "selectable" { text += short(p); }
    if name == "configurable" { text += two(p); }
    if name == "free" { text += "P" + two(p) + "-L" + (l / 100).to_string() + "-B" + tenths(b); }
    if t.alt != "" { text += "-" + t.alt; }
    text
}
fn diameter_offered(given, t, name, listed, page) {
    let part = t.typ + t.tol;
    if !listed_in(listed.split(", "), t.d) {
        let said = "D " + t.d + " is not listed for " + part;
        refused(given, said + "; listed: " + listed, page);
    }
    if name != "selectable" { return; }
    let missing = table("types", t.typ, "no_d").to_string();
    if !listed_in(missing.split("|"), t.d) { return; }
    let said = "D " + t.d + " is not available for " + part;
    refused(given, said + ": the page prints a dash", "1587");
}
fn resolve(fields) {
    let t = read_texts(fields);
    let given = given_code(t);
    let name = form_of(given, t);
    let page = "1586";
    if name == "free" { page = "1587"; }
    let listed = table("series", name, "items").to_string();
    diameter_offered(given, t, name, listed, page);
    let p = 0;
    let l = 0;
    let b = 0;
    if name == "selectable" { p = picked(given, t); } else { p = ranged(given, t, name, page); }
    if name == "free" {
        l = length_of(given, t);
        b = head_length(given, t);
    } else {
        l = num(name, t.d, "l");
        b = num(name, t.d, "b");
    }
    alteration(given, t, p, b);

    let number = numbered(t, name, p, l, b);
    let c = num(name, t.d, "c");
    let head_c = c;
    if t.alt == "CN" { head_c = limit("cn_most"); }
    let row = "plain";
    let pilot = 30;                     // smaller than every pin; no hole is drawn without MH
    let depth = 100;
    if t.alt == "RC" { row = "RC"; }
    if t.alt == "MH" {
        let m = table("taps", t.d, "m").to_string();
        row = "MH-" + m;
        pilot = num("pilots", m, "pilot");
        depth = num("taps", t.d, "depth");
    }
    let alt_code = t.alt;
    if alt_code == "" { alt_code = "NONE"; }
    let fit = table("fits", t.tol, "fit").to_string();
    let desc = "MISUMI " + number + " locating pin, D tolerance " + fit + ", 2019 US catalog p." + page + ". D, P, L, B and C are drawn at their nominal values.";
    desc += " The relief at the shoulder, the insertion guide of the p6 pins, the center holes and the identification groove are not drawn.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: t.typ, tol_code: t.tol, d_code: t.d, alt_code: alt_code, shank_d: parse_int(t.d) * 1.0, head_d: p / 100.0,
        shank_l: l / 100.0, head_b: b / 100.0, shank_c: c / 100.0, head_c: head_c / 100.0, pilot_d: pilot / 100.0, tap_depth: depth / 100.0 };
    let props = #{ part_number: number, material: table("types", t.typ, "material"), surface: table("types", t.typ, "surface"), description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let p = (100.0 * parameters.head_d + 0.5).to_int();
    let out = #{ part_type: parameters.part_type, tol_code: parameters.tol_code, d_code: parameters.d_code, p_code: two(p) };
    if table("fits", parameters.tol_code, "form").to_string() == "selectable" { out.p_code = short(p); }
    if table("types", parameters.part_type, "kind").to_string() == "free" {
        out.l_code = ((parameters.shank_l + 0.5).to_int()).to_string();
        out.b_code = tenths((100.0 * parameters.head_b + 0.5).to_int());
    }
    if parameters.alt_code != "NONE" { out.alt = parameters.alt_code; }
    out
}
