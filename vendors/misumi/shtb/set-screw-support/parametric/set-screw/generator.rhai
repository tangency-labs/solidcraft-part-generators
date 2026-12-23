// MISUMI T-shaped machined shaft supports with set screw, 2019 US catalog p.306. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.306)" }
fn printed(items) {
    let text = items.to_string();
    if text == "" { return []; }
    text.split("|")
}
fn spelled(items) {
    let text = "";
    for item in items {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn listed(items, wanted) {
    let found = false;
    for item in items {
        if item == wanted { found = true; }
    }
    found
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") {
        if c != "" && !("0123456789".contains(c)) { return false; }
    }
    true
}
fn kind(typ, column) { table("types", typ, column).to_string() }
fn sizes(typ) {
    let series = kind(typ, "series");
    printed(table("design", series, "value"))
}
fn cell(size, column) {
    let value = table("standard", size, column);
    if value == () { refuse("invalid", "a table value the reader needs is missing: standard/" + size + "/" + column + " has no value"); }
    value.to_string()
}
fn num(value) { parse_float(value.to_string()) }
fn optional(size, column) {
    let value = table("standard", size, column);
    if value == () { return []; }
    printed(value)
}
fn without_parentheses(size) {
    let bracketed = optional(size, "heights_no_dowel");
    let out = [];
    for item in optional(size, "heights") {
        if !listed(bracketed, item) { out.push(item); }
    }
    out
}
fn heights(typ, size) {
    let series = kind(typ, "series");
    if series == "wide" { return printed(table("wide", size, "heights")); }
    if series == "dowel" { return without_parentheses(size); }
    optional(size, "heights")
}
fn tenths(text) {                       // 27.5 as 275.0; -1.0 when it is not a height in 0.1 mm steps
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) { return -1.0; }
    if parts[0].starts_with("0") { return -1.0; }
    let value = 10.0 * parse_float(parts[0]);
    if parts.len() == 1 { return value; }
    if !digits(parts[1]) || parts[1].len() != 1 { return -1.0; }
    value + parse_float(parts[1])
}
fn plain(text) {                        // 27.0 as 27
    let parts = text.split(".");
    if parts.len() == 1 || parts[1] == "0" { return parts[0]; }
    text
}
fn in_span(size, value) {
    value >= 10.0 * num(table("standard", size, "h_min")) && value <= 10.0 * num(table("standard", size, "h_max"))
}
fn order(typ, size, height) { "; order " + typ + size + "-" + height }
fn near_configurable(typ, size, text) {
    let base = typ.sub_string(0, typ.len() - 1);
    if listed(heights(base, size), text) { return order(base, size, text); }
    ""
}
fn near(typ, size, height) {            // the code that gives this height, as the end of a refusal
    let value = tenths(height);
    if value < 0.0 { return ""; }
    let text = plain(height);
    if kind(typ, "mode") == "configurable" { return near_configurable(typ, size, text); }
    if listed(heights(typ, size), text) { return order(typ, size, text); }
    if kind(typ, "series") != "standard" { return ""; }
    if in_span(size, value) { return order(typ + "H", size, text); }
    ""
}
fn size_problem(typ, size, height, name) {
    let text = name + ": D " + size + " mm is not listed for ";
    text += typ + " " + page();
    text += "; listed: " + spelled(sizes(typ));
    if kind(typ, "series") != "dowel" { return text; }
    if table("standard", size, "h_min") == () { return text; }
    let base = typ.sub_string(0, typ.len() - 1);
    if tenths(height) < 0.0 { return text; }
    let short = plain(height);
    if !listed(heights(base, size), short) { return text; }
    text += "; without dowel hole order " + base;
    text + size + "-" + short
}
fn configurable_problem(typ, size, height, name) {
    let value = tenths(height);
    if value < 0.0 {
        let text = name + ": H " + height;
        return text + " is not a height in 0.1 mm steps, such as 25 or 25.6 " + page();
    }
    if in_span(size, value) { return ""; }
    let text = name + ": H must be from ";
    text += cell(size, "h_min") + " to ";
    text += cell(size, "h_max") + " mm for ";
    text += typ + size + " " + page();
    text + near(typ, size, height)
}
fn parentheses_problem(typ, size, height, name) {
    let text = name + ": H " + height;
    text += " mm is printed in parentheses, for the types without dowel hole only ";
    text += page();
    text + order(typ.sub_string(0, typ.len() - 1), size, height)
}
fn no_list_problem(typ, size, height, name) {
    let text = name + ": no selectable H is printed for D ";
    text += size + "; " + typ;
    text += "H" + size;
    text += " takes " + cell(size, "h_min");
    text += " to " + cell(size, "h_max");
    text += " mm " + page();
    text + near(typ, size, height)
}
fn listed_problem(typ, size, height, name) {
    let offered = heights(typ, size);
    if listed(offered, height) { return ""; }
    if kind(typ, "series") == "dowel" {
        if listed(optional(size, "heights_no_dowel"), height) { return parentheses_problem(typ, size, height, name); }
    }
    if offered.len() == 0 { return no_list_problem(typ, size, height, name); }
    let text = name + ": H " + height + " mm is not listed for ";
    text += typ + size + " " + page();
    text += "; listed: " + spelled(offered);
    text + near(typ, size, height)
}
// Why the catalog does not offer the code, or "" when it does.
fn problem(typ, size, height) {
    let name = typ + size + "-" + height;
    if !listed(sizes(typ), size) { return size_problem(typ, size, height, name); }
    if kind(typ, "mode") == "configurable" { return configurable_problem(typ, size, height, name); }
    listed_problem(typ, size, height, name)
}
fn pieces(rest) {                       // [D, height] of 25-30; () when it is not written like that
    let parts = rest.split("-");
    if parts.len() != 2 || !digits(parts[0]) { return (); }
    let height = parts[1];
    if height == "" || height.starts_with(".") { return (); }
    for c in height.split("") {
        if c != "" && !("0123456789.".contains(c)) { return (); }
    }
    [parts[0], height]
}
fn is_code(typ, rest) {
    let parts = pieces(rest);
    if parts == () { return false; }
    problem(typ, parts[0], parts[1]) == ""
}
fn sample_height(typ, size) {
    if kind(typ, "series") == "wide" { return printed(table("wide", size, "heights"))[0]; }
    if kind(typ, "mode") == "configurable" { return optional(size, "heights")[0]; }
    heights(typ, size)[0]
}
fn suggest(typ, rest) {                 // names every real code with one more hyphen; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i) + "-";
        code += rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last != "" {
        if names != "" { names += " or "; }
        refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
    }
    let size = sizes(typ)[0];
    let text = typ + rest + ": expected a code like ";
    text += typ + size + "-";
    text += sample_height(typ, size);
    refuse("invalid", text + ": type, D, then - and H as printed " + page());
}
fn unlisted(typ) {
    let text = typ + " is not a printed type: ";
    text += table("not_printed_types", typ, "reason") + "; nearest: ";
    text += table("not_printed_types", typ, "nearest") + " (2019 US catalog p.";
    refuse("invalid", text + table("not_printed_types", typ, "page").to_string() + ")");
}
fn letters(rest) {                      // what follows the type before D begins: KH of KH8-20
    let text = "";
    for c in rest.split("") {
        if c == "" { continue; }
        if "0123456789".contains(c) { break; }
        text += c;
    }
    text
}
fn known_type(typ, rest) {              // SHTB with K8-20 is SHTBK, which the page prints, or a type it does not print
    let more = letters(rest);
    if more == "" { return; }
    if table("not_printed_types", typ + more, "reason") != () { unlisted(typ + more); }
    let text = "`" + typ + rest;
    refuse("invalid", text + "` is not a MISUMI T-shaped set screw shaft supports ordering code");
}
fn row_name(series, size) {
    if series == "dowel" { return "K" + size; }
    if series == "wide" { return "W" + size; }
    size
}
fn description(number) {
    let text = "MISUMI " + number + " T-shaped shaft support with set screw, 2019 US catalog p.306. ";
    text += "The set screw thread is cosmetic on a bore of tap drill size that runs into the shaft bore. Screws are not included.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let rest = "";
    if fields.joined != () { rest = fields.joined.to_string(); }
    else { rest = fields.d_code.to_string() + "-"; rest += fields.h_code.to_string(); }
    rest = rest.to_upper();
    let typ = fields.part_type.to_string();
    known_type(typ, rest);
    let parts = pieces(rest);
    if parts == () { suggest(typ, rest); }
    let wrong = problem(typ, parts[0], parts[1]);
    if wrong != "" { refuse("invalid", wrong); }

    let size = parts[0];
    let height = plain(parts[1]);
    let number = typ + size + "-" + height;
    let params = #{ part_type: typ, d_code: size, h_code: height, height: parse_float(height) };
    let props = #{ part_number: number, material: kind(typ, "material"), surface: kind(typ, "surface") };
    props.accessories = kind(typ, "accessories") + ", not modeled";
    props.description = description(number);
    #{ configuration: row_name(kind(typ, "series"), size), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, d_code: parameters.d_code, h_code: parameters.h_code }
}
