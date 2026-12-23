// MISUMI threaded stopper blocks, L-shaped parallel mounting type: MISUMI 2019 US catalog p.1700. The checker gives the same words (src/catalogue.py).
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
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn digits(text) {
    if text == "" || text.len() > 3 { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn known() { ["AJLSTTM", "AJLSTTS", "AJLCTYS", "AJLTTM", "AJLTTS", "AJLSTT", "AJLTT", "AJLNM", "AJLNS", "AJLSS", "AJLN", "AJLS"] }
fn split_type(whole) {                   // [type, rest] of the longest type name the text starts with; () when it starts with none
    for name in known() {
        if !whole.starts_with(name) { continue; }
        let rest = whole.sub_string(name.len());
        if rest.len() > 1 && " -_/.".contains(rest.sub_string(0, 1)) { rest = rest.sub_string(1); }
        return [name, rest];
    }
    ()
}
fn page_of(typ) { "(2019 US catalog p." + cell("types", typ, "page") + ")" }
fn pieces(rest) {                       // [M, H] of 5-15; () when it is not written like that
    let parts = rest.split("-");
    if parts.len() != 2 || !digits(parts[0]) || !digits(parts[1]) { return (); }
    parts
}
// Why the catalog does not offer the code, or "".
fn problem(typ, parts) {
    let m = parts[0];
    let h = parts[1];
    let name = typ + m;
    name += "-" + h;
    let sizes = table("lists", "m", "items");
    if !listed(sizes, m) {
        let text = name + ": M" + m;
        text += " is not listed " + page_of(typ);
        return text + "; listed: " + spelled(sizes);
    }
    let heights = table("sizes", m, "heights");
    if !listed(heights, h) {
        let text = name + ": H " + h;
        text += " mm is not offered for M" + m;
        text += " " + page_of(typ);
        return text + "; printed: " + spelled(heights);
    }
    ""
}
fn is_code(whole) {
    let found = split_type(whole);
    if found == () { return false; }
    if table("unlisted", found[0], "message") != () { return false; }
    let parts = pieces(found[1]);
    if parts == () { return false; }
    problem(found[0], parts) == ""
}
fn zero_led(text) {
    for i in 1..10 { if text.contains("-0" + i.to_string()) { return true; } }
    text.contains("-00")
}
fn suggest(typ, rest) {                  // the code lacks a hyphen: names every real code with one more; always refuses
    let whole = typ + rest;
    let names = "";
    let last = "";
    for i in 1..whole.len() {
        if whole.sub_string(i - 1, 1) == "-" || whole.sub_string(i, 1) == "-" { continue; }
        let code = whole.sub_string(0, i);
        code += "-" + whole.sub_string(i);
        if zero_led(code) || !is_code(code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = code;
    }
    if last == "" { refuse("invalid", "`" + whole + "` is not a MISUMI threaded stopper block ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", whole + ": did you mean " + names + last + "?");
}
fn description(number, typ) {
    let text = "MISUMI " + number + " threaded stopper block, L-shaped parallel mounting type, 2019 US catalog p.";
    text += cell("types", typ, "page") + ". ";
    text += "Threads are cosmetic on bores of tap drill size. The inside corner is drawn R2, the largest the page allows.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn reply(typ, parts) {
    let m = parts[0];
    let h = parts[1];
    let number = typ + m;
    number += "-" + h;
    let fine = cell("types", typ, "thread") == "fine";
    let row = m;
    if fine { row += "F"; }
    let params = #{ part_type: typ, m_code: m, h_code: h, h_face: parse_float(h) };
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface") };
    props.description = description(number, typ);
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, m_code: parameters.m_code, h_code: parameters.h_code }
}
fn resolve(fields) {
    let lead = "";
    if fields.unlisted_type != () { lead = fields.unlisted_type.to_string(); }
    else { lead = fields.part_type.to_string(); }
    let tail = "";
    if fields.joined != () { tail = fields.joined.to_string(); }
    else {
        tail = fields.m_code.to_string();
        tail += "-" + fields.h_code.to_string();
    }
    let whole = lead + tail;
    let found = split_type(whole.to_upper());
    if found == () { refuse("invalid", "`" + whole + "` is not a MISUMI threaded stopper block ordering code"); }
    let typ = found[0];
    let rest = found[1];
    let reason = table("unlisted", typ, "message");
    if reason != () {
        let text = typ + rest;
        refuse("invalid", text + ": " + reason.to_string());
    }
    let parts = pieces(rest);
    if parts == () { suggest(typ, rest); }
    let wrong = problem(typ, parts);
    if wrong != "" { refuse("invalid", wrong); }
    reply(typ, parts)
}
