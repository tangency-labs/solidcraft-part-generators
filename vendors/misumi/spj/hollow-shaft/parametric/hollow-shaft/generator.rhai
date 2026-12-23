// MISUMI hollow linear shafts (SPJ, SPJT, SPTR and their S, P and R types): MISUMI 2019 US catalog pp.276 and 277.
fn cell(tbl, row, col) {                 // a table cell as text, "" when empty
    let value = table(tbl, row, col);
    if value == () { return ""; }
    let text = value.to_string();
    if text.ends_with(".0") { text = text.sub_string(0, text.len() - 2); }
    text
}
fn tnum(tbl, row, col) {
    let text = cell(tbl, row, col);
    if text == "" {
        let name = tbl;
        name += "/" + row;
        name += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    parse_float(text)
}
fn joined(items, lead) {                 // "a|b" as "<lead>a, <lead>b"
    let text = "";
    for item in items.split("|") {
        if text != "" { text += ", "; }
        text += lead + item;
    }
    text
}
fn listed(items, wanted) {
    let found = false;
    for item in items.split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn whole(text) {
    if !digits(text) { return false; }
    !(text.len() > 1 && text.starts_with("0"))
}
fn tenths_ok(text) {
    let parts = text.split(".");
    if parts.len() > 2 || !whole(parts[0]) { return false; }
    if parts.len() == 1 { return true; }
    digits(parts[1]) && parts[1].len() == 1
}
fn family(typ, suffix) {                 // the type of another shape in the same material and surface
    let parts = typ.split("SP");
    parts[0] + suffix
}
fn page() { "(2019 US catalog p.276)" }
fn alt_page() { "(2019 US catalog p.277)" }
fn is_yes(typ, col) { cell("types", typ, col) == "1" }
fn size_problem(name, typ, size) {
    let ds = cell("lists", "D", "items");
    if !listed(ds, size) {
        let text = name + ": D " + size + " is not listed ";
        text += page() + "; listed: ";
        return text + joined(ds, "");
    }
    if is_yes(typ, "stainless") && cell("sizes", size, "d_ss") == "" {
        let text = name + ": " + typ + " is offered only in the sizes marked * ";
        text += page() + ": D ";
        return text + joined(cell("lists", "starred", "items"), "");
    }
    if is_yes(typ, "black_chrome") && parse_float(size) > tnum("rules", "black_chrome_d_max", "value") {
        let text = name + ": " + typ + " is offered only for D 30 or less ";
        return text + page();
    }
    ""
}
fn unmodeled(token) {
    for letters in ["WVC", "WSC", "VC", "RH", "LH"] {
        if token.starts_with(letters) { return letters; }
    }
    ""
}
fn token_problem(name, token, seen) {
    let letters = unmodeled(token);
    if letters != "" {
        let text = name + ": the alteration " + letters + " is printed but not modeled ";
        return text + alt_page();
    }
    if token != "DKC" && token != "LKC" {
        let text = name + ": " + token + " is not an alteration that is read here; read: DKC, LKC, after M and SC ";
        return text + alt_page();
    }
    if seen.contains(token) { return name + ": " + token + " is written twice"; }
    ""
}
fn alteration_problem(name, typ, alts) {
    if alts == "" { return ""; }
    let seen = [];
    for token in alts.split("-") {
        let wrong = token_problem(name, token, seen);
        if wrong != "" { return wrong; }
        seen.push(token);
    }
    let barred = is_yes(typ, "stainless") || is_yes(typ, "black_chrome");
    if barred && seen.contains("DKC") {
        let text = name + ": DKC is not applicable to stainless steel and low temperature black chrome plated shafts ";
        return text + alt_page();
    }
    ""
}
fn has_alt(alts, wanted) {
    let found = false;
    for token in alts.split("-") {
        if token == wanted { found = true; }
    }
    found
}
fn length_problem(name, typ, size, length, alts) {
    let fine = has_alt(alts, "LKC");
    let written_ok = if fine { tenths_ok(length) } else { whole(length) };
    if !written_ok {
        let step = if fine { "0.1" } else { "1" };
        let text = name + ": L " + length + " is not a length in ";
        text += step + " mm steps ";
        text += page() + "; 0.1 mm steps need -LKC";
        return text;
    }
    let value = parse_float(length);
    let column = if is_yes(typ, "stainless") { "l_max_ss" } else { "l_max" };
    if value < tnum("sizes", size, "l_min") || value > tnum("sizes", size, column) {
        let text = name + ": L " + length + " mm is outside the printed range ";
        text += cell("sizes", size, "l_min") + " to ";
        text += cell("sizes", size, column) + " mm for D ";
        text += size + " in " + typ;
        return text + " " + page();
    }
    if is_yes(typ, "black_chrome") && value > tnum("rules", "black_chrome_l_max", "value") {
        let text = name + ": " + typ + " is offered only for L 500 or less ";
        return text + page();
    }
    ""
}
fn plain_thread_problem(name, typ, tap) {
    if tap == "" { return ""; }
    let text = name + ": " + typ + " has no tapped end; the one end tapped type is ";
    text += family(typ, "SPJT");
    text + " " + page()
}
fn thread_problem(name, typ, size, length, tap) {
    if cell("types", typ, "shape") == "plain" { return plain_thread_problem(name, typ, tap); }
    let column = if is_yes(typ, "stainless") { "m_ss" } else { "m" };
    let items = cell("sizes", size, column);
    let printed = joined(items, "M");
    if tap == "" {
        let text = name + ": " + typ + " needs a thread; printed for D ";
        text += size + ": " + printed;
        return text + " " + page();
    }
    if !listed(items, tap) {
        let text = name + ": M" + tap + " is not printed for D ";
        text += size + " in " + typ;
        text += "; printed: " + printed;
        return text + " " + page();
    }
    if tap.starts_with("T") {
        let text = name + ": M" + tap + " is a tapered pipe tap, and the page prints no depth for it, so it is not made ";
        return text + page();
    }
    let deep = tnum("rules", "tap_factor", "value").to_int() * parse_int(tap);
    if deep.to_float() > parse_float(length) {
        let text = name + ": the tap is M x 2 = " + deep.to_string();
        text += " mm deep, longer than L " + length;
        return text + " mm " + page();
    }
    ""
}
fn flats_problem(name, typ, size, length, tap, sc) {
    if cell("types", typ, "shape") != "flats" {
        if sc == "" { return ""; }
        let text = name + ": wrench flats (SC) belong to " + family(typ, "SPTR");
        text += ", not to " + typ;
        return text + " " + page();
    }
    if sc == "" {
        let text = name + ": " + typ + " needs the position of the flats, -SC<n> ";
        return text + page();
    }
    if !whole(sc) { return name + ": SC is a whole number of millimeters " + page(); }
    let l1 = cell("sizes", size, "l1");
    if parse_float(sc) + parse_float(l1) > parse_float(length) {
        let text = name + ": SC + l1 = " + sc + " + " + l1;
        text += " mm is longer than L " + length;
        return text + " mm " + page();
    }
    let least = tnum("rules", "tap_factor", "value").to_int() * parse_int(tap);
    let near = parse_float(size) <= tnum("rules", "sc_thread_d_max", "value");
    if near && parse_float(sc) < least.to_float() {
        let text = name + ": for D 25 or less SC is at least M x 2 = " + least.to_string();
        return text + " mm " + page();
    }
    ""
}
fn written(typ, size, length, tap, sc, alts) {
    let text = typ + size;
    text += "-" + length;
    if tap != "" { text += "-M" + tap; }
    if sc != "" { text += "-SC" + sc; }
    if alts != "" { text += "-" + alts; }
    text
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, size, length, tap, sc, alts) {
    let name = written(typ, size, length, tap, sc, alts);
    let wrong = size_problem(name, typ, size);
    if wrong != "" { return wrong; }
    wrong = alteration_problem(name, typ, alts);
    if wrong != "" { return wrong; }
    wrong = length_problem(name, typ, size, length, alts);
    if wrong != "" { return wrong; }
    wrong = thread_problem(name, typ, size, length, tap);
    if wrong != "" { return wrong; }
    flats_problem(name, typ, size, length, tap, sc)
}
fn text_field(value) {
    if value == () { return ""; }
    value.to_string().to_upper()
}
fn plain_text(value) {                   // 350.0 as 350, 350.5 as it is
    let text = value.to_string();
    if text.ends_with(".0") { text = text.sub_string(0, text.len() - 2); }
    text
}
fn ordered(alts) {
    let text = "";
    for wanted in ["DKC", "LKC"] {
        if !has_alt(alts, wanted) { continue; }
        if text != "" { text += "-"; }
        text += wanted;
    }
    text
}
// 0 for no tap, the tap size for a tap on its own drill, size x 10 + 1 when the drill is no larger than the bore.
fn tap_choice(tap, bore) {
    if tap == "" { return 0; }
    let number = parse_int(tap);
    if tnum("threads", tap, "drill") > bore { return number; }
    number * 10 + 1
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let size = fields.size.to_string();
    let length = text_field(fields.length);
    let tap = text_field(fields.tap);
    let sc = text_field(fields.sc);
    let alts = text_field(fields.alts);
    let wrong = problem(typ, size, length, tap, sc, alts);
    if wrong != "" { refuse("invalid", wrong); }

    let stainless = is_yes(typ, "stainless");
    let key = if stainless { size + "-ss" } else { size };
    let bore_column = if stainless { "d_ss" } else { "d" };     // d_ss is empty where no stainless is sold
    let bore = tnum("sizes", size, bore_column);
    let value = parse_float(length);
    let shown = plain_text(value);
    let order = ordered(alts);
    let number = written(typ, size, shown, tap, sc, order);
    let flats = 0;
    let flat_at = 0.0;
    if sc != "" { flats = 1; flat_at = parse_float(sc); }
    let desc = "MISUMI " + number + " hollow linear shaft, 2019 US catalog p.276. The diameters are nominal and the edge chamfer is the largest printed.";
    desc += " A tapped end is drawn on a tap drill the page does not print, the thread cosmetic.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size, length_code: shown, thread_code: none_text(tap), sc_code: none_text(sc),
        alt_code: none_text(order), length: value, flats: flats, flat_at: flat_at, tap_sel: tap_choice(tap, bore) };
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), description: desc };
    #{ configuration: key, parameters: params, properties: props }
}
fn none_text(text) {
    if text == "" { return "NONE"; }
    text
}
fn or_absent(text) {
    if text == "NONE" { return (); }
    text
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size: parameters.size_code, length: parameters.length_code,
       tap: or_absent(parameters.thread_code), sc: or_absent(parameters.sc_code), alts: or_absent(parameters.alt_code) }
}
