// Clamping screws, angle, non-reverse and serration types (FSM, FSU, FSMB, FSUB, FSMG, FSUG): MISUMI 2019 US catalog pp.1716 and 1717. The checker gives the same words (src/catalogue.py).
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
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn spelled(items, prefix) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += prefix + item;
    }
    text
}
fn digits(text, longest) {
    if text == "" || text.len() > longest { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn is_length(text) {                    // 16 or 10.5
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0], 3) { return false; }
    if parts.len() == 1 { return true; }
    digits(parts[1], 2)
}
fn known() { ["FSMB", "FSMG", "FSUB", "FSUG", "FSM", "FSU"] }                  // longest names first
fn split_type(whole) {                  // [type, rest] of the longest type name the text starts with; () when it starts with none
    for name in known() {
        if !whole.starts_with(name) { continue; }
        let rest = whole.sub_string(name.len());
        if rest.len() > 1 && " -_/.".contains(rest.sub_string(0, 1)) { rest = rest.sub_string(1); }
        return [name, rest];
    }
    ()
}
fn pieces(rest) {                       // [M, L] of 4-10.5; () when it is not written like that
    let parts = rest.split("-");
    if parts.len() != 2 || !digits(parts[0], 2) || !is_length(parts[1]) { return (); }
    parts
}
fn page_of(typ) { "(2019 US catalog p." + cell("types", typ, "page") + ")" }
fn offered(typ, size, length) {
    let items = table("lengths", typ + "-" + size, "items");
    if items == () { return false; }
    listed(items, length)
}
fn near(typ, size, length) {            // the types beside it on the page that have this very M and L
    let others = table("types", typ, "near");
    if others == () { return ""; }
    let found = "";
    for other in others.to_string().split("|") {
        if !offered(other, size, length) { continue; }
        if found != "" { found += ", "; }
        found += other + size;
        found += "-" + length;
    }
    if found == "" { return ""; }
    "; the page offers " + found
}
// Why the page does not offer the code, or "" when it does.
fn problem(typ, size, length) {
    if offered(typ, size, length) { return ""; }
    let text = typ + size;
    text += "-" + length;
    let sizes = cell("types", typ, "sizes");
    if !listed(sizes, size) {
        text += ": " + typ;
        text += " is not offered in M" + size;
        text += " " + page_of(typ);
        text += "; offered: " + spelled(sizes, "M");
        return text + near(typ, size, length);
    }
    let items = cell("lengths", typ + "-" + size, "items");
    text += ": L " + length;
    text += " mm is not a listed length for " + typ + size;
    text += " " + page_of(typ);
    text += "; listed: " + spelled(items, "");
    text + near(typ, size, length)
}
fn is_code(whole) {
    let found = split_type(whole);
    if found == () { return false; }
    let parts = pieces(found[1]);
    if parts == () { return false; }
    offered(found[0], parts[0], parts[1])
}
fn zero_led(text) {
    for i in 0..10 { if text.contains("-0" + i.to_string()) { return true; } }
    false
}
fn suggest(whole) {                     // a hyphen is missing: names every real code with one more; always refuses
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
    if last == "" { refuse("invalid", "`" + whole + "` is not a MISUMI clamping screw ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", whole + ": did you mean " + names + last + "?");
}
fn description(number, typ) {
    let text = "MISUMI " + number;
    text += " " + cell("types", typ, "name");
    text += ", 2019 US catalog p." + cell("types", typ, "page");
    text += ". L runs to the flat of the ball, on the serration types to the tooth roots; teeth and tilt are not modeled, the thread is a plain cylinder at M, pitch not printed.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn row_of(typ, size, length) {          // the L marked with an asterisk has the socket depth in parentheses: a row of its own
    let row = cell("types", typ, "group") + "-" + "M" + size;
    let special = table("lengths", typ + "-" + size, "short");
    if special != () && listed(special, length) { row += "-short"; }
    row
}
fn reply(typ, size, length) {
    let number = typ + size;
    number += "-" + length;
    let params = #{ part_type: typ, size_code: size, length_code: length };
    params.length = parse_float(length);
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface") };
    props.tip_material = cell("types", typ, "tip_material");
    props.description = description(number, typ);
    #{ configuration: row_of(typ, size, length), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length_code: parameters.length_code }
}
fn resolve(fields) {
    let whole = fields.part_type.to_string();
    if fields.joined != () { whole += fields.joined.to_string(); }
    else {
        whole += fields.size_code.to_string();
        whole += "-" + fields.length_code.to_string();
    }
    whole = whole.to_upper();
    let found = split_type(whole);
    if found == () { refuse("invalid", "`" + whole + "` is not a MISUMI clamping screw ordering code"); }
    let typ = found[0];
    let parts = pieces(found[1]);
    if parts == () { suggest(typ + found[1]); }
    let wrong = problem(typ, parts[0], parts[1]);
    if wrong != "" { refuse("invalid", wrong); }
    reply(typ, parts[0], parts[1])
}
