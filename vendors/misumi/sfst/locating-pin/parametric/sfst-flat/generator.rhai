// MISUMI small diameter locating pins, flat and tapered tip: 2019 US catalog p.1617.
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
fn whole(typ, rest) {                   // the tolerance letter follows the type without a hyphen
    if table("types", typ, "group") == "tolerance" { return typ + rest; }
    typ + "-" + rest
}
fn unprinted(code) {
    let why = "not written as the catalog prints it, such as SPKS-D1-L5, SXST-D1.5-L5.0-E1.0";
    why += " or, with a tolerance letter, SPPTP-D0.55-L5.0";
    said(code, why, "1617")
}
fn read_rest(typ, rest) {               // [tolerance letter or "", D, L, E or "", "CC", "GDC" or ""]; () when the code has another shape
    let parts = rest.split("-");
    let group = table("types", typ, "group");
    let read = [""];
    let at = 0;
    if group == "tolerance" {
        let grade = parts[0];
        if grade.len() != 1 || !("PQRH".contains(grade)) { return (); }
        read = [grade];
        at = 1;
    }
    let letters = ["D", "L"];
    if group != "selectable" && table("types", typ, "tip") == "tapered" { letters.push("E"); }
    let last = at + letters.len();
    if parts.len() < last || parts.len() > last + 1 { return (); }
    for i in 0..letters.len() {
        let number = after(parts[at + i], letters[i]);
        if number == "" { return (); }
        read.push(number);
    }
    if letters.len() == 2 { read.push(""); }
    let change = "";
    if parts.len() > last {
        change = parts[last];
        if change != "CC" && change != "GDC" { return (); }
    }
    read.push(change);
    read
}
fn places_of(group) { if group == "tolerance" { 2 } else { 1 } }
fn plain(value) {                       // tenths of a millimeter as the selectable types write them: 15 is 1.5, 10 is 1
    let text = written(value, 1);
    if text.ends_with(".0") { return text.sub_string(0, text.len() - 2); }
    text
}
fn picked(code, read) {                 // the L selectable types: D and L from the printed lists
    let size = plain(units(read[1], 1));
    let list = table("selectable", size, "lengths");
    if list == () {
        let why = "D " + read[1] + " is not listed for the L selectable types; listed: ";
        why += table("lists", "D", "items");
        return said(code, why, "1617");
    }
    let length = units(read[2], 1);
    let known = false;
    for item in list.split(", ") { if units(item, 1) == length { known = true; } }
    if !known {
        let why = "L " + read[2] + " is not listed for D ";
        why += read[1] + "; listed: " + list;
        return said(code, why, "1617");
    }
    if read[4] == "" { return ""; }
    let why = "the alteration " + read[4];
    why += " is not offered for the L selectable types";
    said(code, why, "1617")
}
// The tip length E against its printed range: size in hundredths of a millimeter, length in tenths.
fn tip_problem(code, group, read, of, size, length) {
    let step = num("ranges", group, "E_step").to_int();
    let grid = written(step, 1);
    let low = num("ranges", group, "E_min").to_int();
    let high = num("ranges", group, "E_max").to_int();
    if size / 10 < high { high = size / 10; }
    if length - 10 < high { high = length - 10; }
    high = high - high % step;
    let depth = units(read[3], 1);
    let where = of + " and L " + read[2];
    if depth < low || depth > high || depth % step != 0 {
        return said(code, outside("E", read[3], where, low, high, 1, grid), "1617");
    }
    ""
}

// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, rest, read) {
    let code = whole(typ, rest);
    let group = table("types", typ, "group");
    if group == "selectable" { return picked(code, read); }
    let places = places_of(group);
    let size = units(read[1], places);
    let low = num("types", typ, "D_min").to_int();
    let high = num("ranges", group, "D_max").to_int();
    let of = " for " + typ;
    let grid = written(1, places);      // 0.1 or 0.01
    if size < low || size > high { return said(code, outside("D", read[1], of, low, high, places, grid), "1617"); }
    if places == 1 { size *= 10; }      // hundredths of a millimeter from here on
    of = " for D " + read[1];
    let step = num("ranges", group, "L_step").to_int();
    grid = written(step, 1);
    low = num("ranges", group, "L_min").to_int();
    high = num("ranges", group, "L_max").to_int();
    let length = units(read[2], 1);
    if length < low || length > high || length % step != 0 {
        return said(code, outside("L", read[2], of, low, high, 1, grid), "1617");
    }
    if read[3] != "" {
        let tip = tip_problem(code, group, read, of, size, length);
        if tip != "" { return tip; }
    }
    if read[4] == "GDC" { return said(code, "the alteration GDC is printed but not modeled; order the pin without it", "1617"); }
    if read[4] == "CC" && size < 150 { return said(code, "the alteration CC needs D 1.5 or more", "1617"); }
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

    let group = table("types", typ, "group");
    let places = places_of(group);
    let size = units(read[1], places);
    let length = units(read[2], 1);
    let order = "";
    let grade = "fixed";
    if group == "selectable" {
        order = "D" + plain(size);
        order += "-L" + plain(length);
    } else {
        if read[0] != "" { order = read[0] + "-"; grade = read[0]; }
        order += "D" + written(size, places);
        order += "-L" + written(length, 1);
    }
    let pin_d = size.to_float() / 10.0;
    if places == 2 { pin_d = size.to_float() / 100.0; }
    let cham = num("chamfers", "C0.1", "C");
    let tip_e = cham;                   // the flat tip: C0.1
    let tip_d = pin_d - 2.0 * cham;
    if table("types", typ, "tip") == "tapered" {
        let depth = 0;
        if group == "selectable" { depth = num("selectable", plain(size), "E").to_int(); }
        else {
            depth = units(read[3], 1);
            order += "-E" + written(depth, 1);
        }
        tip_e = depth.to_float() / 10.0;
        let slope = num("drawing", "tan", "value");
        tip_d = pin_d - 2.0 * tip_e * slope;
    }
    let row = "C0.1";
    if read[4] == "CC" { order += "-CC"; row = "C0.3"; }
    let number = whole(typ, order);
    let desc = "MISUMI " + number + " small diameter locating pin, 2019 US catalog p.1617.";
    desc += " All sizes are drawn at their nominal values; L includes the tip.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let limits = table("limits", grade, "text");
    let params = #{ part_type: typ, order_code: order, pin_d: pin_d, length: length.to_float() / 10.0, tip_e: tip_e, tip_d: tip_d };
    let props = #{ part_number: number, material: table("types", typ, "material"), hardness: table("types", typ, "hardness"), d_tolerance: limits, description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.order_code }
}
