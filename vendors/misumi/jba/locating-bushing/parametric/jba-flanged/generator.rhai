// MISUMI JBH and JBHU bushings for locating pins, flanged: 2019 US catalog p.1682, one row per printed bore d.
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
fn split_code(rest) {                    // #{size, long, alts} of 12-10; () when it is not written like that
    let parts = rest.split("-");
    if parts.len() < 2 || !digits(parts[0]) || !digits(parts[1]) { return (); }
    if parts[0].len() > 2 || parts[1].len() > 3 { return (); }
    let alts = alterations(parts, 2);
    if alts == () { return (); }
    #{ size: parts[0], long: parts[1], alts: alts }
}
fn not_listed(name, what, place, page, items) {
    let text = name + ": " + what + " mm is not listed for " + place;
    text + " " + page + "; listed: " + joined(items)
}
fn not_in_type(typ, name, found, key, page) {        // a dash in the type's column, or a length marked *
    let after = found.size + "-" + found.long + " is offered";
    let tail = "not offered in " + typ + " " + page + "; ";
    if list_of("sizes", key, "not_for").contains(typ) {
        return name + ": d " + found.size + " mm is " + tail + cell("types", typ, "size_other") + after;
    }
    let other = table("types", typ, "star_other");
    if other == () || !(list_of("sizes", key, "starred").contains(found.long)) { return ""; }
    let text = name + ": L " + found.long + " mm is marked * for d " + found.size;
    text + " mm and " + tail + other + after
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, found) {
    let page = page_of(typ);
    let group = cell("types", typ, "group");
    let name = typ + found.size + "-" + found.long;
    if found.alts.len() > 0 {
        for alt in found.alts { name += "-" + alt; }
        return name + ": no alterations are printed for " + typ + " " + page;
    }
    let sizes = list_of("lists", group, "items");
    if !(sizes.contains(found.size)) { return not_listed(name, "d " + found.size, typ, page, sizes); }
    let key = group + "-" + found.size;
    let lengths = list_of("sizes", key, "lengths");
    if !(lengths.contains(found.long)) { return not_listed(name, "L " + found.long, typ + found.size, page, lengths); }
    not_in_type(typ, name, found, key, page)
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
fn describe(typ, number) {
    let desc = "MISUMI " + number + " flanged bushing for locating pins, 2019 US catalog p." + cell("types", typ, "page").to_string();
    desc += ". Bore and outside diameter are drawn at the middle of their printed limits, the lengths at their nominal values. ";
    desc += "The lead-in cone at the plain end is modeled; the undercut behind the flange is drawn on the page without a size and left out.";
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
    let number = typ + found.size + "-" + found.long;
    let fit = cell("types", typ, "fit");
    let bore = cell("types", typ, "bore_fit");
    let params = #{ part_type: typ, size_code: found.size, l_code: found.long };
    params.length = parse_float(found.long);
    params.outer_dev = outer_dev(fit, key);
    params.bore_dev = if bore == "nickel" { tnum("sizes", key, "nickel") } else { tnum("sizes", key, "plain") };
    let limits = "D " + fit + " " + cell("sizes", key, fit + "_limits") + ", bore d " + cell("sizes", key, bore + "_limits") + ", L 0/-0.5 mm";
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), hardness: cell("types", typ, "hardness"), tolerances: limits, description: describe(typ, number) };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.size_code + "-" + parameters.l_code }
}
