// MISUMI straight locating pins, tapered tip (LPSTA, LPSTTA): 2019 US catalog p.1612, one row per printed D, standard (D) and tapped (T).
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn numeric(text) {                      // a digit, then digits and periods; the template also takes letters, so the shape is checked here
    if text == "" || text.starts_with(".") { return false; }
    for c in text.split("") { if c != "" && !("0123456789.".contains(c)) { return false; } }
    true
}
fn units(text, places) {                // 12.5 with 2 places is 1250; -1 when it is not a number with that many decimals at most
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) || parts[0].len() > 4 { return -1; }
    if parts[0].len() > 1 && parts[0].starts_with("0") { return -1; }
    let tail = "";
    if parts.len() == 2 {
        tail = parts[1];
        if !digits(tail) || tail.len() > places { return -1; }
    }
    while tail.len() < places { tail += "0"; }
    parse_int(parts[0] + tail)
}
fn written(value, places) {             // 1250 with 2 places is 12.50
    let text = value.to_string();
    if places == 0 { return text; }
    while text.len() <= places { text = "0" + text; }
    let cut = text.len() - places;
    text.sub_string(0, cut) + "." + text.sub_string(cut)
}
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn num(tbl, key, column) { parse_float(cell(tbl, key, column)) }
fn said(code, why, page) {
    let text = code + ": " + why;
    text += " (2019 US catalog p." + page;
    text + ")"
}
fn outside(letter, text, of, low, high, places, step) {
    let why = letter + " " + text + " is not offered" + of;
    why += ": " + written(low, places) + " to ";
    why += written(high, places) + " in " + step;
    why + " mm steps"
}
fn after(text, letter) {                // the number behind its printed letter, or "" when it is not written like that
    if !text.starts_with(letter) || text.len() <= letter.len() { return ""; }
    let number = text.sub_string(letter.len());
    if numeric(number) { return number; }
    ""
}
fn whole(typ, rest) { typ + rest }
fn unprinted(code) {
    let why = "not written as the catalog prints it, such as LPSTAM6-L14.0-E2.5-A30";
    why += " or, with the spherical tip, LPSQAM6-L14.0";
    said(code, why, "1612, 1613")
}
fn unmodeled(part) {                    // an alteration the page prints and this design does not draw
    if part == "GDC" || part == "AC" { return true; }
    for tag in ["DKM", "DKP", "DKG", "DKH"] { if after(part, tag) != "" { return true; } }
    false
}
fn read_rest(typ, rest) {               // [grade, D, L, E, A, "MH" or "", an alteration not modeled or ""]; () when the code has another shape
    let parts = rest.split("-");
    let first = parts[0];
    if first.len() < 2 { return (); }
    let grade = first.sub_string(0, 1);
    let size = first.sub_string(1);
    if !("MPGH".contains(grade)) || !digits(size) { return (); }
    let read = [grade, size];
    let letters = ["L", "E", "A"];
    if parts.len() <= letters.len() { return (); }
    for i in 0..letters.len() {
        let number = after(parts[i + 1], letters[i]);
        if number == "" { return (); }
        read.push(number);
    }
    let tapping = "";
    let other = "";
    let next = letters.len() + 1;
    for i in next..parts.len() {
        let part = parts[i];
        if part == "MH" && tapping == "" { tapping = part; continue; }
        if !unmodeled(part) { return (); }
        if other == "" { other = part; }
    }
    read.push(tapping);
    read.push(other);
    read
}
fn tip_problem(size, length, tip, angle, tapping) {
    let slope = table("angles", angle, "tan");
    if slope == () { return "A " + angle + " is not listed; listed: " + table("lists", "A", "items"); }
    let of = " for D " + size;
    of += " and A " + angle;
    let key = size + "-" + angle;
    let last = num("tips", key, "e_max").to_int();
    if last < 5 {
        let why = "A " + angle + " is not offered for D ";
        why += size + ": even E 0.5 leaves less";
        return why + " than the printed tip of 0.73 mm";
    }
    let depth = units(tip, 1);
    if depth < 5 || depth > last { return outside("E", tip, of, 5, last, 1, "0.1"); }
    if tapping == "" { return ""; }
    if table("tip_taps", size, "thread") == () {
        let why = "MH is not offered for D " + size;
        why += ": printed for D ";
        return why + table("lists", "MH", "items");
    }
    last = num("tips", key, "e_max_mh").to_int();
    if last < 5 {
        let why = "MH is not offered" + of;
        return why + ": even E 0.5 leaves less than the thread + 2 mm at the tip";
    }
    of += " with MH";
    if depth > last { return outside("E", tip, of, 5, last, 1, "0.1"); }
    let shortest = num("tip_taps", size, "shortest").to_int();
    if units(length, 1) + depth < 10 * shortest {
        let why = "MH needs L + E of " + shortest.to_string();
        return why + " mm or more for D " + size;
    }
    ""
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, rest, read) {
    let code = whole(typ, rest);
    let size = read[1];
    let letter = table("types", typ, "letter");
    let row = letter + size;
    if table("sizes", row, "L_min") == () {
        let why = "D " + size + " is not listed for the ";
        why += table("types", typ, "form") + " type; listed: ";
        why += table("lists", letter, "items");
        return said(code, why, "1612");
    }
    let of = " for D " + size;
    let low = num("sizes", row, "L_min").to_int();
    let high = num("sizes", row, "L_max").to_int();
    let length = units(read[2], 1);
    if length < low || length > high { return said(code, outside("L", read[2], of, low, high, 1, "0.1"), "1612"); }
    let wrong = tip_problem(size, read[2], read[3], read[4], read[5]);
    if wrong != "" { return said(code, wrong, "1612"); }
    if read[6] != "" {
        let why = "the alteration " + read[6];
        why += " is printed but not modeled; order the pin without it";
        return said(code, why, "1612");
    }
    ""
}
fn is_code(typ, rest) {
    let read = read_rest(typ, rest);
    if read == () { return false; }
    let wrong = problem(typ, rest, read);
    wrong == ""
}
fn suggest(typ, rest) {                 // names every real code that has one more hyphen, or says how a code is written; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = whole(typ, code);
    }
    if last == "" { refuse("invalid", unprinted(whole(typ, rest))); }
    if names != "" { names += " or "; }
    refuse("invalid", whole(typ, rest) + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.joined.to_upper();
    let read = read_rest(typ, rest);
    if read == () { suggest(typ, rest); }
    let wrong = problem(typ, rest, read);
    if wrong != "" { refuse("invalid", wrong); }

    let size = read[1];
    let row = table("types", typ, "letter") + size;
    let length = units(read[2], 1);
    let order = read[0] + size;
    order += "-L" + written(length, 1);
    let tap = table("sizes", row, "thread");
    let depth = units(read[3], 1);
    order += "-E" + written(depth, 1);
    order += "-A" + read[4];
    let tip_e = depth.to_float() / 10.0;
    let slope = num("angles", read[4], "tan");
    let tip_d = parse_int(size).to_float() - 2.0 * tip_e * slope;
    let tip_tap = "none";
    if read[5] != "" {
        order += "-MH";
        row += "-MH";
        tip_tap = table("tip_taps", size, "thread");
    }
    let number = whole(typ, order);
    let desc = "MISUMI " + number + " straight locating pin, tapered tip, 2019 US catalog p.1612.";
    desc += " All sizes are drawn at their nominal values; the center holes have no printed size and are not drawn.";
    if tap != "none" || tip_tap != "none" { desc += " The tap drill of a thread is a chosen value."; }
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let limits = table("limits", size, read[0]);
    let params = #{ part_type: typ, order_code: order, length: length.to_float() / 10.0, tip_e: tip_e, tip_d: tip_d };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), hardness: table("types", typ, "hardness"), d_tolerance: limits, tap: tap, tip_tap: tip_tap, description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.order_code }
}
