// MISUMI set screw shaft collars: MISUMI 2019 US catalog p.330 (standard, wide) and p.331 (compact). One row per printed D and B.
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
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn number(text) {                       // 1 or 2 digits, no leading zero
    digits(text) && text.len() < 3 && !text.starts_with("0")
}
fn suffix(text) {
    if text == "" || text.len() > 8 { return false; }
    for c in text.split("") { if c != "" && !("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789".contains(c)) { return false; } }
    true
}
// "" when the listed D and B is offered in the type, else why not: dash, d18, d50, star, unnamed or conflict.
fn reason(typ, d, b) {
    let key = cell("types", typ, "prefix") + d;
    key += "-" + b;
    if !listed(cell("sizes", key, "dots"), typ) { return "dash"; }
    let series = cell("types", typ, "series");
    let star = cell("sizes", key, "star") == "yes";
    if series == "standard" { return standard_reason(typ, d, b, star); }
    if series == "wide" && star && typ != "SCC" {
        if cell("sizes", key, "line_all_star") == "yes" { return "conflict"; }
        return "star";
    }
    ""
}
fn standard_reason(typ, d, b, star) {
    let aluminum = typ.starts_with("SCCA");
    if d == "18" && aluminum { return "d18"; }
    if d == "50" && b == "20" {
        if typ == "SCCN" || typ == "SSCCN" { return ""; }
        return "d50";
    }
    if star && aluminum { return "star"; }
    if star && typ == "SSCCN" { return "unnamed"; }
    ""
}
fn offered_as(series, d, b) {
    let names = "";
    for other in cell("lists", series + "_types", "items").split("|") {
        if reason(other, d, b) != "" { continue; }
        if names != "" { names += ", "; }
        names += other + d;
        names += "-" + b;
    }
    names
}
fn refusal_text(why, typ, d, b) {
    let name = typ + d + "-" + b;
    if why == "dash" {
        let text = name + ": the table prints a dash for ";
        text += typ + " at D " + d;
        return text + " with B " + b;
    }
    if why == "d18" { return name + ": D 18 is not available for SCCA, SCCAW and SCCAB"; }
    if why == "d50" { return name + ": D 50 with B 20 is available for SCCN and SSCCN only"; }
    if why == "star" {
        let text = name + ": B " + b;
        text += " is marked * for D " + d;
        return text + ", which the note leaves out for " + typ;
    }
    if why == "unnamed" {
        let text = name + ": B " + b;
        text += " is marked * for D " + d;
        return text + "; the note names SCCN, PSCCN and SCCN only, so SSCCN is not printed for it";
    }
    let text = name + ": the line has a dot for " + typ;
    text += ", but the notes say a * marked B is not available for it; ";
    text + "the page disagrees with itself, so it is refused"
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, d, b) {
    let series = cell("types", typ, "series");
    let page = " (2019 US catalog p." + cell("types", typ, "page") + ")";
    let name = typ + d + "-" + b;
    let widths = table("widths", cell("types", typ, "prefix") + d, "B_list");
    if widths == () {
        let text = name + ": D " + d + " mm is not listed for the ";
        text += series + " type" + page;
        return text + "; listed: " + spelled(cell("lists", series, "items"));
    }
    if !listed(widths, b) {
        let text = name + ": B " + b + " mm is not listed for D ";
        text += d + page;
        return text + "; listed: " + spelled(widths);
    }
    let why = reason(typ, d, b);
    if why == "" { return ""; }
    let text = refusal_text(why, typ, d, b) + page;
    let others = offered_as(series, d, b);
    if others != "" { text += "; offered as " + others; }
    text
}
fn knob_problem(typ, d, b, alt) {
    let name = typ + d + "-" + b;
    name += "-" + alt;
    if alt != "KB" && alt != "WKB" {
        let text = name + ": alteration " + alt;
        return text + " is not printed; printed: KB, WKB (2019 US catalog p.330)";
    }
    let low = parse_int(cell("drawing", "knob_d_min", "value"));
    let high = parse_int(cell("drawing", "knob_d_max", "value"));
    if cell("types", typ, "series") == "compact" || outside(d, low, high) || outside(b, knob_b("knob_b_min"), knob_b("knob_b_max")) {
        let text = name + ": " + alt + " is printed for D ";
        text += cell("drawing", "knob_d_min", "value") + " to " + cell("drawing", "knob_d_max", "value");
        text += " with B " + cell("drawing", "knob_b_min", "value");
        text += " to " + cell("drawing", "knob_b_max", "value");
        return text + " and not for the compact type (2019 US catalog p.330)";
    }
    let text = name + ": the " + alt;
    text += " knurled knob is a separate part and is not modeled; the collar itself is ";
    text += typ + d + "-" + b;
    text + " (2019 US catalog p.330)"
}
fn knob_b(key) { parse_int(cell("drawing", key, "value")) }
fn outside(value, low, high) {
    let n = parse_int(value);
    n < low || n > high
}
fn is_code(typ, rest) {                 // rest: <D>-<B>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 2 || !number(parts[0]) || !number(parts[1]) { return false; }
    problem(typ, parts[0], parts[1]) == ""
}
fn missing_b(typ, d) {                  // only D is written: names the codes of that D
    let widths = table("widths", cell("types", typ, "prefix") + d, "B_list");
    if widths == () { return; }
    let names = "";
    for b in widths.to_string().split("|") {
        if reason(typ, d, b) != "" { continue; }
        if names != "" { names += " or "; }
        names += typ + d;
        names += "-" + b;
    }
    if names == "" { return; }
    refuse("invalid", typ + d + ": B is missing; did you mean " + names + "?");
}
fn suggest(typ, rest) {                 // the code is not written as printed; always refuses
    if number(rest) { missing_b(typ, rest); }
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        if rest.sub_string(i - 1, 1) == "-" || rest.sub_string(i, 1) == "-" { continue; }
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI set screw shaft collars ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn longest_type(whole) {                // the type the text starts with, the longest one first
    for n in [5, 4, 3] {
        if whole.len() <= n { continue; }
        let head = whole.sub_string(0, n);
        if table("types", head, "series") != () { return head; }
    }
    ""
}
fn read_joined(typ, text) {             // a code whose hyphens do not fit the printed form
    let whole = typ + text;
    let kind = longest_type(whole);
    if kind == "" { refuse("invalid", "`" + whole + "` is not a MISUMI set screw shaft collars ordering code"); }
    let rest = whole.sub_string(kind.len());
    if rest.starts_with("-") { rest = rest.sub_string(1); }
    let parts = rest.split("-");
    if parts.len() >= 2 && parts.len() <= 3 && number(parts[0]) && number(parts[1]) {
        if parts.len() == 2 { return [kind, parts[0], parts[1], ""]; }
        if suffix(parts[2]) { return [kind, parts[0], parts[1], parts[2]]; }
    }
    suggest(kind, rest);
}
fn read_printed(typ, fields) {          // [type, D, B, suffix] of a code written with the printed hyphens
    let d = fields.size_code.to_string();
    let b = fields.width_code.to_string();
    let alt = "";
    if fields.alt != () { alt = fields.alt.to_string().to_upper(); }
    if number(d) && number(b) && (alt == "" || suffix(alt)) { return [typ, d, b, alt]; }
    let rest = d + "-" + b;
    if alt != "" { rest += "-" + alt; }
    suggest(typ, rest.to_upper());
}
fn refuse_knob(typ, d, b, alt) {
    let text = knob_problem(typ, d, b, alt);
    if text.contains("is not modeled") { refuse("not_modelled", text); }
    refuse("invalid", text);
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let read = [];
    if fields.joined != () {
        read = read_joined(typ, fields.joined.to_string().to_upper());
    } else {
        read = read_printed(typ, fields);
    }
    typ = read[0];
    let d = read[1];
    let b = read[2];
    let alt = read[3];
    let wrong = problem(typ, d, b);
    if wrong != "" { refuse("invalid", wrong); }
    if alt != "" { refuse_knob(typ, d, b, alt); }
    let code = typ + d + "-" + b;
    let series = cell("types", typ, "series");
    let desc = "MISUMI " + code + " set screw shaft collar, " + series + " type, 2019 US catalog p.";
    desc += cell("types", typ, "page");
    desc += ". The threads are cosmetic on a tap drill bore and the set screws are not included.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: d };
    let props = #{ part_number: code, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), accessory: cell("types", typ, "accessory"), description: desc };
    let row = cell("types", typ, "prefix") + d;
    row += "-" + b;
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let b = configuration.to_string().split("-")[1];
    #{ part_type: parameters.part_type, size_code: parameters.size_code.to_string(), width_code: b }
}
