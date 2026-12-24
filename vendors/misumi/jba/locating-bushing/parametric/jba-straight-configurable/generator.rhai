// MISUMI JBAF bushings for locating pins, straight, configurable: 2019 US catalog p.1681, one row per printed outside diameter D.
fn lacks(tbl, row, col) {
    let place = tbl + "/" + row;
    refuse("invalid", "a table value the reader needs is missing: " + place + "/" + col + " has no value");
}
fn cell(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () { lacks(tbl, row, col); }
    value
}
fn tnum(tbl, row, col) {
    let value = cell(tbl, row, col);
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn list_of(tbl, row, col) {              // the items of a|b|c; an empty cell has none
    let value = table(tbl, row, col);
    if value == () { return []; }
    value.to_string().split("|")
}
fn joined(items) {
    let text = "";
    for item in items { text += if text == "" { item } else { ", " + item }; }
    text
}
fn only(text, allowed) {                 // every character of the text is one of these, and there is at least one
    for c in text.split("") { if c != "" && !(allowed.contains(c)) { return false; } }
    text != ""
}
fn digits(text) { only(text, "0123456789") }
fn outer_dev(fit, key) {                 // the middle of the printed limits
    if fit == "p6" { return tnum("sizes", key, "p6"); }
    if fit == "h7" { return tnum("sizes", key, "h7"); }
    tnum("sizes", key, "m6")
}
fn page_of(typ) { "(2019 US catalog p." + cell("types", typ, "page").to_string() + ")" }
fn alterations(parts, start) {           // the parts after L, or () when they are not written like alterations
    let alts = [];
    if parts.len() > start + 3 { return (); }
    for i in start..parts.len() {
        let part = parts[i];
        if part.len() > 8 || !only(part, "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") { return (); }
        alts.push(part);
    }
    alts
}
fn number_after(part, letter) {          // "4.00" of P4.00; "" when the part is not the letter and a number
    if part.len() < 2 || part.len() > 7 || !part.starts_with(letter) { return ""; }
    let text = part.sub_string(1);
    if only(text, "0123456789.") { text } else { "" }
}
fn split_code(rest) {                    // #{size, bore, long, alts} of 10-P4.00-L8.5; () when it is not written like that
    let parts = rest.split("-");
    if parts.len() < 3 || !digits(parts[0]) || parts[0].len() > 2 { return (); }
    let bore = number_after(parts[1], "P");
    let long = number_after(parts[2], "L");
    if bore == "" || long == "" { return (); }
    let alts = alterations(parts, 3);
    if alts == () { return (); }
    #{ size: parts[0], bore: bore, long: long, alts: alts }
}
fn unit_of(places) { if places == 1 { 10 } else if places == 2 { 100 } else { 1000 } }
fn read_number(text, places) {           // in 0.1 or 0.01 mm; -1 when it is not a number written like that
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) || parts[0].len() > 3 { return -1; }
    if parts[0].len() > 1 && parts[0].starts_with("0") { return -1; }
    let value = unit_of(places) * parse_int(parts[0]);
    if parts.len() == 1 { return value; }
    if !digits(parts[1]) || parts[1].len() > places { return -1; }
    let last = parse_int(parts[1]);
    if parts[1].len() < places { last = 10 * last; }
    value + last
}
fn shown(value, places) {
    let unit = unit_of(places);
    let whole = value / unit;
    let part = (value - whole * unit).to_string();
    while part.len() < places { part = "0" + part; }
    whole.to_string() + "." + part
}
fn times(value, unit) { (value * unit).round().to_int() }       // a table value in whole 0.1, 0.01, 0.001 or 0.0001 mm
fn setting(name, unit) { times(tnum("drawing", name, "value"), unit) }
fn range_problem(name, letter, value, places, key, page) {
    let unit = unit_of(places);
    let low = if letter == "P" { tnum("sizes", key, "p_min") } else { tnum("sizes", key, "l_min") };
    let high = if letter == "P" { tnum("sizes", key, "p_max") } else { tnum("sizes", key, "l_max") };
    low = times(low, unit);
    high = times(high, unit);
    if low <= value && value <= high { return ""; }
    let text = name + ": " + letter + " " + shown(value, places) + " mm is outside the printed ";
    text += shown(low, places) + " to " + shown(high, places) + " mm for D ";
    text + cell("sizes", key, "D").to_string() + " mm " + page
}
fn ratio_problem(name, page, key, p, long) {     // in 0.001 mm
    let small = p <= setting("ratio_small_to", 100);
    let ratio = if small { setting("ratio_small", 10) } else { setting("ratio_large", 10) };
    let total = 100 * long;
    if total <= p * ratio { return ""; }
    let text = name + ": L is " + shown(total, 3) + " mm, over P x " + shown(ratio, 1) + " = " + shown(p * ratio, 3);
    text += " mm, the most printed for ";
    text += if small { "P 3.59 or less " } else { "P 3.60 or more " };
    text + page
}
fn not_printed(name, alt, typ, printed) { name + ": alteration " + alt + " is not printed for " + typ + "; printed: " + printed }
fn name_of(typ, found) {
    let name = typ + found.size + "-P" + found.bore + "-L" + found.long;
    for alt in found.alts { name += "-" + alt; }
    name
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, found) {
    let page = page_of(typ);
    let group = cell("types", typ, "group");
    let name = name_of(typ, found);
    let sizes = list_of("lists", group, "items");
    if !(sizes.contains(found.size)) {
        let text = name + ": D " + found.size + " mm is not listed for " + typ + " " + page;
        return text + "; listed: " + sizes[0] + " to " + sizes[sizes.len() - 1] + " in 1 mm steps";
    }
    let key = group + "-" + found.size;
    let p = read_number(found.bore, 2);
    let long = read_number(found.long, 1);
    if p < 0 { return name + ": P " + found.bore + " is not a number in 0.01 mm steps, such as 4.00 " + page; }
    if long < 0 { return name + ": L " + found.long + " is not a number in 0.1 mm steps, such as 8.5 " + page; }
    let wrong = range_problem(name, "P", p, 2, key, page);
    if wrong == "" { wrong = range_problem(name, "L", long, 1, key, page); }
    if wrong == "" { wrong = ratio_problem(name, page, key, p, long); }
    if wrong != "" { return wrong; }
    straight_problem(typ, name, page, key, p, long, found.alts)
}
fn round_is_chosen(key, p) {             // p.1681: R is 2 or less where (D - P)/2 is 2 or less; that leaves the table's R open only at 2
    if tnum("sizes", key, "R") < tnum("drawing", "round_limit", "value") { return false; }
    100 * times(tnum("sizes", key, "D"), 1) - p <= 200 * setting("round_limit_wall", 1)
}
fn end_face_left(fit, key, p) {          // twice the width of the flat end face beside the bore round, in 0.0001 mm
    let outside = 10000 * times(tnum("sizes", key, "D"), 1) + times(outer_dev(fit, key), 10000);
    outside - 100 * p - setting("p_upper", 5000) - 2 * times(tnum("sizes", key, "R"), 10000)
}
fn straight_problem(typ, name, page, key, p, long, alts) {
    for alt in alts {
        if alt != "RS" { return not_printed(name, alt, typ, "RS " + page); }
        let text = name + ": RS adds adhesive grooves; the page prints their places but not their width and depth, so they are not modeled ";
        text += page + "; " + typ + cell("sizes", key, "D").to_string();
        text += "-P" + shown(p, 2) + "-L" + shown(long, 1);
        return text + " is the bushing without them";
    }
    let fit = cell("types", typ, "fit");
    if round_is_chosen(key, p) || end_face_left(fit, key, p) > 0 { return ""; }
    let text = name + ": R " + shown(times(tnum("sizes", key, "R"), 10), 1) + " mm leaves no end face at P " + shown(p, 2);
    text += " mm with the " + fit + " outside diameter; the page prints a smaller R only from P ";
    text + shown(100 * times(tnum("sizes", key, "D"), 1) - 200 * setting("round_limit_wall", 1), 2) + " mm " + page
}
fn suggest(typ, rest) {                  // not written as the catalog prints it: names every real code with one more hyphen; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let more = rest.sub_string(0, i);
        more += "-" + rest.sub_string(i);
        let found = split_code(more);
        if found == () { continue; }
        if problem(typ, found) != "" { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + more;
    }
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI bushings for locating pins ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn describe(typ, number, chosen) {
    let desc = "MISUMI " + number + " straight configurable bushing for locating pins, 2019 US catalog p." + cell("types", typ, "page").to_string();
    desc += ". Bore, outside diameter and guide part are drawn at the middle of their printed limits, the lengths at their nominal values. ";
    desc += "The guide part is drawn 1 mm long, a choice inside the printed 1 to 3 mm.";
    if chosen { desc += " For this P the page prints only R 2 or less; the bore round is drawn at R 1.5, a choice."; }
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.rest.to_upper();
    let found = split_code(rest);
    if found == () { suggest(typ, rest); }
    let wrong = problem(typ, found);
    if wrong != "" { refuse("invalid", wrong); }
    let key = cell("types", typ, "group") + "-" + found.size;
    let p = read_number(found.bore, 2);
    let long = read_number(found.long, 1);
    let fit = cell("types", typ, "fit");
    let params = #{ part_type: typ, size_code: found.size, p_code: shown(p, 2), l_code: shown(long, 1) };
    let number = typ + found.size + "-P" + shown(p, 2) + "-L" + shown(long, 1);
    params.bore_nom = p.to_float() / 100.0;
    params.bore_dev = tnum("drawing", "p_upper", "value") / 2.0;
    params.outer_dev = outer_dev(fit, key);
    params.length = long.to_float() / 10.0;
    let chosen = round_is_chosen(key, p);
    params.round_used = if chosen { tnum("drawing", "round_drawn", "value") } else { tnum("sizes", key, "R") };
    let limits = "D " + fit + " " + cell("sizes", key, fit + "_limits") + ", bore P +0.01/0, guide part D -0.03/-0.05, L 0/-0.3 mm";
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), hardness: cell("types", typ, "hardness"), tolerances: limits, description: describe(typ, number, chosen) };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.size_code + "-P" + parameters.p_code + "-L" + parameters.l_code }
}
