// MISUMI cantilever shafts, bolt mount, with retaining ring groove, stepped collar, 2019 US catalog p.926.
// The words and the order of every refusal are the checker's (src/catalogue.py).
fn page() { " (2019 US catalog pp.926-927)" }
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
fn decimal(text) {
    let count = 0;
    for part in text.split(".") {
        if !digits(part) { return false; }
        count += 1;
    }
    count > 0 && count < 3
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
fn count_of(text) { parse_int(text) }
fn bad(message) { #{ message: message + page(), unknown: false } }
fn bad_near(message, near) {        // with the code that was probably meant
    #{ message: message + page() + "; did you mean " + near + "?", unknown: false }
}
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
fn pieces(text) {
    let parts = [];
    for part in text.split("-") { parts.push(part); }
    parts
}
fn joined(list, last) {
    let text = list[0];
    for i in 1..list.len() {
        if i == list.len() - 1 { text += last; } else { text += ", "; }
        text += list[i];
    }
    text
}
fn usage(typ) {
    let text = typ + " is ordered as " + typ + "<No.>-<Y>-F<F>";
    text
}
// The fields of a code behind its type; () when it is not written as the page prints it.
fn taken(rest) {
    let parts = pieces(rest);
    let no = parts[0];
    let number = no;
    if no.ends_with("A") { number = no.sub_string(0, no.len() - 1); }
    if !whole(number) || parts.len() < 3 { return (); }
    if !decimal(parts[1]) || !lettered(parts[2], "F") { return (); }
    let got = #{ no: no, number: number, y: parts[1], f: after(parts[2], 1) };
    let at = 3;
    let options = [];
    for i in at..parts.len() { options.push(parts[i]); }
    got.options = options;
    got
}
fn bad_row(typ, got) {
    let no = got.no;
    let start = typ + no + ": ";
    if table("sizes", no, "D") == () {
        let near = got.number + "A";
        if got.number != no { near = got.number; }
        let said = start + "no No. " + no;
        said += " is listed for " + typ;
        let right = typ + near;
        if table("sizes", near, "D") != () { return bad_near(said, right); }
        return bad(start + "No. " + no + " is not listed for " + typ);
    }
    ()
}
fn bad_lengths(text, typ, got) {
    let found = bad_length(text, typ, got.no, "Y", got.y);
    if found != () { return found; }
    found = bad_length(text, typ, got.no, "F", got.f);
    if found != () { return found; }
    ()
}
fn bad_length(text, typ, no, letter, value) {
    if !whole(value) {
        let why = " is written without a leading zero";
        if value.contains(".") { why = " takes 1 mm steps"; }
        return bad(text + ": " + letter + why);
    }
    let key = letter.to_lower();
    let low = cell("sizes", no, key + "_min");
    let high = cell("sizes", no, key + "_max");
    if value.len() > 9 || count_of(value) < count_of(low) || count_of(value) > count_of(high) {
        let message = text + ": " + letter + " must be " + low + " to " + high;
        return bad(message + " for " + typ + no);
    }
    ()
}
fn bad_options(text, typ, options) {
    let seen = [];
    for option in options {
        let found = bad_option(text, typ, option);
        if found != () { return found; }
        if seen.contains(option) { return bad(text + ": duplicate " + option); }
        seen.push(option);
    }
    ()
}
fn bad_option(text, typ, option) {
    if option == "SET" {
        let message = text + ": SET adds a retaining ring, whose dimensions are not printed, so it is not modeled; ";
        return bad(message + "order the shaft without -SET");
    }
    for printed in ["FW", "MM", "YC"] {
        if option.starts_with(printed) { return bad(text + ": the alteration " + printed + " is printed but not modeled"); }
    }
    if !["YKC", "WSC", "APC"].contains(option) {
        return unread(text + ": " + option + " is not an alteration of " + typ + "; the page lists YKC, WSC, APC, FW, MM, YC and SET");
    }
    ()
}
// APC: the alteration table names the tapped hole of each D; where it is another one than the size table's, the pilot is not made.
fn bad_pilot(text, got) {
    let no = got.no;
    if no == "8A" {
        let message = text + ": for 8A the page prints a pilot depth of 2 mm beside a pilot drawn 5 long";
        return bad(message + ", so APC is not made for it");
    }
    let key = no;
    if table("apc", no, "M") == () { key = got.number; }
    let printed = cell("apc", key, "M");
    let m = cell("sizes", no, "M");
    if printed != m {
        let message = text + ": the APC table prints M" + printed + " where the size table prints M" + m;
        return bad(message + " for No. " + no + ", so APC is not made for it");
    }
    if drill_through(got) {
        let message = text + ": the tapped hole goes through at this length";
        return bad(message + ", and the page does not say how deep it is with APC");
    }
    ()
}
fn tap_depth(no) { parse_float(cell("rules", "thread_factor", "value")) * parse_float(cell("sizes", no, "M")) }
fn drill_depth(no) { tap_depth(no) + parse_float(cell("sizes", no, "a")) }
fn shoulders(got) { parse_float(got.y) + parse_float(got.f) }
fn drill_through(got) { drill_depth(got.no) >= shoulders(got) }
// The first rule a whole code breaks; () when the generator makes it.
fn reading(text) {
    let at = letters_end(text);
    let typ = text.sub_string(0, at);
    let rest = text.sub_string(at);
    if table("types", typ, "material") == () || rest == "" {
        let message = "`" + text + "` is not a MISUMI cantilever shaft (bolt mount, with retaining ring groove) ordering code";
        return #{ message: message, unknown: false };
    }
    let got = taken(rest);
    if got == () { return unread(usage(typ)); }
    let found = bad_row(typ, got);
    if found != () { return found; }
    found = bad_lengths(text, typ, got);
    if found != () { return found; }
    found = bad_options(text, typ, got.options);
    if found != () { return found; }
    if got.options.contains("APC") { return bad_pilot(text, got); }
    ()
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
fn plain(value) {                     // 15.0 is written 15
    let text = value.to_string();
    if text.ends_with(".0") { return text.sub_string(0, text.len() - 2); }
    text
}
fn flat_length(no, y) {               // over the whole collar, 15 long from Y = 17
    if count_of(cell("sizes", no, "W")) >= count_of(cell("sizes", no, "V")) { return cell("rules", "step_collar", "value"); }
    if count_of(y) >= count_of(cell("rules", "flats_from", "value")) { return cell("rules", "flats_length", "value"); }
    y
}
fn catalog_number(typ, got) {
    let number = typ + got.no + "-" + got.y + "-F" + got.f;
    for option in ["YKC", "WSC", "APC"] {
        if got.options.contains(option) { number += "-" + option; }
    }
    number
}
fn thread_text(got) {
    let m = "M" + cell("sizes", got.no, "M");
    let text = "tapped mount " + m;
    text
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
    let no = got.no;
    let params = #{ part_type: typ, rest: rest, y_len: got.y, f_len: got.f };
    params.apc = 0;
    if got.options.contains("APC") { params.apc = 1; }
    let total = shoulders(got) + parse_float(cell("sizes", no, "n"));
    let bore = drill_depth(no);
    let tap = tap_depth(no);
    if bore >= shoulders(got) { bore = total + 1.0; }        // 1 past the end face
    if tap >= shoulders(got) { tap = total; }
    params.bore_len = plain(bore);
    params.tap_len = plain(tap);
    params.wsc = 0;
    if got.options.contains("WSC") { params.wsc = 1; }
    params.flat_len = flat_length(no, got.y);
    let number = catalog_number(typ, got);
    let desc = "MISUMI " + number + " cantilever shaft, 2019 US catalog p.926, " + thread_text(got) + ".";
    desc += " The retaining ring is not included. The threads are cosmetic; tap drill, drill point, chamfers, reliefs, center holes and tolerances are not guaranteed.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: number, material: cell("types", typ, "material"), thread_size: thread_text(got), description: desc };
    props.finish = cell("types", typ, "surface");
    #{ configuration: no, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
