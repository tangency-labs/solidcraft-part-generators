// MISUMI tapped height adjusting pins, round (JPHUF, rows F) and with wrench flats (JPHUW, rows W): 2019 US catalog p.1640.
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
    let why = "not written as the catalog prints it, such as JPRM8-20.00, JPHUF6-20.00";
    why += " or, with wrench flats, BJPHUW10-17.00-W8";
    said(code, why, "1640")
}
fn read_rest(typ, rest) {               // [size, L, W or ""] as written; () when the code has another shape
    let parts = rest.split("-");
    let count = 2;
    if table("types", typ, "shape") == "flats" { count = 3; }
    if parts.len() != count || !numeric(parts[0]) || !numeric(parts[1]) { return (); }
    if count == 2 { return [parts[0], parts[1], ""]; }
    let width = after(parts[2], "W");
    if width == "" { return (); }
    [parts[0], parts[1], width]
}
fn row_of(typ, size) {
    if table("types", typ, "shape") == "flats" { return "W" + size; }
    "F" + size
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, rest, read) {
    let code = whole(typ, rest);
    let row = row_of(typ, read[0]);
    let of = "D " + read[0];
    if table("sizes", row, "L_min") == () {
        let why = of + " is not listed for " + typ;
        why += "; listed: ";
        why += table("lists", table("types", typ, "shape"), "items");
        return said(code, why, "1640");
    }
    of = " for " + of;
    let low = num("sizes", row, "L_min").to_int();
    let high = num("sizes", row, "L_max").to_int();
    let length = units(read[1], 2);
    if length < low || length > high { return said(code, outside("L", read[1], of, low, high, 2, "0.01"), "1640"); }
    if read[2] == "" { return ""; }
    low = num("sizes", row, "W_min").to_int();
    high = num("sizes", row, "W_max").to_int();
    let width = units(read[2], 0);
    if width < low || width > high { return said(code, outside("W", read[2], of, low, high, 0, "1"), "1640"); }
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

    let row = row_of(typ, read[0]);
    let length = units(read[1], 2);
    let order = read[0] + "-";
    order += written(length, 2);
    let outer = parse_int(read[0]);
    let width = outer;                  // without wrench flats their cuts are suppressed
    let cham = num("drawing", "chamfer", "value");
    if read[2] != "" {
        width = units(read[2], 0);
        order += "-W" + width.to_string();
        if width == outer - 1 { cham = num("drawing", "chamfer_small", "value"); }
    }
    let number = whole(typ, order);
    let desc = "MISUMI " + number + " height adjusting pin, tapped, round, 2019 US catalog p.1640.";
    desc += " All sizes are drawn at their nominal values; the tap drill is a chosen value.";
    desc += " The chamfers are printed as C0.5 or less.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, order_code: order, length: length.to_float() / 100.0, flat_w: width.to_float(), cham: cham };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), hardness: table("types", typ, "hardness"), tap: table("sizes", row, "tap"), description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.order_code }
}
