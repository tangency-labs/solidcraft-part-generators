// MISUMI open end and long timing belts, 2019 US catalog pp.1444-1445. The checker reads the codes the same way (src/catalogue.py).
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () || value.to_string() == "" {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn has(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn num(value) {                          // a table cell, as a number
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
// <belt type><width code>-<teeth>; () when the text is not written this way
fn split_code(rest) {
    let parts = rest.split("-");
    if parts.len() != 2 { return (); }
    let head = parts[0];
    let teeth = parts[1];
    if head.len() < 4 || !digits(teeth) || teeth.starts_with("0") || teeth.len() > 5 { return (); }
    let belt = head.sub_string(0, head.len() - 3);
    let width = head.sub_string(head.len() - 3);
    let known = "XL|L|H|S3M|S5M|S8M|P5M|P8M|T5|T10|AT5|AT10";
    if !has(known, belt) || !digits(width) { return (); }
    #{ belt: belt, width: width, teeth: teeth }
}
fn page_of(series) {
    if series == "long" { return "1444"; }
    "1445"
}
// Why the catalog does not offer the belt, or "" when it does
fn reason(maker, belt, width, teeth) {
    let series = table("types", maker, "series").to_string();
    let column = table("types", maker, "column").to_string();
    let belts = table("types", maker, "belts");
    let name = maker + "-" + belt;
    name += width + "-" + teeth;
    let page = "(2019 US catalog p." + page_of(series) + ")";
    if !has(belts, belt) {
        let text = name + ": " + maker + " is not offered for ";
        text += belt + " " + page;
        text += "; offered: " + spelled(belts);
        if maker == "LTBR" && belt == "H" {
            text += ". The part number example LTBR-H200-300 on that page disagrees with the table, which prints no dot for it";
        }
        return text;
    }
    let row = series + "-" + belt;
    let listed = table("listed", row, "codes");
    if !has(listed, width) {
        let text = name + ": " + belt + " has no width ";
        text += width + " " + page;
        return text + "; listed: " + spelled(listed);
    }
    let key = belt + width;
    if table("widths", key, column).to_string() != "yes" {
        let text = name + ": the page prints no " + column;
        text += " tension for " + key;
        text += ", only a dash, and nothing else on it shows that width in ";
        text += column + ", so it is not offered " + page;
        if column == "rubber" && belt == "H" { text += "; it prints a rubber unit mass for H, but no rubber width"; }
        return text;
    }
    let low = table("profiles", row, "teeth_min");
    let high = table("profiles", row, "teeth_max");
    let count = parse_int(teeth);
    if count >= num(low) && count <= num(high) { return ""; }
    let text = name + ": " + belt + " takes " + low;
    text += " to " + high + " teeth " + page;
    text
}
// reason(), with the type of the same material that does offer the belt; () when the text is not written as a code
fn problem(maker, rest) {
    let code = split_code(rest);
    if code == () { return (); }
    let message = reason(maker, code.belt, code.width, code.teeth);
    if message == "" || has(table("types", maker, "belts"), code.belt) { return message; }
    let siblings = table("types", maker, "siblings");
    if siblings == () { return message; }
    for other in siblings.to_string().split("|") {
        if other == "" { continue; }
        if reason(other, code.belt, code.width, code.teeth) != "" { continue; }
        let text = message + "; did you mean ";
        text += other + "-" + rest;
        return text + "?";
    }
    message
}
fn not_a_code(text) {
    refuse("invalid", "`" + text + "` is not a MISUMI open end or long timing belt ordering code");
}
fn suggest(maker, whole) {               // one hyphen is missing: names every real code with one more; always refuses
    let names = "";
    let last = "";
    let lead = maker + "-";
    for i in maker.len()..whole.len() {
        if whole.sub_string(i - 1, 1) == "-" || whole.sub_string(i, 1) == "-" { continue; }
        let code = whole.sub_string(0, i);
        code += "-" + whole.sub_string(i);
        if !code.starts_with(lead) { continue; }
        if problem(maker, code.sub_string(lead.len())) != "" { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = code;
    }
    if last == "" { not_a_code(whole); }
    if names != "" { names += " or "; }
    refuse("invalid", whole + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let maker = fields.maker.to_string().to_upper();
    if fields.joined != () { suggest(maker, maker + fields.joined.to_string().to_upper()); }
    let rest = fields.rest.to_string().to_upper();
    let wrong = problem(maker, rest);
    if wrong == () { suggest(maker, maker + "-" + rest); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(rest);
    let series = table("types", maker, "series").to_string();
    let row = series + "-" + code.belt;
    let key = code.belt + code.width;
    let height = table("profiles", row, "H");
    let soft = table("profiles", row, "H_pu");
    if table("types", maker, "column").to_string() == "polyurethane" && soft != () && soft.to_string() != "" { height = soft; }
    let length = parse_float(cell("profiles", row, "pitch")) * parse_int(code.teeth).to_float();
    let number = maker + "-" + rest;
    let material = table("types", maker, "material").to_string();
    let desc = "MISUMI " + number + " timing belt, 2019 US catalog p." + page_of(series);
    desc += ". Overall length teeth x pitch, printed width and total thickness H; drawn as a straight solid strip, ";
    desc += "teeth, core wire and joint are not modeled. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ maker: maker, belt: code.belt, width: code.width, teeth: code.teeth, belt_len: length, belt_h: num(height) };
    let props = #{ part_number: number, material: material, description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let rest = parameters.belt.to_string() + parameters.width.to_string();
    rest += "-" + parameters.teeth.to_string();
    #{ maker: parameters.maker.to_string(), rest: rest }
}
