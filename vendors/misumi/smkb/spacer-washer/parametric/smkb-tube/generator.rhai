// MISUMI small spacers SMKB and thin-walled metal collars TASC: MISUMI 2019 US catalog p.2321. Sizes are compared in tenths of a millimeter.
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
fn on_grid(value, key) {
    if value < tnum("ranges", key, "lo").to_int() || value > tnum("ranges", key, "hi").to_int() { return false; }
    rem(value - tnum("ranges", key, "lo").to_int(), tnum("ranges", key, "step").to_int()) == 0
}
fn read_smkb(typ, parts, text) {
    if parts.len() != 2 { return not_a_code(text); }
    let size = parts[0];
    if !has(items("smkb"), size) {
        let message = text + ": SMKB No. " + size + " is not listed (2019 US catalog p.2321); listed: ";
        return bad(message + spelled(items("smkb")));
    }
    let offered = table("smkb", size, "lengths").to_string().split("|");
    let value = tenths(parts[1]);
    if value < 0 || !has(offered, shown(value)) {
        let message = text + ": L " + parts[1] + " mm is not offered for SMKB" + size;
        message += " (2019 US catalog p.2321); offered: " + spelled(offered);
        return bad(message);
    }
    let rest = size + "-" + shown(value);
    #{ error: "", row: "SMKB-" + size, rest: rest, length: value.to_float() / 10.0 }
}
fn read_tasc(typ, parts, text) {
    if parts.len() != 3 { return not_a_code(text); }
    let v = parts[0];
    let t = parts[1];
    if !has(items("tasc"), v) {
        let message = text + ": TASC V " + v + " is not listed (2019 US catalog p.2321); listed: ";
        return bad(message + spelled(items("tasc")));
    }
    if t != "0.5" && t != "1" {
        return bad(text + ": TASC t " + t + " is not listed (2019 US catalog p.2321); listed: 0.5, 1");
    }
    let value = tenths(parts[2]);
    if value < 0 || !on_grid(value, "tasc_L") {
        let message = text + ": L " + parts[2] + " mm is not a TASC length: ";
        return bad(message + "3.0 to 20.0 mm in 0.5 mm steps (2019 US catalog p.2321)");
    }
    let rest = v + "-" + t + "-" + one_decimal(value);
    #{ error: "", row: "TASC-" + v + "-" + t, rest: rest, length: value.to_float() / 10.0 }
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
    if family == "smkb" { return read_smkb(typ, parts, text); }
    read_tasc(typ, parts, text)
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
    let kind = " spacer";
    let note = " No chamfer is printed.";
    if typ == "TASC" {
        kind = " thin-walled metal collar";
        note = " D and V are drawn at the middle of their printed limits; the edges are drawn sharp (C0.2 or less).";
    }
    let desc = "MISUMI " + number + kind + ", 2019 US catalog p.2321." + note;
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: number, material: material, surface: surface, description: desc };
    #{ configuration: part.row, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.code_rest }
}
