// MISUMI JBHF bushings for locating pins, flanged, configurable: 2019 US catalog p.1683, one row per printed outside diameter D.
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
    let total = 100 * long + times(tnum("sizes", key, "T"), 1000);
    if total <= p * ratio { return ""; }
    let text = name + ": L + T is " + shown(total, 3) + " mm, over P x " + shown(ratio, 1) + " = " + shown(p * ratio, 3);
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
    if table("older", typ, "other") != () { return older_problem(typ, found); }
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
    alteration_problem(typ, name, page, key, found.alts)
}
fn is_tc(alt) { alt.len() > 2 && alt.len() < 5 && alt.starts_with("TC") && digits(alt.sub_string(2)) }
fn rc_problem(name, page, key) {
    let d = times(tnum("sizes", key, "D"), 1);
    let least = setting("rc_d_min", 1);
    if d < least { return name + ": RC: the page prints the radius of the second round for D " + least.to_string() + " mm or more only " + page; }
    ""                                   // the printed wall of 1.5 mm or more holds for every listed D and P
}
fn tc_problem(name, page, key, text) {
    let least = setting("tc_d_min", 1);
    if times(tnum("sizes", key, "D"), 1) < least { return name + ": TC is printed for D " + least.to_string() + " mm or more only " + page; }
    let low = setting("tc_min", 1);
    let high = times(tnum("sizes", key, "T"), 1);
    for n in low..(high + 1) { if n.to_string() == text { return ""; } }
    name + ": TC" + text + " is outside the printed " + low.to_string() + " to T = " + high.to_string() + " mm, in 1 mm steps " + page
}
fn alteration_problem(typ, name, page, key, alts) {
    let seen = [];
    for alt in alts {
        let number = if is_tc(alt) { alt.sub_string(2) } else { "" };
        let kind = if number == "" { alt } else { "TC" };
        if number == "" && alt != "RC" { return not_printed(name, alt, typ, "RC, TC with a number, such as TC4 " + page); }
        if seen.contains(kind) { return name + ": alteration " + kind + " is given twice " + page; }
        seen.push(kind);
        let wrong = "";
        if number == "" { wrong = rc_problem(name, page, key); }
        if number != "" { wrong = tc_problem(name, page, key, number); }
        if wrong != "" { return wrong; }
    }
    ""
}
fn older_problem(typ, found) {           // JBHUF: printed only in an older edition of the page
    let other = cell("older", typ, "other");
    let text = name_of(typ, found) + ": " + typ + " is printed only in an older edition of the page, not in the newest (2019 US catalog p.";
    text += cell("older", typ, "page").to_string() + ")";
    if problem(other, found) == "" { text += "; " + name_of(other, found) + " is offered"; }
    text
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
fn describe(typ, number, plain_end) {
    let desc = "MISUMI " + number + " flanged configurable bushing for locating pins, 2019 US catalog p." + cell("types", typ, "page").to_string();
    desc += ". Bore, outside diameter, groove and guide part are drawn at the middle of their printed limits, the lengths at their nominal values. ";
    desc += "The guide part is drawn 1 mm long, a choice inside the printed 1 to 3 mm.";
    if plain_end == 2 { desc += " The second round (RC) is wider than the wall at the guide part and runs out into it, so the plain end is an edge and L ends up to 0.02 mm short."; }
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
    let alts = "";
    let thick = tnum("sizes", key, "T");
    let far = tnum("sizes", key, "R");
    let wall = (100 * times(tnum("sizes", key, "D"), 1) - p - 4).to_float() / 200.0 - params.bore_dev / 2.0;      // to the outside of the guide part
    params.plain_end = 0;
    params.far_r = wall / 4.0;
    params.run_r = wall * 3.0 / 4.0;
    if found.alts.contains("RC") {
        alts = "RC";
        params.plain_end = if far >= wall { 2 } else { 1 };
        if far >= wall { params.run_r = far; } else { params.far_r = far; }
    }
    for alt in found.alts {
        if !is_tc(alt) { continue; }
        alts += if alts == "" { alt } else { "-" + alt };
        thick = parse_float(alt.sub_string(2));
    }
    params.flange_used = thick;
    params.alt_code = if alts == "" { "none" } else { alts };
    if alts != "" { number += "-" + alts; }
    let limits = "D " + fit + " " + cell("sizes", key, fit + "_limits") + ", bore P +0.01/0, groove D 0/-0.2, guide part D -0.03/-0.05, L 0/-0.3 mm";
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), hardness: cell("types", typ, "hardness"), tolerances: limits, description: describe(typ, number, params.plain_end) };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let rest = parameters.size_code + "-P" + parameters.p_code + "-L" + parameters.l_code;
    if parameters.alt_code != "none" { rest += "-" + parameters.alt_code; }
    #{ part_type: parameters.part_type, rest: rest }
}
