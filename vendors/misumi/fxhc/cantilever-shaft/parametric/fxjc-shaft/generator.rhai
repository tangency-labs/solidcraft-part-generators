// MISUMI cantilever shafts, bolt mount with threaded end, stepped collar, 2019 US catalog p.930.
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
fn pieces(text) {
    let parts = [];
    for part in text.split("-") { parts.push(part); }
    parts
}
fn thread_letters(token) {
    if token.starts_with("MSC") && decimal(after(token, 3)) { return "MSC"; }
    if token.starts_with("MA") && decimal(after(token, 2)) { return "MA"; }
    ""
}
fn joined(list, last) {
    let text = list[0];
    for i in 1..list.len() {
        if i == list.len() - 1 { text += last; } else { text += ", "; }
        text += list[i];
    }
    text
}
fn no_row(typ, no, number, page) {
    let near = number + "A";
    if number != no { near = number; }
    let start = typ + no + ": ";
    if table("sizes", near, "D") != () {
        let message = start + "no No. " + no + " is listed for " + typ + page;
        return bad(message + "; did you mean " + typ + near + "?");
    }
    bad(start + "No. " + no + " is not listed for " + typ + page)
}
fn not_offered(typ, no, page) {
    let others = [];
    for name in ["FXJC", "PFXJC", "SFXJC"] {
        let column = cell("types", name, "column");
        if cell("sizes", no, column) == "yes" { others.push(name); }
    }
    let message = typ + no + ": the page shows a dash: " + typ + " is not offered as No. " + no;
    message += "; No. " + no + " is offered as " + joined(others, " and ");
    bad(message + page)
}
fn bad_length(text, typ, no, letter, value, page) {
    if !whole(value) {
        let why = " is written without a leading zero";
        if value.contains(".") { why = " takes 1 mm steps"; }
        return bad(text + ": " + letter + why + page);
    }
    let key = letter.to_lower();
    let low = cell("sizes", no, key + "_min");
    let high = cell("sizes", no, key + "_max");
    if value.len() > 9 || count_of(value) < count_of(low) || count_of(value) > count_of(high) {
        let message = text + ": " + letter + " must be " + low + " to " + high;
        return bad(message + " for " + typ + no + page);
    }
    ()
}
fn bad_thread(text, typ, no, letters, size, page) {
    if !whole(size) { return bad(text + ": " + letters + " is a whole size written without a leading zero" + page); }
    let listed = [];
    let fine_only = false;
    let found = false;
    for token in cell("sizes", no, "MA").split(" ") {
        let plain = token;
        if token.starts_with("(") { plain = token.sub_string(1, token.len() - 2); }
        if plain == size {
            found = true;
            fine_only = plain != token;
        }
        listed.push(plain);
    }
    if !found {
        let message = text + ": " + typ + no + " takes the thread sizes ";
        return bad(message + joined(listed, ", ") + page);
    }
    if letters == "MA" && fine_only {
        let parts = pieces(text);
        let fixed = parts[0];
        for i in 1..parts.len() {
            let part = parts[i];
            if part == "MA" + size { part = "MSC" + size; }
            fixed += "-" + part;
        }
        let message = text + ": M" + size + " is fine thread only and is ordered as MSC" + size + page;
        return bad(message + "; did you mean " + fixed + "?");
    }
    if letters == "MSC" && table("threads", "MSC" + size, "dia") == () {
        return bad(text + ": the fine thread tables list no M" + size + page);
    }
    ()
}
fn already(seen, option) {        // apart: nested in bad_option's loop it passes SolidCraft's expression depth
    for had in seen {
        if had == option { return true; }
    }
    false
}
fn bad_option(text, typ, options, page) {
    let seen = [];
    for option in options {
        if option != "YKC" && option != "WSC" && option != "APC" {
            let message = text + ": " + option + " is not an alteration of " + typ;
            return unread(message + "; the page lists YKC, WSC, APC and MSC" + page);
        }
        if option == "WSC" && false { return bad(text + ": WSC applies to the standard and stepped types only" + page); }
        let twice = already(seen, option);
        if twice { return bad(text + ": duplicate " + option); }
        seen.push(option);
    }
    ()
}
// The first rule a whole code breaks; () when the generator makes it.
fn reading(text) {
    let at = letters_end(text);
    let typ = text.sub_string(0, at);
    let rest = text.sub_string(at);
    if table("types", typ, "column") == () || rest == "" {
        return bad("`" + text + "` is not a MISUMI bolt mount cantilever shaft ordering code");
    }
    let page = " (2019 US catalog p.930)";
    let usage = typ + " is ordered as " + typ + "<No.>-<Y>-F<F>-MA<size>, or -MSC<size> for fine thread";
    let parts = pieces(rest);
    let no = parts[0];
    let number = no;
    if no.ends_with("A") { number = no.sub_string(0, no.len() - 1); }
    if !whole(number) || parts.len() < 4 { return unread(usage + page); }
    let y = parts[1];
    let f = parts[2];
    let letters = thread_letters(parts[3]);
    if !(decimal(y) && f.starts_with("F") && decimal(after(f, 1)) && letters != "") { return unread(usage + page); }
    f = after(f, 1);
    let size = after(parts[3], letters.len());
    if table("sizes", no, "D") == () { return no_row(typ, no, number, page); }
    if cell("sizes", no, cell("types", typ, "column")) != "yes" { return not_offered(typ, no, page); }
    let found = bad_length(text, typ, no, "Y", y, page);
    if found != () { return found; }
    found = bad_length(text, typ, no, "F", f, page);
    if found != () { return found; }
    found = bad_thread(text, typ, no, letters, size, page);
    if found != () { return found; }
    let options = [];
    for i in 4..parts.len() { options.push(parts[i]); }
    found = bad_option(text, typ, options, page);
    if found != () { return found; }
    let m = cell("sizes", no, "M");
    let long = count_of(y) + count_of(f);
    if long.to_float() < parse_float(cell("holes", m, "yf_min")) {
        let least = cell("holes", m, "yf_min");
        let message = text + ": Y + F must be " + least + " or more for the M" + m;
        return bad(message + " tapped hole, Table 1" + page);
    }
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
    let parts = pieces(rest);
    let no = parts[0];
    let y = parts[1];
    let f = after(parts[2], 1);
    let letters = thread_letters(parts[3]);
    let size = after(parts[3], letters.len());
    let ykc = false;
    let wsc = 0;
    let apc = 0;
    for i in 4..parts.len() {
        if parts[i] == "YKC" { ykc = true; }
        if parts[i] == "WSC" { wsc = 1; }
        if parts[i] == "APC" { apc = 1; }
    }
    let number = typ + no + "-" + y + "-F" + f;
    number += "-" + letters + size;
    if ykc { number += "-YKC"; }
    if wsc == 1 { number += "-WSC"; }
    if apc == 1 { number += "-APC"; }
    let sel = count_of(size) * 100;
    if letters == "MSC" { sel += 10; }
    if count_of(size) < count_of(cell("sizes", no, "D")) { sel += 1; }
    let m = cell("sizes", no, "M");
    let stud = "M" + size;
    if letters == "MSC" { stud += " fine"; }
    let desc = "MISUMI " + number + " cantilever shaft, 2019 US catalog p.930, stud " + stud + ", tapped M" + m + ".";
    desc += " The threads are cosmetic; tap drill, drill point, chamfers, reliefs, center holes and tolerances are not guaranteed.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, rest: rest, y_len: y, f_len: f, thread_sel: sel.to_string(), apc: apc };
    params.wsc = wsc;
    let flat_len = y;                       // flats over the whole collar, 15 long from Y = 17
    if count_of(y) >= count_of(cell("rules", "flats_from", "value")) { flat_len = cell("rules", "flats_length", "value"); }
    if count_of(cell("sizes", no, "W")) >= count_of(cell("sizes", no, "V")) { flat_len = cell("rules", "step_collar", "value"); }
    params.flat_len = flat_len;
    let props = #{ part_number: number, material: cell("types", typ, "material"), thread_size: stud, description: desc };
    props.finish = cell("types", typ, "surface");
    #{ configuration: no, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
