// Work guides, height adjusting type (WGDLJ, WGDLN, WGDLNE): MISUMI 2019 US catalog p.1725. The checker gives the same words (src/catalogue.py).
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
    for item in items.to_string().split("|") {
        if item == wanted { return true; }
    }
    false
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn digits(text, longest) {
    if text == "" || text.len() > longest { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn is_number(text) {                    // 20 or 20.5, no leading zero
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0], 3) || parts[0].starts_with("0") { return false; }
    if parts.len() == 1 { return true; }
    digits(parts[1], 2)
}
fn known() { ["WGDLNE", "WGDLJ", "WGDLN"] }                  // longest names first
fn split_type(whole) {                  // [type, rest] of the longest type name the text starts with; () when it starts with none
    for name in known() {
        if !whole.starts_with(name) { continue; }
        let rest = whole.sub_string(name.len());
        return [name, rest];
    }
    ()
}
fn pieces(rest) {                       // [A, H, T] of -40-10-20; () when it is not written like that
    let parts = rest.split("-");
    if parts.len() != 4 || parts[0] != "" { return (); }
    parts.remove(0);
    for part in parts { if !is_number(part) { return (); } }
    parts
}
fn page_of(typ) { "(2019 US catalog p." + cell("types", typ, "page") + ")" }
fn code_of(typ, parts) {
    let text = typ + "-" + parts[0];
    text += "-" + parts[1];
    text + "-" + parts[2]
}
fn within(key, letter, text) {          // a whole number inside the printed range
    if text.contains(".") { return false; }
    let value = parse_int(text);
    let least = cell("sizes", key, letter + "_min");
    let most = cell("sizes", key, letter + "_max");
    value >= parse_int(least) && value <= parse_int(most)
}
fn range_text(key, letter) {
    let text = cell("sizes", key, letter + "_min");
    text += " to " + cell("sizes", key, letter + "_max");
    text + " mm in 1 mm steps"
}
fn offered(typ, parts) {
    if !listed(cell("types", typ, "listed"), parts[0]) { return false; }
    within(parts[0], "h", parts[1]) && within(parts[0], "t", parts[2])
}
// Why the page does not offer the code, or "" when it does.
fn problem(typ, parts) {
    if offered(typ, parts) { return ""; }
    let text = code_of(typ, parts);
    let items = cell("types", typ, "listed");
    if !listed(items, parts[0]) {
        text += ": A " + parts[0];
        text += " mm is not listed for " + typ;
        text += " " + page_of(typ);
        return text + "; listed: " + spelled(items);
    }
    let i = if within(parts[0], "h", parts[1]) { 2 } else { 1 };
    let letter = if i == 1 { "H" } else { "T" };
    text += ": " + letter;
    text += " " + parts[i];
    text += " mm is not offered for " + typ;
    text += " with A " + parts[0];
    text += " " + page_of(typ);
    text + "; offered: " + range_text(parts[0], letter.to_lower())
}
fn is_code(whole) {
    let found = split_type(whole);
    if found == () { return false; }
    let parts = pieces(found[1]);
    if parts == () { return false; }
    offered(found[0], parts)
}
fn suggest(whole) {                     // a hyphen is missing: names every real code with one more; always refuses
    let names = "";
    let last = "";
    for i in 1..whole.len() {
        if whole.sub_string(i - 1, 1) == "-" || whole.sub_string(i, 1) == "-" { continue; }
        let code = whole.sub_string(0, i);
        code += "-" + whole.sub_string(i);
        if !is_code(code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = code;
    }
    if last == "" { refuse("invalid", "`" + whole + "` is not a MISUMI work guide ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", whole + ": did you mean " + names + last + "?");
}
fn description(number, typ) {
    let text = "MISUMI " + number;
    text += " " + cell("types", typ, "name");
    text += ", 2019 US catalog p." + cell("types", typ, "page");
    text += ". The round relief drawn in the inner corner has no printed size and is left out; the inside corners (R2 or less) are sharp.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn reply(typ, parts) {
    let number = code_of(typ, parts);
    let params = #{ part_type: typ, a_code: parts[0], h_code: parts[1], t_code: parts[2] };
    params.a_len = parse_float(parts[0]);
    params.height = parse_float(parts[1]);
    params.thick = parse_float(parts[2]);
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface") };
    props.hardness = cell("types", typ, "hardness");
    props.description = description(number, typ);
    #{ configuration: parts[0], parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let after = parameters.a_code + "-" + parameters.h_code + "-" + parameters.t_code;
    #{ part_type: parameters.part_type, after: after }
}
fn resolve(fields) {
    let whole = fields.part_type.to_string();
    if fields.after != () { whole += "-" + fields.after.to_string(); }
    else { whole += fields.joined.to_string(); }
    whole = whole.to_upper();
    let found = split_type(whole);
    if found == () { refuse("invalid", "`" + whole + "` is not a MISUMI work guide ordering code"); }
    let parts = pieces(found[1]);
    if parts == () { suggest(whole); }
    let wrong = problem(found[0], parts);
    if wrong != "" { refuse("invalid", wrong); }
    reply(found[0], parts)
}
