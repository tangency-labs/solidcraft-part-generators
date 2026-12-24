// MISUMI shouldered locating pins with a selectable tip: 2019 US catalog pp.1650 and 1651.
// P is compared in tenths of a millimeter. The checker gives the same words (src/catalogue.py).
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn zeros(text) {
    for c in text.split("") { if c != "" && c != "0" { return false; } }
    true
}
fn plain(text) {                        // a whole number without a leading zero
    digits(text) && text.len() <= 3 && (text == "0" || !text.starts_with("0"))
}
fn tenths(text) {                       // tenths of 7, 7.5 or 7.50, else -1
    let parts = text.split(".");
    if parts.len() > 2 || !plain(parts[0]) { return -1; }
    let value = 10 * parse_int(parts[0]);
    if parts.len() == 1 { return value; }
    let tail = parts[1];
    if !digits(tail) { return -1; }
    if tail.len() > 1 && !zeros(tail.sub_string(1)) { return -1; }
    value + parse_int(tail.sub_string(0, 1))
}
fn whole(text, low, high) {             // the whole number the text writes if it lies in the range, else -1
    let value = tenths(text);
    let full = value / 10;
    if value < 0 || value != 10 * full || full < low || full > high { return -1; }
    full
}
fn one(value) {
    let full = value / 10;
    let rest = value - 10 * full;
    full.to_string() + "." + rest.to_string()
}
fn short(value) {
    let full = value / 10;
    if value == 10 * full { return full.to_string(); }
    one(value)
}
fn cell(tbl, row, col) {                // a table value; a missing one is named
    let value = table(tbl, row, col);
    if value == () {
        let place = tbl + "/" + row;
        place += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + place);
    }
    value
}
fn list(key) { cell("lists", key, "items").to_string() }
fn limit(key) { cell("limits", key, "value") }
fn size_of(t, col) { cell("sizes", t.size, col) }
fn listed_in(text, item) {
    for value in text.split(", ") { if value == item { return true; } }
    false
}
fn not_a_code() {
    let text = "not a MISUMI shouldered locating pin ordering code; write it as SLANAA6-P6.8-B14-L8-A30-E2, SLATAB8-P7.5-B15-A60 or ";
    refuse("invalid", text + "R-SANAB10-P4.5-B10-L5-A60-KD (2019 US catalog pp.1650-1651)");
}
fn spelled(t, l, e) {
    let text = t.typ + t.tip + t.d + "-P" + t.p + "-B" + t.b;
    if l != "" { text += "-L" + l; }
    text += "-A" + t.a;
    if e != "" { text += "-E" + e; }
    if t.alt != "" { text += "-" + t.alt; }
    text
}
fn refused(t, why) {
    let code = spelled(t, t.l, t.e);
    refuse("invalid", code + ": " + why + " (2019 US catalog p." + t.page + ")");
}
fn text_or(value) {
    if value == () { return ""; }
    value.to_string().to_upper()
}
fn shaped(text, allowed) {
    for c in text.split("") { if c != "" && !(allowed.contains(c)) { return false; } }
    true
}
fn read_texts(fields) {                 // the fields of the code, checked for their characters
    if fields.joined != () { not_a_code(); }
    let t = #{};
    t.typ = fields.part_type.to_string();
    t.tip = text_or(fields.tip_code);
    t.d = text_or(fields.d_code);
    t.p = text_or(fields.p_code);
    t.b = text_or(fields.b_code);
    t.l = text_or(fields.l_code);
    t.a = text_or(fields.a_code);
    t.e = text_or(fields.e_code);
    t.alt = text_or(fields.alt);
    if !shaped(t.d, "0123456789T") { not_a_code(); }
    if !shaped(t.p + t.b + t.l + t.a + t.e, "0123456789.") { not_a_code(); }
    if !shaped(t.alt, "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-") { not_a_code(); }
    t.kind = cell("types", t.typ, "kind").to_string();
    t.threaded = t.kind == "threaded";
    t.diamond = cell("types", t.typ, "shape").to_string() == "diamond";
    t.dicoat = cell("types", t.typ, "dicoat").to_int() == 1;
    t.page = "1651";
    if t.threaded { t.page = "1650"; }
    t.size = t.kind + "-" + t.d;
    let listed = list(t.kind);
    if !listed_in(listed, t.d) { refused(t, "D " + t.d + " is not listed; listed: " + listed); }
    t
}
fn pin(t) {
    let low = size_of(t, "p_min");
    let high = size_of(t, "p_max");
    let value = tenths(t.p);
    if value < low || value > high {
        let why = "P " + t.p + " is not offered for D " + t.d + ": ";
        why += one(low) + " to " + one(high) + " in 0.1 mm steps";
        refused(t, why);
    }
    value
}
fn length_b(t, p) {
    let key = "b_min";
    let of = "";
    if t.dicoat && !t.threaded { key = "b_min_dicoat_flat"; of = " for the Dicoat treated set screw types"; }
    let low = limit(key).to_int();
    let high = limit("b_max").to_int();
    let value = whole(t.b, low, high);
    if value < 0 {
        let why = "B " + t.b + " is not offered" + of + ": ";
        why += low.to_string() + " to " + high.to_string() + " in 1 mm steps";
        refused(t, why);
    }
    let most = limit("b_per_p").to_int() * p;
    if 10 * value > most { refused(t, "B " + value.to_string() + " is more than P x 4 = " + short(most)); }
    value
}
fn fixed_l(t) {
    let value = size_of(t, "lengths").to_string();
    if t.l != "" {
        let near = spelled(t, "", t.e);
        refused(t, "L is " + value + " for D " + t.d + " and is not part of the code; write " + near);
    }
    parse_int(value)
}
fn length_l(t) {
    if !t.threaded { return fixed_l(t); }
    let listed = size_of(t, "lengths").to_string();
    let open_to = listed;
    if t.diamond || t.dicoat { open_to = size_of(t, "lengths_open").to_string(); }
    if t.l == "" { refused(t, "L is missing; listed for D " + t.d + ": " + open_to); }
    let value = whole(t.l, 1, 99);
    let text = value.to_string();
    if listed_in(open_to, text) { return value; }
    if listed_in(listed, text) {
        let why = "L " + text + " is printed in ( ) for D " + t.d + ", so it is not for the diamond shape or Dicoat treatment; listed: ";
        refused(t, why + open_to);
    }
    refused(t, "L " + t.l + " is not listed for D " + t.d + "; listed: " + open_to);
}
fn angle(t) {
    let listed = list("angles");
    let of = "";
    if t.tip == "B" { listed = list("angles_b"); of = " for tip shape B"; }
    let value = whole(t.a, 1, 180);
    if !listed_in(listed, value.to_string()) { refused(t, "A " + t.a + " is not offered" + of + "; listed: " + listed); }
    value
}
fn length_e(t, p, a) {
    if t.tip == "B" {
        if t.e != "" { refused(t, "tip shape B has no E; write " + spelled(t, t.l, "")); }
        return 0;
    }
    let low = limit("e_min").to_int();
    let high = limit("e_max").to_int();
    let range = low.to_string() + " to " + high.to_string() + " in 1 mm steps";
    if t.e == "" { refused(t, "tip shape A needs E, " + range); }
    let value = whole(t.e, low, high);
    if value < 0 { refused(t, "E " + t.e + " is not offered: " + range); }
    let key = "tip_min";
    if t.dicoat { key = "tip_min_dicoat"; }
    let angle = a.to_string();
    let slope = cell("angles", angle, "tan_limit").to_float();
    let end = p / 10.0 - 2.0 * value * slope;
    let least = limit(key);
    if end < least.to_float() - 0.000001 { refused(t, "the flat end P - 2E tan(A/2) would be less than " + least.to_string()); }
    value
}
fn flats(t, p) {                        // KC, KD and SC
    if t.alt == "KC" {
        if !t.diamond { refused(t, "KC is for the diamond shape only"); }
        return;
    }
    if t.diamond { refused(t, t.alt + " is for the round shape only"); }
    let h = size_of(t, "h").to_int();
    if t.alt == "KD" && 10 * h - p < 10 * limit("kd_gap").to_int() { refused(t, "KD needs H - P of 2 or more; H is " + h.to_string()); }
}
fn smaller_thread(t, m, value) {
    let part = limit("mc_part").to_int();
    let offered = "";
    let found = false;
    for text in list("mc").split(", ") {
        let size = parse_int(text);
        if m > part * size || size >= m { continue; }
        if offered != "" { offered += ", "; }
        offered += "MC" + text;
        if size == value { found = true; }
    }
    if found { return; }
    let name = "MC" + value.to_string();
    if value < limit("mc_min").to_int() || m > part * value || value >= m {
        let why = name + " is not offered for D " + t.d + ", the page prints D/3 to below D, 3 or more; drawn: ";
        refused(t, why + offered);
    }
    let why = name + " is not modeled: the page prints no list, and M" + value.to_string() + " is no first or second choice coarse thread; ";
    why += "drawn for D " + t.d + ": " + offered;
    refused(t, why);
}
fn longer_thread(t, m, value) {
    if t.dicoat { refused(t, "FC is not for Dicoat treatment"); }
    let most = size_of(t, "fc_max").to_int();
    if value < m || value > most {
        let range = m.to_string() + " to " + most.to_string() + " in 1 mm steps";
        refused(t, "FC" + value.to_string() + " is not offered for D " + t.d + ": " + range);
    }
}
fn numbered(t) {                        // the number behind MC or FC, or refused
    let head = "";
    let value = -1;
    if t.alt.len() > 2 {
        head = t.alt.sub_string(0, 2);
        let tail = t.alt.sub_string(2);
        if digits(tail) { value = whole(tail, 1, 99); }
    }
    if value < 0 || (head != "MC" && head != "FC") {
        refused(t, "alteration " + t.alt + " is not printed; this generator takes KC, KD, SC, MC and FC");
    }
    if !t.threaded { refused(t, head + " is for the threaded types only"); }
    value
}
fn alteration(t, p, out) {              // sets the thread and the wrench flats in `out`
    if t.alt == "" { return out; }
    if t.alt.contains("-") { refused(t, "this generator takes one alteration at a time: KC, KD, SC, MC or FC"); }
    if t.alt == "KC" || t.alt == "KD" || t.alt == "SC" { flats(t, p); return out; }
    if t.alt == "MK" { refused(t, "MK is not modeled: the page does not print where the four grooves lie"); }
    if t.alt == "RTC1" || t.alt == "RTC2" || t.alt == "RTC3" {
        refused(t, "RTC is not modeled: the page does not print the length of the 0.1 mm step behind the radius");
    }
    let value = numbered(t);
    let m = size_of(t, "m").to_int();
    if t.alt.starts_with("MC") {
        smaller_thread(t, m, value);
        out.mode = 2;
        out.mc_d = value * 1.0;
        out.mc_size = "M" + value.to_string();
        return out;
    }
    longer_thread(t, m, value);
    out.l1 = value * 1.0;
    out
}
fn flat_mode(t) {                       // 0 none, 1 toward -Y, 2 toward +Z, 3 two wrench flats
    if t.alt == "KC" { return 2; }
    if t.alt == "SC" { return 3; }
    if t.diamond || t.alt == "KD" { return 1; }
    0
}
fn land(t, p) {                         // W for this P
    if !t.diamond { return 1.0; }
    let tops = size_of(t, "land_p").to_string().split("|");
    let widths = size_of(t, "land_w").to_string().split("|");
    let at = 0;
    for top in tops { if p > parse_int(top) { at += 1; } }
    parse_int(widths[at]) * 1.0
}
fn number_of(t, p, b, l, a, e) {        // the part number as the page writes it
    let text = t.typ + t.tip + t.d + "-P" + one(p) + "-B" + b.to_string();
    if t.threaded { text += "-L" + l.to_string(); }
    text += "-A" + a.to_string();
    if e > 0 { text += "-E" + e.to_string(); }
    if t.alt != "" { text += "-" + t.alt; }
    text
}
fn described(t, number) {
    let desc = "MISUMI " + number + " shouldered locating pin, 2019 US catalog p." + t.page + ". Sizes are drawn at their nominal values.";
    desc += " The relief at the flange is drawn inside its printed reference values. The center holes, the chamfer at the mounting end";
    if t.threaded && !t.dicoat { desc += ", the undercut behind the thread"; }
    desc += " and the relief under the flange are not drawn.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn flag(on) {
    if on { return 1; }
    0
}
fn resolve(fields) {
    let t = read_texts(fields);
    let p = pin(t);
    let b = length_b(t, p);
    let l = length_l(t);
    let a = angle(t);
    let e = length_e(t, p, a);
    let out = #{ mode: flag(t.threaded), mc_d: 5.0, mc_size: "M5", l1: size_of(t, "l1").to_float() };
    out = alteration(t, p, out);
    let number = number_of(t, p, b, l, a, e);
    let taper = e * 1.0;
    if t.tip == "B" { taper = 0.1; }
    let alt_code = t.alt;
    if alt_code == "" { alt_code = "NONE"; }
    let angle = a.to_string();
    let slope = cell("angles", angle, "tan_half").to_float();
    let params = #{ part_type: t.typ, tip_code: t.tip, d_code: t.d, alt_code: alt_code, pin_d: p / 10.0, pin_b: b * 1.0, shank_l: l * 1.0,
        tip_a: a, taper_e: taper, tip_tan: slope, l1: out.l1, land_w: land(t, p), wrench_h1: size_of(t, "h1").to_float(),
        mc_d: out.mc_d, mc_size: out.mc_size, thread_mode: out.mode, tip_round: flag(t.tip == "B"), diamond: flag(t.diamond),
        flat_mode: flat_mode(t) };
    let props = #{ part_number: number, material: cell("types", t.typ, "material"), surface: cell("types", t.typ, "surface"),
        description: described(t, number) };
    #{ configuration: t.size, parameters: params, properties: props }
}

fn rounded(value) { (value + 0.5).to_int() }
fn fields(configuration, parameters) {
    let p = rounded(10.0 * parameters.pin_d);
    let out = #{ part_type: parameters.part_type, tip_code: parameters.tip_code, d_code: parameters.d_code, p_code: one(p) };
    out.b_code = rounded(parameters.pin_b).to_string();
    if configuration.starts_with("threaded") { out.l_code = rounded(parameters.shank_l).to_string(); }
    out.a_code = rounded(parameters.tip_a).to_string();
    if parameters.tip_code == "A" { out.e_code = rounded(parameters.taper_e).to_string(); }
    if parameters.alt_code != "NONE" { out.alt = parameters.alt_code; }
    out
}
