// MISUMI shafts for tension, pull type, 2019 US catalog p.896.
// The words and the order of every refusal are the checker's (src/catalogue.py).
fn page() { " (2019 US catalog pp.896-897)" }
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
fn joined(list, last) {
    let text = list[0];
    for i in 1..list.len() {
        if i == list.len() - 1 { text += last; } else { text += ", "; }
        text += list[i];
    }
    text
}
fn tenths(text) {                   // 250.5 is 2505
    let parts = pieces(text, ".");
    let count = parse_int(parts[0]) * 10;
    if parts.len() == 2 { count += parse_int(parts[1]); }
    count
}
fn shown(count) {                   // 2505 is 250.5
    let text = count.to_string();
    let last = text.sub_string(text.len() - 1);
    let first = text.sub_string(0, text.len() - 1);
    if last == "0" { return first; }
    first + "." + last
}
fn usage(typ) {
    typ + " is ordered as " + typ + "<D>-<L>-F<F>-T<T>"
}
// The fields of a code behind its type; () when it is not written as the page prints it.
fn taken(rest) {
    let parts = pieces(rest, "-");
    if !whole(parts[0]) || parts.len() < 3 { return (); }
    if !decimal(parts[1]) || !lettered(parts[2], "F") { return (); }
    let got = #{ no: parts[0], l: parts[1], f: after(parts[2], 1), t: "" };
    let at = 3;
    if parts.len() > 3 && lettered(parts[3], "T") {
        got.t = after(parts[3], 1);
        at = 4;
    }
    if got.t == "" { return (); }
    let options = [];
    for i in at..parts.len() { options.push(parts[i]); }
    got.options = options;
    got
}
fn bad_row(typ, no) {
    if table("sizes", no, "D") == () {
        let message = typ + no + ": D " + no + " is not listed for " + typ;
        return bad(message + "; the page lists 6, 8, 10, 12, 15, 20, 25, 30 and 35");
    }
    let least = cell("types", typ, "d_least");
    if parse_int(no) < parse_int(least) {
        let said = typ + no;
        said += ": D " + no;
        said += " is not available for " + typ;
        said += ", which starts at D " + least;
        return bad(said);
    }
    ()
}
fn bad_length(text, typ, no, letter, value) {
    let start = text + ": " + letter;
    let parts = pieces(value, ".");
    if !whole(parts[0]) { return bad(start + " is written without a leading zero"); }
    if parts.len() == 2 && parts[1].len() > 1 { return bad(start + " takes 0.1 mm steps"); }
    if parts.len() == 2 && parts[1] == "0" { return bad(start + " is written without a trailing zero"); }
    let key = letter.to_lower();
    let low = cell("sizes", no, key + "_min");
    let high = cell("sizes", no, key + "_max");
    if value.len() > 9 || tenths(value) < tenths(low) || tenths(value) > tenths(high) {
        let message = start + " must be " + low + " to " + high;
        return bad(message + " for " + typ + no);
    }
    ()
}
fn bad_lengths(text, typ, got) {
    let found = bad_length(text, typ, got.no, "L", got.l);
    if found != () { return found; }
    found = bad_length(text, typ, got.no, "F", got.f);
    if found != () { return found; }
    let total = tenths(got.l) + 2 * tenths(got.f);
    let most = cell("sizes", got.no, "y_max");
    if total > tenths(most) {
        let message = text + ": L + 2F is " + shown(total);
        return bad(message + "; (Y) is at most " + most + " for D " + got.no);
    }
    bad_length(text, typ, got.no, "T", got.t)
}
fn bad_options(text, typ, options) {
    for option in options {
        for printed in ["FC", "WFC", "SC", "TA", "TB"] {
            if option.starts_with(printed) {
                let said = text + ": the alteration ";
                said += printed + " is printed but not modeled";
                return bad(said);
            }
        }
        let said = text + ": ";
        said += option + " is not an alteration of ";
        said += typ + "; the page lists FC, WFC, SC, TA and TB";
        return unread(said);
    }
    ()
}
// The first rule a whole code breaks; () when the generator makes it.
fn reading(text) {
    let at = letters_end(text);
    let typ = text.sub_string(0, at);
    let rest = text.sub_string(at);
    if table("types", typ, "material") == () || rest == "" {
        let message = "`" + text + "` is not a MISUMI shaft for tension ordering code";
        return #{ message: message, unknown: false };
    }
    let got = taken(rest);
    if got == () { return unread(usage(typ)); }
    let found = bad_row(typ, got.no);
    if found != () { return found; }
    found = bad_lengths(text, typ, got);
    if found != () { return found; }
    bad_options(text, typ, got.options)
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
    let params = #{ part_type: typ, rest: rest, l_len: got.l, f_len: got.f };
    let number = typ + got.no + "-" + got.l + "-F" + got.f;
    params.t_len = got.t;
    number += "-T" + got.t;
    let m = "M" + cell("sizes", got.no, "M");
    let desc = "MISUMI " + number + " shaft for tension, pull type, two " + m + " tapped through holes, 2019 US catalog p.896.";
    if m == "M2.6" { desc += " The M2.6 holes are plain bores without a thread feature."; } else { desc += " The threads are cosmetic."; }
    desc += " The tap drill, tolerances and surface finish are not guaranteed.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: number, material: cell("types", typ, "material"), description: desc };
    props.finish = cell("types", typ, "surface");
    props.thread_size = m;
    #{ configuration: got.no, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
