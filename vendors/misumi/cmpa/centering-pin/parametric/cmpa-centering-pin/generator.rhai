// MISUMI plate centering pins (CMPA, BCMPA, SCMPA): 2019 US catalog p.1634, one row per printed C and NTP thread.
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
fn whole(typ, rest) { typ + "-" + rest }
fn unprinted(code) {
    let why = "not written as the catalog prints it, such as CMPA-D5.0-P7.0-L9.0-B1.5";
    why += " or, tapped, CMPA-D6.0-P7.0-L9.0-B1.5-NTP";
    said(code, why, "1634")
}
fn read_rest(typ, rest) {               // [D, P, L, B] or [D, P, L, B, "NTP"] as written; () when the code has another shape
    let parts = rest.split("-");
    if parts.len() < 4 || parts.len() > 5 { return (); }
    if parts.len() == 5 && parts[4] != "NTP" { return (); }
    let letters = ["D", "P", "L", "B"];
    let read = [];
    for i in 0..4 {
        let number = after(parts[i], letters[i]);
        if number == "" { return (); }
        read.push(number);
    }
    if parts.len() == 5 { read.push("NTP"); }
    read
}
fn listed(name, list, letter, value) {  // the row of a table whose range holds the value (tenths of a millimeter), "" when none does
    let low = letter + "_min";
    let high = letter + "_max";
    for key in table("lists", list, "items").split(", ") {
        if value >= num(name, key, low).to_int() && value <= num(name, key, high).to_int() { return key; }
    }
    ""
}
fn least(a, b) { if a < b { a } else { b } }
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, rest, read) {
    let code = whole(typ, rest);
    let shank = units(read[0], 1);
    let head = units(read[1], 1);
    let length = units(read[2], 1);
    let flange = units(read[3], 1);
    let row = listed("classes", "classes", "P", head);
    if row == "" {
        let first = num("classes", "C0.2", "P_min").to_int();
        let last = num("classes", "C1", "P_max").to_int();
        return said(code, outside("P", read[1], "", first, last, 1, "0.1"), "1634");
    }
    let of = " for P " + read[1];
    let low = num("classes", row, "D_min").to_int();
    let high = least(num("classes", row, "D_max").to_int(), head - 10);
    if shank < low || shank > high { return said(code, outside("D", read[0], of, low, high, 1, "0.1"), "1634"); }
    low = num("classes", row, "L_min").to_int();
    high = least(num("classes", row, "L_max").to_int(), 5 * shank);
    let by = " for D " + read[0];
    if length < low || length > high { return said(code, outside("L", read[2], by, low, high, 1, "0.1"), "1634"); }
    low = num("classes", row, "B_min").to_int();
    high = least(num("classes", row, "B_max").to_int(), 5 * head);
    if flange < low || flange > high { return said(code, outside("B", read[3], of, low, high, 1, "0.1"), "1634"); }
    if read.len() == 5 && listed("taps", "taps", "D", shank) == "" {
        return said(code, "the NTP tap is printed for D 6.0 and more", "1634");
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

    let shank = units(read[0], 1);
    let head = units(read[1], 1);
    let length = units(read[2], 1);
    let flange = units(read[3], 1);
    let order = "D" + written(shank, 1) + "-P" + written(head, 1);
    order += "-L" + written(length, 1) + "-B" + written(flange, 1);
    let row = listed("classes", "classes", "P", head);
    let tap = "none";
    let bore = 9.0;                     // the suppressed bore of a pin without a tap
    if read.len() == 5 {
        order += "-NTP";
        tap = listed("taps", "taps", "D", shank);
        row += "-" + tap;
        bore = num("taps", tap, "depth");
        let total = (length + flange).to_float() / 10.0;
        if total <= bore { bore = total + 1.0; }          // the thread is as long as the pin: the bore runs out of the shank end
    }
    let number = whole(typ, order);
    let desc = "MISUMI " + number + " plate centering pin, 2019 US catalog p.1634.";
    desc += " All sizes are drawn at their nominal values.";
    desc += " The relief groove under the head and the center holes have no printed size and are not drawn.";
    if tap != "none" { desc += " The tap drill of the thread is a chosen value."; }
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, order_code: order, shank_d: shank.to_float() / 10.0, head_d: head.to_float() / 10.0, shank_l: length.to_float() / 10.0, head_b: flange.to_float() / 10.0, tap_l: bore };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), tap: tap, description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.order_code }
}
