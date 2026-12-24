// JZB straight oil-free polyacetal bushings: MISUMI 2019 US catalog p.463, one row per printed d.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    // Numeric table cells already carry a number; preserve its runtime type.
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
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
fn page_note() { "(2019 US catalog p.463)" }
fn plain(text) {                        // digits, and at most points after the first digit
    if text == "" || text.starts_with(".") { return false; }
    for c in text.split("") { if c != "" && !("0123456789.".contains(c)) { return false; } }
    true
}
fn clash(name, typ, d) {
    let text = name + ": the page contradicts itself " + page_note();
    text += ": the L column lists " + table("conflicts", name, "column");
    text += " for d " + d + " mm, the Available Types table of ";
    text += typ + " marks " + table("conflicts", name, "dots");
    text + "; offered: " + spelled(table("lists", "d" + d, "items"))
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, d, length) {
    let name = typ + d + "-" + length;
    let lengths = table("lists", "d" + d, "items");
    if lengths == () {
        let text = name + ": d " + d + " mm is not listed ";
        text += page_note() + "; listed: ";
        return text + spelled(table("lists", "bores", "items"));
    }
    if table("conflicts", name, "column") != () { return clash(name, typ, d); }
    if !listed(lengths, length) {
        let text = name + ": L " + length + " mm is not offered for ";
        text += typ + d + " " + page_note();
        text += "; listed: " + spelled(lengths);
        if !listed(table("lists", "other" + d, "items"), length) { return text; }
        let other = if typ == "JZB" { "JZF" } else { "JZB" };
        text += "; " + other + d;
        return text + "-" + length + " is listed";
    }
    ""
}
fn missing_length(typ, d) {
    let text = typ + d + ": the length L is missing " + page_note();
    text += "; listed for d " + d + " mm: ";
    refuse("invalid", text + spelled(table("lists", "d" + d, "items")));
}
fn is_code(typ, rest) {                 // rest: <d>-<L>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 2 { return false; }
    if !plain(parts[0]) || !plain(parts[1]) { return false; }
    problem(typ, parts[0], parts[1]) == ""
}
fn suggest(typ, rest) {                 // names every real code with one more hyphen; always refuses
    if listed(table("lists", "bores", "items"), rest) { missing_length(typ, rest); }
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI JZB and JZF oil-free polyacetal bushings ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn digits(text) {                       // a text field takes letters too
    for c in text.split("") {
        if c != "" && !"0123456789".contains(c) { return false; }
    }
    true
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let d = fields.d_code.to_string();
    let length = fields.length_code.to_string();
    if !plain(length) || !digits(d) { suggest(typ, d + "-" + length); }
    let wrong = problem(typ, d, length);
    if wrong != "" { refuse("invalid", wrong); }

    let number = typ + d + "-" + length;
    let desc = "MISUMI " + number + " oil-free polyacetal bushing, 2019 US catalog p.463.";
    desc += " The bore and the outside diameter are drawn at the middle of their printed limits, the bore as it is after the bushing is pressed into its housing (the page prints no other).";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, d_code: d, length_code: length, length: parse_float(length) };
    let short = table("lists", "a" + d + "-" + length, "items");     // the codes whose a differs from their row
    params.lead = if short == () { tnum("lists", "a" + d, "items") } else { tnum("lists", "a" + d + "-" + length, "items") };
    let props = #{ part_number: number, material: "polyacetal resin with lubricant and special filler", description: desc };
    #{ configuration: d, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, d_code: parameters.d_code, length_code: parameters.length_code }
}
