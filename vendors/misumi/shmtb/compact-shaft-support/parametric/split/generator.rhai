// MISUMI compact machined shaft supports, split type, two halves, 2019 US catalog p.311. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.311)" }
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
fn sizes(typ) { printed(table("design", kind(typ, "series"), "value")) }
fn cells(name, size, column) {
    let value = table(name, size, column);
    if value == () { return []; }
    printed(value)
}
fn without_parentheses(size) {
    let bracketed = cells("standard", size, "heights_no_dowel");
    let out = [];
    for item in cells("standard", size, "heights") {
        if !listed(bracketed, item) { out.push(item); }
    }
    out
}
fn heights(typ, size) {
    let series = kind(typ, "series");
    if series == "wide" { return cells("wide", size, "heights"); }
    if series == "dowel" { return without_parentheses(size); }
    cells("standard", size, "heights")
}
fn plain(text) {                        // 25.0 as 25
    let parts = text.split(".");
    if parts.len() != 2 || parts[1] != "0" { return text; }
    if !digits(parts[0]) || parts[0].starts_with("0") { return text; }
    parts[0]
}
fn without_dowel(typ, size, height) {   // the end of a refusal of a dowel hole size that exists without the hole
    let base = typ.sub_string(0, typ.len() - 1);
    let short = plain(height);
    if !listed(cells("standard", size, "heights"), short) { return ""; }
    "; without dowel hole order " + base + size + "-" + short
}
fn size_problem(typ, size, height, name) {
    let text = name + ": D " + size + " mm is not listed for ";
    text += typ + " " + page();
    text += "; listed: " + spelled(sizes(typ));
    if kind(typ, "series") != "dowel" { return text; }
    text + without_dowel(typ, size, height)
}
fn parentheses_problem(typ, size, height, name) {
    let text = name + ": H " + height;
    text += " mm is printed in parentheses, for the types without dowel hole only ";
    text += page();
    text + order(typ.sub_string(0, typ.len() - 1), size, plain(height))
}
fn order(typ, size, height) { "; order " + typ + size + "-" + height }
fn listed_problem(typ, size, height, name) {
    let offered = heights(typ, size);
    if listed(offered, height) { return ""; }
    if kind(typ, "series") == "dowel" {
        if listed(cells("standard", size, "heights_no_dowel"), plain(height)) { return parentheses_problem(typ, size, height, name); }
    }
    let text = name + ": H " + height + " mm is not listed for ";
    text += typ + size + " " + page();
    text += "; listed: " + spelled(offered);
    let short = plain(height);
    if listed(offered, short) { text += order(typ, size, short); }
    text
}
// Why the catalog does not offer the code, or "" when it does.
fn problem(typ, size, height) {
    let name = typ + size + "-" + height;
    if !listed(sizes(typ), size) { return size_problem(typ, size, height, name); }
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
    text += heights(typ, size)[0];
    refuse("invalid", text + ": type, D, then - and H as printed " + page());
}
fn unlisted(typ) {
    let text = typ + " is not a printed type: ";
    text += table("not_printed_types", typ, "reason") + "; nearest: ";
    text += table("not_printed_types", typ, "nearest") + " (2019 US catalog p.";
    refuse("invalid", text + table("not_printed_types", typ, "page").to_string() + ")");
}
fn letters(rest) {                      // what follows the type before D begins: K of K8-20
    let text = "";
    for c in rest.split("") {
        if c == "" { continue; }
        if !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(c)) { break; }
        text += c;
    }
    text
}
fn known_type(typ, rest) {
    let more = letters(rest);
    if table("not_printed_types", typ + more, "reason") != () { unlisted(typ + more); }
    if table("not_printed_types", typ, "reason") != () { unlisted(typ); }
    if more == "" { return; }
    let text = "`" + typ + rest;
    refuse("invalid", text + "` is not a MISUMI compact shaft supports ordering code");
}
fn row_name(series, size) {
    if series == "dowel" { return "K" + size; }
    if series == "wide" { return "W" + size; }
    size
}
fn description(number) {
    let text = "MISUMI " + number + " compact shaft support, split type, two halves, 2019 US catalog p.311. ";
    text += "The two halves are separate bodies. Mounting screws are not included. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    text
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
    let height = parts[1];
    let number = typ + size + "-" + height;
    let params = #{ part_type: typ, d_code: size, h_code: height, height: parse_float(height) };
    let props = #{ part_number: number, material: kind(typ, "material"), surface: kind(typ, "surface") };
    props.accessories = kind(typ, "accessories") + "";
    props.description = description(number);
    #{ configuration: row_name(kind(typ, "series"), size), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, d_code: parameters.d_code, h_code: parameters.h_code }
}
