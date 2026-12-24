// MISUMI hollow collars SGP and STPG: MISUMI 2019 US catalog p.2321. Sizes are compared in tenths of a millimeter.
fn tnum(tbl, row, col) {                // a number of a table; a missing one is refused by name
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    value.to_float()
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn tenths(text) {                       // tenths of a size written as 15 or 15.5, else -1
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) || parts[0].len() > 4 { return -1; }
    if parts[0].len() > 1 && parts[0].starts_with("0") { return -1; }
    let value = 10 * parse_int(parts[0]);
    if parts.len() == 1 { return value; }
    if !digits(parts[1]) || parts[1].len() != 1 { return -1; }
    value + parse_int(parts[1])
}
fn rem(a, b) { a - b * (a / b) }
fn shown(value) {
    let text = (value / 10).to_string();
    let tenth = rem(value, 10);
    if tenth != 0 { text += "." + tenth.to_string(); }
    text
}
fn one_decimal(value) {
    let text = (value / 10).to_string();
    text += "." + rem(value, 10).to_string();
    text
}
fn items(key) { table("lists", key, "items").to_string().split("|") }
fn has(list, wanted) {
    for item in list { if item == wanted { return true; } }
    false
}
fn spelled(list) {
    let text = "";
    for item in list {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn bad(text) { #{ error: text, loose: false } }
fn not_a_code(text) {
    let message = "`" + text + "` is not a MISUMI spacers, collars and washers ordering code";
    #{ error: message, loose: true }
}
fn read_hollow(typ, parts, text) {
    if parts.len() < 2 || parts.len() > 3 { return not_a_code(text); }
    let size = parts[0];
    let alt = "";
    if parts.len() == 3 { alt = parts[2]; }
    if !has(items("hollow"), size) {
        let message = text + ": " + typ + " No. " + size + " is not listed (2019 US catalog p.2321); listed: ";
        return bad(message + spelled(items("hollow")));
    }
    let value = tenths(parts[1]);
    let low = tnum("hollow", size, "l_min").to_int();
    let high = tnum("hollow", size, "l_max").to_int();
    if value < 0 || value < 10 * low || value > 10 * high || rem(value, 5) != 0 {
        let message = text + ": L " + parts[1] + " mm is not a length of " + typ + size + ": ";
        message += low.to_string() + ".0 to " + high.to_string() + ".0 mm in 0.5 mm steps (2019 US catalog p.2321)";
        return bad(message);
    }
    if parts.len() == 3 && alt != "LKC" {
        return bad(text + ": alteration " + alt + " is not printed; printed: LKC (2019 US catalog p.2321)");
    }
    let rest = size + "-" + one_decimal(value);
    if alt != "" { rest += "-LKC"; }
    let row = size + "-" + table("types", typ, "column");
    #{ error: "", row: row, rest: rest, length: value.to_float() / 10.0 }
}
// Reads the code without refusing: #{ error, loose } or the row and the values. The checker gives the same words (src/catalogue.py).
fn read(code) {
    let typ = "";
    for name in items("types") {
        if code.starts_with(name) { typ = name; break; }
    }
    if typ == "" { return not_a_code(code); }
    let tail = code.sub_string(typ.len());
    if tail.starts_with("-") { tail = tail.sub_string(1); }
    let text = typ + tail;
    let parts = tail.split("-");
    let family = table("types", typ, "family");
    read_hollow(typ, parts, text)
}
fn starts_zero(text) {                  // a part that begins with 0 and a further digit: never suggested
    for part in text.split("-") {
        if part.len() > 1 && part.starts_with("0") && digits(part.sub_string(1, 1)) { return true; }
    }
    false
}
fn suggest(code) {                      // the codes that one more hyphen makes of `code`, written out, or ""
    let names = "";
    let last = "";
    for i in 1..code.len() {
        if code.sub_string(i - 1, 1) == "-" || code.sub_string(i, 1) == "-" { continue; }
        let candidate = code.sub_string(0, i) + "-" + code.sub_string(i);
        if starts_zero(candidate) || read(candidate).error != "" { continue; }
        if last != "" {
            if names != "" { names += ", "; }
            names += last;
        }
        last = candidate;
    }
    if last == "" { return ""; }
    if names != "" { names += " or "; }
    code + ": did you mean " + names + last + "?"
}
fn checked(code) {
    let part = read(code);
    if part.error == "" { return part; }
    if part.loose {
        let near = suggest(code);
        if near != "" { refuse("invalid", near); }
    }
    refuse("invalid", part.error);
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let part = checked(typ + fields.rest.to_string().to_upper());
    let number = typ + part.rest;
    let material = table("types", typ, "material");
    let surface = table("types", typ, "surface");
    let params = #{ part_type: typ, code_rest: part.rest, length: part.length };
    let tolerance = "L +/-0.2";
    if part.rest.ends_with("-LKC") { tolerance = "L +/-0.05"; }
    let desc = "MISUMI " + number + " hollow collar, 2019 US catalog p.2321.";
    desc += " The weld seam inside the bore is not drawn.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: number, material: material, surface: surface, l_tolerance: tolerance, description: desc };
    #{ configuration: part.row, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.code_rest }
}
