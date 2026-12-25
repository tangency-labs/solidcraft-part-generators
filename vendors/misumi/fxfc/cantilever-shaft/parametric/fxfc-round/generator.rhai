// MISUMI flanged cantilever shafts, with threaded end, round flange, 2019 US catalog p.935.
// The words and the order of every refusal are the checker's (src/catalogue.py).
fn page() { " (2019 US catalog p.935)" }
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
fn joined(list, last) {
    let text = list[0];
    for i in 1..list.len() {
        if i == list.len() - 1 { text += last; } else { text += ", "; }
        text += list[i];
    }
    text
}
fn usage(typ) {
    typ + " is ordered as " + typ + "<No.>-<Y>-F<F>-M<size>, or -MSC<size> for fine thread"
}
fn thread_letters(token) {
    if lettered(token, "MSC") { return "MSC"; }
    if lettered(token, "M") { return "M"; }
    ""
}
// The fields of a code behind its type; () when it is not written as the page prints it.
fn taken(rest) {
    let parts = pieces(rest, "-");
    let no = parts[0];
    let number = no;
    if no.ends_with("A") { number = no.sub_string(0, no.len() - 1); }
    if !whole(number) || parts.len() < 3 { return (); }
    if !decimal(parts[1]) || !lettered(parts[2], "F") { return (); }
    let got = #{ no: no, number: number, y: parts[1], f: after(parts[2], 1) };
    let at = 3;
    if parts.len() == at { return (); }
    let letters = thread_letters(parts[at]);
    if letters == "" { return (); }
    got.letters = letters;
    got.size = after(parts[at], letters.len());
    at += 1;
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
    if typ == "SFXFC" && ["35", "40", "50"].contains(no) {
        return bad(start + "the page shows a dash: " + typ + " is not offered as No. " + no + "; FXFC and PFXFC are");
    }
    ()
}
fn bad_lengths(text, typ, got) {
    let found = bad_length(text, typ, got.no, "Y", got.y);
    if found != () { return found; }
    bad_length(text, typ, got.no, "F", got.f)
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
fn bad_end(text, typ, got) {
    let size = got.size;
    if !whole(size) {
        let said = text + ": ";
        said += got.letters + " is a whole size written without a leading zero";
        return bad(said);
    }
    let listed = [];
    let fine_only = false;
    for token in pieces(cell("sizes", got.no, "M"), " ") {
        let plain = token;
        if token.starts_with("(") { plain = token.sub_string(1, token.len() - 2); }
        if plain == size && plain != token { fine_only = true; }
        listed.push(plain);
    }
    if !listed.contains(size) {
        let said = text + ": ";
        said += typ + got.no;
        said += " takes the end thread sizes " + joined(listed, " and ");
        return bad(said);
    }
    if got.letters == "M" && fine_only {
        let said = text + ": M";
        said += size + " is fine thread only and is ordered as MSC";
        said += size;
        return bad_near(said, as_fine(text, size));
    }
    if got.letters == "MSC" && table("threads", "MSC" + size, "dia") == () {
        let said = text + ": the fine thread tables do not print both a pitch and an undercut for M";
        said += size;
        return bad(said);
    }
    ()
}
fn as_fine(text, size) {            // the same code with MSC in place of M
    let parts = pieces(text, "-");
    let fixed = parts[0];
    for i in 1..parts.len() {
        let part = parts[i];
        if part == "M" + size { part = "MSC" + size; }
        fixed += "-" + part;
    }
    fixed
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
    if option != "YKC" && option != "APC" {
        return unread(text + ": " + option + " is not an alteration of " + typ + "; the page lists YKC, APC and MSC");
    }
    ()
}
// The first rule a whole code breaks; () when the generator makes it.
fn reading(text) {
    let at = letters_end(text);
    let typ = text.sub_string(0, at);
    let rest = text.sub_string(at);
    if table("types", typ, "material") == () || rest == "" {
        let message = "`" + text + "` is not a MISUMI flanged cantilever shaft (with threaded end) ordering code";
        return #{ message: message, unknown: false };
    }
    let got = taken(rest);
    if got == () { return unread(usage(typ)); }
    let found = bad_row(typ, got);
    if found != () { return found; }
    found = bad_lengths(text, typ, got);
    if found != () { return found; }
    found = bad_end(text, typ, got);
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
fn catalog_number(typ, got) {
    let number = typ + got.no + "-" + got.y + "-F" + got.f;
    number += "-" + got.letters + got.size;
    for option in ["YKC", "APC"] {
        if got.options.contains(option) { number += "-" + option; }
    }
    number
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
    let params = #{ part_type: typ, rest: rest, y_len: got.y, f_len: got.f, apc: 0 };
    if got.options.contains("APC") { params.apc = 1; }
    params.apc_d = cell("apc", cell("sizes", got.no, "D"), "apc");
    let threads = "flange M" + cell("sizes", got.no, "m1");
    let sel = count_of(got.size) * 100;
    if got.letters == "MSC" { sel += 10; }
    if count_of(got.size) < count_of(cell("sizes", got.no, "D")) { sel += 1; }
    params.thread_sel = sel.to_string();
    threads += ", end M" + got.size;
    if got.letters == "MSC" { threads += " fine"; }
    let number = catalog_number(typ, got);
    let desc = "MISUMI " + number + " flanged cantilever shaft, 2019 US catalog p.935, " + threads + ".";
    desc += " The threads are cosmetic; exact undercut, chamfers, reliefs, center holes and tolerances are not guaranteed.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: number, material: cell("types", typ, "material"), thread_size: threads, description: desc };
    props.finish = cell("types", typ, "surface");
    #{ configuration: got.no, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
