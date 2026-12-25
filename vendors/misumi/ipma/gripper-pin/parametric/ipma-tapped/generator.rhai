// MISUMI locating pins for grippers, tapped (IPTA, SIPTA): 2019 US catalog p.1634, one row per printed M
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
    let why = "not written as the catalog prints it, such as IPMA8-P13.0-L9.0-B1.5";
    why += ", IPZA4-D17.0-L7.0 or IPTA4-D17.0-L7.0";
    said(code, why, "1634")
}
fn letters() { ["D", "L"] }
fn read_rest(typ, rest) {               // [size, D, L] as written; () when the code has another shape
    let parts = rest.split("-");
    let names = letters();
    if parts.len() != names.len() + 1 || !numeric(parts[0]) { return (); }
    let read = [parts[0]];
    for i in 0..names.len() {
        let number = after(parts[i + 1], names[i]);
        if number == "" { return (); }
        read.push(number);
    }
    read
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, rest, read) {
    let code = whole(typ, rest);
    let size = read[0];
    let names = letters();
    let of = "M " + size;
    if table("sizes", size, "L_min") == () {
        let why = of + " is not listed for " + typ;
        why += "; listed: " + table("lists", "sizes", "items");
        return said(code, why, "1634");
    }
    of = " for " + of;
    for i in 0..names.len() {
        let low = num("sizes", size, names[i] + "_min").to_int();
        let high = num("sizes", size, names[i] + "_max").to_int();
        let text = read[i + 1];
        let value = units(text, 1);
        if value < low || value > high {
            let why = outside(names[i], text, of, low, high, 1, "0.1");
            return said(code, why, "1634");
        }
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

    let size = read[0];
    let names = letters();
    let order = size;
    let values = [];
    for i in 0..names.len() {
        let size_tenths = units(read[i + 1], 1);
        order += "-" + names[i];
        order += written(size_tenths, 1);
        values.push(size_tenths.to_float() / 10.0);
    }
    let bore = num("sizes", size, "tap_l");
    if values[1] <= bore { bore = values[1] + 1.0; }      // the thread is as long as the pin: the bore runs out of the right end
    let number = whole(typ, order);
    let desc = "MISUMI " + number + " locating pin for grippers, tapped, 2019 US catalog p.1634.";
    desc += " All sizes are drawn at their nominal values.";
    desc += " The tap drill is a chosen value.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, order_code: order, outer_d: values[0], length: values[1], tap_l: bore };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.order_code }
}
