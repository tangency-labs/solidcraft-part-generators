// MISUMI precision pivot pins, cotter pin, 2019 US catalog p.938.
// The words and the order of every refusal are the checker's (src/catalogue.py).
fn page() { " (2019 US catalog p.938)" }
fn digits(text) {
    if text == "" { return false; }
    for letter in text.chars() {
        let one = letter.to_string();
        if !"0123456789".contains(one) { return false; }
    }
    true
}
fn whole(text) {
    if text.len() > 1 && text.starts_with("0") { return false; }
    digits(text)
}
fn pieces(text, mark) {
    let parts = [];
    for part in text.split(mark) { parts.push(part); }
    parts
}
fn decimal(text) {
    let parts = pieces(text, ".");
    if parts.len() > 2 { return false; }
    for part in parts {
        if !digits(part) { return false; }
    }
    true
}
fn after(text, count) {             // the text after its first `count` letters
    if text.len() <= count { return ""; }
    text.sub_string(count)
}
fn lettered(text, letters) {        // a number behind its letters
    if !text.starts_with(letters) { return false; }
    decimal(after(text, letters.len()))
}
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
fn bad(message) { #{ message: message + page(), unknown: false } }
fn unread(message) { #{ message: message + page(), unknown: true } }
fn letters_end(text) {
    let at = 0;
    for letter in text.chars() {
        let one = letter.to_string();
        if "0123456789".contains(one) { return at; }
        at += 1;
    }
    at
}
fn joined(list, last) {
    let text = list[0];
    for i in 1..list.len() {
        if i == list.len() - 1 { text += last; } else { text += ", "; }
        text += list[i];
    }
    text
}
fn tenths(text) {                   // 120.3 is 1203
    let parts = pieces(text, ".");
    let count = parse_int(parts[0]) * 10;
    if parts.len() == 2 { count += parse_int(parts[1]); }
    count
}
fn usage(typ) {
    let text = typ + " is ordered as " + typ + "<D>-<L>";
    if cell("types", typ, "length") == "configurable" { text += "[-NC<N>]"; }
    text
}
// The fields of a code behind its type; () when it is not written as the page prints it.
fn taken(rest) {
    let parts = pieces(rest, "-");
    if !whole(parts[0]) || parts.len() < 2 || !decimal(parts[1]) { return (); }
    let options = [];
    for i in 2..parts.len() { options.push(parts[i]); }
    #{ no: parts[0], l: parts[1], options: options }
}
fn chosen(typ) { cell("types", typ, "length") == "selectable" }
fn bad_row(typ, no) {
    let start = typ + no + ": D " + no + " is not listed for " + typ;
    if chosen(typ) {
        if table("sizes", no, "D") == () || cell("sizes", no, "pick") == "-" {
            return bad(start + "; the page lists 3, 4, 5, 6, 8, 10 and 12");
        }
        return ();
    }
    if table("sizes", no, "D") == () { return bad(start + "; the page lists 3, 4, 5, 6, 8, 10, 12, 13, 14, 15, 16, 17, 18, 20, 22 and 25"); }
    ()
}
fn bad_number(start, value) {       // 0.1 mm steps, written the short way
    let parts = pieces(value, ".");
    if !whole(parts[0]) { return bad(start + " is written without a leading zero"); }
    if parts.len() == 2 && parts[1].len() > 1 { return bad(start + " takes 0.1 mm steps"); }
    if parts.len() == 2 && parts[1] == "0" { return bad(start + " is written without a trailing zero"); }
    ()
}
fn bad_range(start, value, low, high, name) {
    let found = bad_number(start, value);
    if found != () { return found; }
    if value.len() > 9 || tenths(value) < tenths(low) || tenths(value) > tenths(high) {
        return bad(start + " must be " + low + " to " + high + " for " + name);
    }
    ()
}
fn bad_length(text, typ, no, value) {
    let start = text + ": L";
    if !chosen(typ) { return bad_range(start, value, cell("sizes", no, "l_min"), cell("sizes", no, "l_max"), typ + no); }
    let listed = pieces(cell("sizes", no, "pick"), " ");
    if !listed.contains(value) {
        let said = start + " must be ";
        said += joined(listed, " or ") + " for ";
        said += typ + no;
        return bad(said);
    }
    if typ == "CMG" && cell("sizes", no, "starred") == value {
        let others = "CMGH" + no + "-" + value;
        others += " and SCMG" + no + "-" + value;
        let said = text + ": the page marks L ";
        said += value + " as not available for CMG";
        said += no + "; ";
        said += others + " are offered";
        return bad(said);
    }
    ()
}
fn bad_place(text, typ, no, value) {
    let start = text + ": NC";
    let listed = pieces(cell("sizes", no, "nc"), " ");
    if !listed.contains(value) { return bad(start + " must be " + joined(listed, " or ") + " for D " + no); }
    ()
}
fn bad_options(text, typ, no, options) {
    let seen = false;
    for option in options {
        if !lettered(option, "NC") {
            let said = text + ": ";
            said += option + " is not an alteration of ";
            said += typ + "; the page lists NC";
            return unread(said);
        }
        if chosen(typ) {
            let said = text + ": NC is for the types with configurable L, not for ";
            said += typ;
            return bad(said);
        }
        if seen { return bad(text + ": duplicate NC"); }
        let found = bad_place(text, typ, no, after(option, 2));
        if found != () { return found; }
        seen = true;
    }
    ()
}
// The first rule a whole code breaks; () when the generator makes it.
fn reading(text) {
    let at = letters_end(text);
    let typ = text.sub_string(0, at);
    let rest = text.sub_string(at);
    if table("types", typ, "material") == () || rest == "" {
        let message = "`" + text + "` is not a MISUMI precision pivot pin (cotter pin) ordering code";
        return #{ message: message, unknown: false };
    }
    let got = taken(rest);
    if got == () { return unread(usage(typ)); }
    let found = bad_row(typ, got.no);
    if found != () { return found; }
    found = bad_length(text, typ, got.no, got.l);
    if found != () { return found; }
    bad_options(text, typ, got.no, got.options)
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
    let names = joined(codes, " or ");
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
    let got = taken(rest);
    let params = #{ part_type: typ, rest: rest, l_len: got.l, edge_n: cell("sizes", got.no, "N") };
    let number = typ + got.no + "-" + got.l;
    for option in got.options {
        params.edge_n = after(option, 2);
        number += "-" + option;
    }
    let desc = "MISUMI " + number + " precision pivot pin, cotter pin, 2019 US catalog p.938.";
    let hard = cell("types", typ, "hardness");
    if hard != "-" { desc += " Hardness " + hard + "."; }
    desc += " The two cotter pins are not included. End chamfers, identification grooves, center holes and tolerances are not guaranteed.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: number, material: cell("types", typ, "material"), description: desc };
    props.finish = cell("types", typ, "surface");
    #{ configuration: got.no, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
