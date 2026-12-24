// MISUMI large head shoulder screws MSBY with a knurled disk, 2019 US catalog p.2414.
// The words and the order of every refusal are the checker's (src/catalogue.py).
fn digits(text) {
    if text == "" { return false; }
    for letter in text.chars() {
        let one = letter.to_string();
        if !"0123456789".contains(one) { return false; }
    }
    true
}
fn whole(text) {
    if text.len() > 5 || (text.len() > 1 && text.starts_with("0")) { return false; }
    digits(text)
}
fn pieces(text, mark) {
    let parts = [];
    for part in text.split(mark) { parts.push(part); }
    parts
}
fn tenths(text) {                   // the number in tenths; -1 when it has more than one decimal
    let parts = pieces(text, ".");
    if parts.len() > 2 || !whole(parts[0]) { return -1; }
    let value = parse_int(parts[0]) * 10;
    if parts.len() == 1 { return value; }
    if parts[1].len() != 1 || !digits(parts[1]) { return -1; }
    value + parse_int(parts[1])
}
fn short(value) {                   // tenths as the catalog writes them: 30 or 30.5
    let text = (value / 10).to_string();
    let rest = value - value / 10 * 10;
    if rest != 0 { text += "." + rest.to_string(); }
    text
}
fn optional(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () { return ""; }
    value.to_string()
}
fn cell(tbl, key, column) {
    let value = optional(tbl, key, column);
    if value == "" {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value
}
fn joined(list, between) {
    let text = list[0];
    for i in 1..list.len() { text += between + list[i]; }
    text
}
fn list_of(tbl, key, column) {
    let text = optional(tbl, key, column);
    pieces(text, "|")
}
fn spelled(tbl, key, column) {
    let list = list_of(tbl, key, column);
    joined(list, ", ")
}
fn bad(message) { #{ message: message, unknown: false } }
fn unread(message) { #{ message: message, unknown: true } }
fn letters_end(text) {
    let at = 0;
    for letter in text.chars() {
        let one = letter.to_string();
        if "0123456789".contains(one) { return at; }
        at += 1;
    }
    at
}
fn page_of(typ) { " (2019 US catalog p." + cell("types", typ, "page") + ")" }
fn has_size(typ, d) {
    let listed = list_of("types", typ, "sizes");
    listed.contains(d)
}
fn no_size(typ, d) {
    let message = typ + d + ": the page lists no D" + d + " for " + typ;
    message += "; it is offered as D " + spelled("types", typ, "sizes");
    bad(message + page_of(typ))
}
fn listed_fault(text, typ, parts) {
    let page = page_of(typ);
    let usage = typ + " is ordered as " + typ + "<D>-<L>" + page;
    if parts.len() != 2 { return unread(usage); }
    if tenths(parts[0]) < 0 || tenths(parts[1]) < 0 { return unread(usage); }
    let d = parts[0];
    let length = parts[1];
    if !has_size(typ, d) { return no_size(typ, d); }
    let listed = list_of("lengths", typ + "-" + d, "offered");
    if listed.contains(length) { return (); }
    let message = text + ": " + length + " mm is not a listed L of ";
    bad(message + typ + d + page + "; listed: " + joined(listed, ", "))
}
// The first rule a whole code breaks; () when the generator makes it.
fn reading(text) {
    let at = letters_end(text);
    let typ = text.sub_string(0, at);
    let rest = text.sub_string(at);
    if table("types", typ, "family") == () || rest == "" { return bad("`" + text + "` is not a MISUMI shoulder screw ordering code"); }
    listed_fault(text, typ, pieces(rest, "-"))
}
fn leading_zero(code) {                // a number after a hyphen that starts with 0
    for j in 0..code.len() - 2 {
        if code.sub_string(j, 2) == "-0" && digits(code.sub_string(j + 2, 1)) { return true; }
    }
    false
}
fn split_code(text, i) {              // text with a hyphen before letter i; "" when there is one already
    let before = text.sub_string(i - 1, 1);
    let next = text.sub_string(i, 1);
    if before == "-" || next == "-" { return ""; }
    let code = text.sub_string(0, i) + "-" + text.sub_string(i);
    if leading_zero(code) || reading(code) != () { return ""; }
    code
}
fn suggest(text) {                    // one hyphen is missing: name the codes it stands for, when any
    let codes = [];
    for i in 1..text.len() {
        let code = split_code(text, i);
        if code != "" { codes.push(code); }
    }
    if codes.len() == 0 { return false; }
    let names = codes[0];
    let last = codes.len() - 1;
    for i in 1..codes.len() {
        let between = ", ";
        if i == last { between = " or "; }
        names += between + codes[i];
    }
    refuse("invalid", text + ": did you mean " + names + "?");
}
fn resolve(fields) {
    let head = fields.part_type.to_string().to_upper();
    let text = head + fields.rest.to_upper();
    let found = reading(text);
    if found != () {
        if found.unknown { suggest(text); }
        refuse("invalid", found.message);
    }
    let at = letters_end(text);
    let typ = text.sub_string(0, at);
    let rest = text.sub_string(at);
    let parts = pieces(rest, "-");
    let row = typ + "-" + parts[0];
    let number = typ + rest;
    let size = "M" + cell("sizes", row, "threads");
    size += " x " + cell("threads", size, "pitch");
    let limits = "e9 (" + cell("sizes", row, "e9") + ")";
    let desc = "MISUMI " + number + " large head shoulder screw, 2019 US catalog p." + cell("types", typ, "page");
    desc += ", thread " + size + ", shoulder tolerance " + limits + ".";
    desc += " The shoulder is drawn at its nominal diameter, the thread is cosmetic and the knurled disk is a plain disk of the printed diameter.";
    desc += " The necks beside the shoulder and the chamfers have no printed size and are left out.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, rest: rest, len_l: parts[1], f_len: cell("sizes", row, "F") };
    let props = #{ part_number: number, material: cell("types", typ, "material"), thread_size: size, description: desc };
    props.shoulder_tolerance = limits;
    props.hardness = cell("types", typ, "hardness");
    props.finish = cell("types", typ, "surface");
    #{ configuration: row, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
