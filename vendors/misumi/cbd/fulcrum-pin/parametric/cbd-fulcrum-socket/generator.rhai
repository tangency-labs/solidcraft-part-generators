// MISUMI fulcrum pins, hex socket head, 2019 US catalog pp.954-955.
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
fn one(value) {
    let text = (value / 10).to_string();
    text + "." + (value - value / 10 * 10).to_string()
}
fn after(text, count) {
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
fn joined(list, between) {
    let text = list[0];
    for i in 1..list.len() { text += between + list[i]; }
    text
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
fn offered(typ, d) {
    let listed = pieces(cell("types", typ, "sizes"), "|");
    listed.contains(d)
}
fn no_size(typ, d, page) {
    let listed = pieces(cell("types", typ, "sizes"), "|");
    let message = typ + d + ": the page lists no D" + d + " for " + typ;
    message += "; it is offered as D " + joined(listed, ", ");
    bad(message + page)
}
fn valid(code) { reading(code) == () }
fn suggest_text(candidate) {
    if candidate == "" || !valid_config(candidate) { return ""; }
    "; did you mean " + candidate + "?"
}
fn valid_config(code) {             // a configurable code of this design; never suggests again
    let at = letters_end(code);
    let typ = code.sub_string(0, at);
    if table("types", typ, "form") != "config" { return false; }
    config_fault(code, typ, code.sub_string(at), false) == ()
}
fn configured(typ, d, length, option) {      // the configurable code with the standard type's own A, E and F
    let name = "F" + typ;
    if table("types", name, "form") == () { return ""; }
    let row = "socket-" + d;
    let code = name + d + "-" + length + ".0";
    code += "-A" + cell("standard", row, "A");
    code += "-E" + one(tenths(cell("standard", row, "E")));
    code + "-F" + cell("standard", row, "F") + option
}
fn standard_fault(text, typ, rest) {
    let page = " (2019 US catalog p.954)";
    let usage = typ + " is ordered as " + typ + "<D>-<L>";
    let parts = pieces(rest, "-");
    if parts.len() == 3 && parts[2] == "PC" && whole(parts[0]) && whole(parts[1]) {
        let hint = "";
        let size = parts[0];
        let long = parts[1];
        let right = configured(typ, size, long, "-PC");
        if offered(typ, size) { hint = suggest_text(right); }
        let message = text + ": PC is an alteration of the configurable types only (p.955)";
        return bad(message + hint);
    }
    if parts.len() != 2 || !whole(parts[0]) || tenths(parts[1]) < 0 { return unread(usage + page); }
    let d = parts[0];
    let length = parts[1];
    if !offered(typ, d) { return no_size(typ, d, page); }
    let listed = pieces(cell("standard", "socket-" + d, "lengths"), "|");
    if listed.contains(length) { return (); }
    let tail = "; listed: " + joined(listed, ", ");
    if !whole(length) { return bad(text + ": L is a listed whole number" + page + tail); }
    let message = text + ": " + length + " mm is not a listed L of " + typ + d;
    message += page + tail;
    bad(message + suggest_text(configured(typ, d, length, "")))
}
fn split_config(rest) {             // [d, L, values...] and whether -PC ends the code
    let all = pieces(rest, "-");
    let count = all.len();
    let relief = count > 0 && all[count - 1] == "PC";
    if relief { count = count - 1; }
    let parts = [];
    for i in 0..count { parts.push(all[i]); }
    #{ parts: parts, relief: relief }
}
fn extra_a(text, typ, parts, relief, hint, page) {      // a hex head ordered with an A
    let fixed = typ + parts[0] + "-" + parts[1] + "-" + parts[3] + "-" + parts[4];
    if relief { fixed += "-PC"; }
    let message = text + ": " + typ + " takes no A, the hex head is G across flats" + page;
    if hint { message += suggest_text(fixed); }
    bad(message)
}
fn well_formed(parts, letters) {
    if parts.len() != letters.len() + 2 { return false; }
    for i in 0..letters.len() {
        if !parts[i + 2].starts_with(letters[i]) { return false; }
    }
    true
}
fn config_fault(text, typ, rest, hint) {
    let page = " (2019 US catalog p.955)";
    let letters = ["A", "E", "F"];
    let usage = typ + " is ordered as " + typ + "<D>-<L>";
    for c in letters { usage += "-" + c + "<" + c + ">"; }
    usage += ", then -PC when wanted";
    let found = split_config(rest);
    let parts = found.parts;
    if !well_formed(parts, letters) { return unread(usage + page); }
    let e = after(parts[parts.len() - 2], 1);
    let f = after(parts[parts.len() - 1], 1);
    let numbers = whole(parts[0]) && tenths(parts[1]) >= 0 && tenths(e) >= 0 && whole(f);
    if !whole(after(parts[2], 1)) { numbers = false; }
    if !numbers { return unread(usage + "; L and E take 0.1 steps, A and F are whole" + page); }
    let d = parts[0];
    if !offered(typ, d) { return no_size(typ, d, page); }
    let l10 = tenths(parts[1]);
    if l10 < 50 || l10 > 200 { return bad(text + ": L must be 5.0 to 20.0 for " + typ + page); }
    let listed = pieces(cell("sizes", d, "a_list"), "|");
    if !listed.contains(after(parts[2], 1)) {
        let message = text + ": A must be " + joined(listed, " or ");
        return bad(message + " for D" + d + page);
    }
    let found_e = bad_e(text, d, tenths(e), page);
    if found_e != () { return found_e; }
    let low = cell("sizes", d, "f_min");
    let high = cell("sizes", d, "f_max");
    if parse_int(f) < parse_int(low) || parse_int(f) > parse_int(high) {
        let message = text + ": F must be " + low + " to " + high;
        return bad(message + " for D" + d + page);
    }
    let h1 = cell("sizes", d, "sock_h1");
    let least = parse_float(cell("sizes", d, "sock_h1")) * 20.0 + 20.0;
    // p.955 names FCBDBR, FCBDBRH and FCBDR, the standard grade socket types only
    if cell("types", typ, "grade") == "standard" && (tenths(e) + l10).to_float() < least {
        let message = text + ": E + L must be 2 x h1 + 2 or more, h1 is " + h1;
        return bad(message + " for D" + d + page);
    }
    ()
}
fn bad_e(text, d, e10, page) {
    let low = tenths(cell("sizes", d, "e_min"));
    let high = tenths(cell("sizes", d, "e_max"));
    if e10 >= low && e10 <= high { return (); }
    let message = text + ": E must be " + one(low);
    message += " to " + one(high);
    bad(message + " for D" + d + page)
}
// The first rule a whole code breaks; () when the generator makes it.
fn reading(text) {
    let at = letters_end(text);
    let typ = text.sub_string(0, at);
    let rest = text.sub_string(at);
    let form = table("types", typ, "form");
    if form == () || rest == "" { return bad("`" + text + "` is not a MISUMI fulcrum pin ordering code"); }
    if form == "standard" { return standard_fault(text, typ, rest); }
    config_fault(text, typ, rest, true)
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
    if leading_zero(code) || !valid(code) { return ""; }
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
    let form = cell("types", typ, "form");
    let found_parts = split_config(rest);
    let parts = found_parts.parts;
    let d = parts[0];
    let l10 = tenths(parts[1]);
    let number = typ + d + "-" + parts[1];
    let params = #{ part_type: typ, rest: rest };
    let relief = 0;
    let page = "954";
    let e10 = 0;
    let f = "";
    if form == "standard" {
        let row = "socket-" + d;
        e10 = tenths(cell("standard", row, "E"));
        f = cell("standard", row, "F");
        params.head_a = cell("standard", row, "A");
    } else {
        page = "955";
        if found_parts.relief { relief = 1; }
        e10 = tenths(after(parts[parts.len() - 2], 1));
        f = after(parts[parts.len() - 1], 1);
        number = typ + d + "-" + one(l10);
        number += "-" + parts[2];
        params.head_a = after(parts[2], 1);
        number += "-E" + one(e10);
        number += "-F" + f;
        if relief == 1 { number += "-PC"; }
    }
    params.len_l = one(l10);
    params.e_len = one(e10);
    params.f_len = f;
    params.relief_on = relief;
    let size = "M" + cell("sizes", d, "dia");
    let desc = "MISUMI " + number + " fulcrum pin, hex socket head, 2019 US catalog p." + page + ", thread " + size + ".";
    desc += " The threads are cosmetic; chamfers at the thread tip, the drill point under the socket and tolerances are not guaranteed.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: number, material: cell("types", typ, "material"), thread_size: size, description: desc };
    props.finish = cell("types", typ, "surface");
    let hardness = table("types", typ, "hardness");
    if hardness != () { props.hardness = hardness; }
    #{ configuration: d, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
