// MISUMI cantilever shafts, threaded pilot, with threaded end, standard collar, 2019 US catalog p.924.
// The words and the order of every refusal are the checker's (src/catalogue.py).
fn page() { " (2019 US catalog pp.924-925)" }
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
    text += "-G<G>";
    if cell("types", typ, "thread") == "configurable" { text += "-N<N>"; }
    text += "-MA<size>, or -MSC<size> for fine thread";
    text
}
fn thread_letters(token) {
    if lettered(token, "MSC") { return "MSC"; }
    if lettered(token, "MA") { return "MA"; }
    ""
}
// The fields of a code behind its type; () when it is not written as the page prints it.
fn taken(rest) {
    let parts = pieces(rest);
    let no = parts[0];
    let number = no;
    if no.ends_with("A") { number = no.sub_string(0, no.len() - 1); }
    if !whole(number) || parts.len() < 4 { return (); }
    if !decimal(parts[1]) || !lettered(parts[2], "F") { return (); }
    let got = #{ no: no, number: number, y: parts[1], f: after(parts[2], 1) };
    let at = 3;
    if !lettered(parts[3], "G") { return (); }
    got.pilot = after(parts[3], 1);
    at = 4;
    got.n = "";
    if parts.len() > at && lettered(parts[at], "N") {
        got.n = after(parts[at], 1);
        at += 1;
    }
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
    if no == "5A" { return bad(start + "the page prints W 17 with H 13 for No. 5A, flats wider than the collar, so it is not made"); }
    if table("sizes", no, "D") == () {
        let near = got.number + "A";
        if got.number != no { near = got.number; }
        let said = start + "no No. " + no;
        said += " is listed for " + typ;
        let right = typ + near;
        if table("sizes", near, "D") != () { return bad_near(said, right); }
        return bad(start + "No. " + no + " is not listed for " + typ);
    }
    if dashed(typ, no) { return not_offered(typ, no); }
    ()
}
fn dashed(typ, no) {
    for name in cell("sizes", no, "dash").split(" ") {
        if name == typ { return true; }
    }
    false
}
fn not_offered(typ, no) {
    let others = [];
    for name in ["FXCC", "PFXCC", "SFXCC", "FXNCC", "PFXNCC", "SFXNCC"] {
        if !dashed(name, no) { others.push(name); }
    }
    let message = typ + no + ": the page shows a dash: " + typ + " is not offered as No. " + no;
    message += "; No. " + no + " is offered as " + joined(others, " and ");
    bad(message)
}
fn bad_thread_length(text, typ, rest, got) {
    let kind = cell("types", typ, "thread");
    if kind == "configurable" && got.n == "" {
        return unread(text + ": " + typ + " needs the thread length, -N<N> after -G<G>");
    }
    if kind == "fixed" && got.n != "" {
        let message = text + ": " + typ + " has the fixed thread length M x 1.5 and takes no N";
        let other = configurable(typ) + rest;
        if other == rest { return bad(message); }
        if reading(other) != () { return bad(message); }
        return bad_near(message, other);
    }
    ()
}
fn configurable(typ) {              // the configurable thread type beside a fixed one, or ""
    let other = "";
    for letter in typ.chars() {
        let one = letter.to_string();
        other += one;
        if one == "X" { other += "N"; }
    }
    if table("types", other, "material") == () { return ""; }
    other
}
fn bad_lengths(text, typ, got) {
    let found = bad_length(text, typ, got.no, "Y", got.y);
    if found != () { return found; }
    found = bad_length(text, typ, got.no, "F", got.f);
    if found != () { return found; }
    found = bad_length(text, typ, got.no, "G", got.pilot);
    if found != () { return found; }
    if got.n != "" { return bad_length(text, typ, got.no, "N", got.n); }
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
fn bad_end(text, typ, got) {
    let size = got.size;
    if !whole(size) {
        let said = text + ": ";
        said += got.letters + " is a whole size written without a leading zero";
        return bad(said);
    }
    let listed = [];
    let fine_only = false;
    for token in cell("sizes", got.no, "MA").split(" ") {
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
    if got.letters == "MA" && fine_only {
        let said = text + ": M";
        said += size + " is fine thread only and is ordered as MSC";
        said += size;
        return bad_near(said, as_fine(text, size));
    }
    if got.letters == "MSC" && table("threads", "MSC" + size, "dia") == () {
        let said = text + ": the fine thread tables list no M";
        said += size;
        return bad(said);
    }
    ()
}
fn as_fine(text, size) {            // the same code with MSC in place of MA
    let parts = pieces(text);
    let fixed = parts[0];
    for i in 1..parts.len() {
        let part = parts[i];
        if part == "MA" + size { part = "MSC" + size; }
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
    if !["YKC", "WSC"].contains(option) {
        return unread(text + ": " + option + " is not an alteration of " + typ + "; the page lists YKC, WSC and MSC");
    }
    ()
}
// The first rule a whole code breaks; () when the generator makes it.
fn reading(text) {
    let at = letters_end(text);
    let typ = text.sub_string(0, at);
    let rest = text.sub_string(at);
    if table("types", typ, "material") == () || rest == "" {
        let message = "`" + text + "` is not a MISUMI cantilever shaft (threaded pilot, with threaded end) ordering code";
        return #{ message: message, unknown: false };
    }
    let got = taken(rest);
    if got == () { return unread(usage(typ)); }
    let found = bad_row(typ, got);
    if found != () { return found; }
    found = bad_thread_length(text, typ, rest, got);
    if found != () { return found; }
    found = bad_lengths(text, typ, got);
    if found != () { return found; }
    found = bad_end(text, typ, got);
    if found != () { return found; }
    found = bad_options(text, typ, got.options);
    if found != () { return found; }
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
    if count_of(y) >= count_of(cell("rules", "flats_from", "value")) { return cell("rules", "flats_length", "value"); }
    y
}
fn mount_length(no, n) {              // M x 1.5, or N
    if n != "" { return n; }
    plain(parse_float(cell("rules", "thread_factor", "value")) * parse_float(cell("sizes", no, "M")))
}
fn catalog_number(typ, got) {
    let number = typ + got.no + "-" + got.y + "-F" + got.f;
    number += "-G" + got.pilot;
    if got.n != "" { number += "-N" + got.n; }
    number += "-" + got.letters + got.size;
    for option in ["YKC", "WSC"] {
        if got.options.contains(option) { number += "-" + option; }
    }
    number
}
fn thread_text(got) {
    let m = "M" + cell("sizes", got.no, "M");
    let text = "mount " + m;
    text += ", end M" + got.size;
    if got.letters == "MSC" { text += " fine"; }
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
    params.pilot_len = got.pilot;
    params.thread_len = mount_length(no, got.n);
    let sel = count_of(got.size) * 100;
    if got.letters == "MSC" { sel += 10; }
    if count_of(got.size) < count_of(cell("sizes", no, "D")) { sel += 1; }
    params.thread_sel = sel.to_string();
    params.wsc = 0;
    if got.options.contains("WSC") { params.wsc = 1; }
    params.flat_len = flat_length(no, got.y);
    let number = catalog_number(typ, got);
    let desc = "MISUMI " + number + " cantilever shaft, 2019 US catalog p.924, " + thread_text(got) + ".";
    desc += " The threads are cosmetic; undercut size, chamfers, reliefs, center holes and tolerances are not guaranteed.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: number, material: cell("types", typ, "material"), thread_size: thread_text(got), description: desc };
    props.finish = cell("types", typ, "surface");
    #{ configuration: no, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
