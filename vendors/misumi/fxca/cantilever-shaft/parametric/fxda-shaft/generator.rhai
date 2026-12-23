// MISUMI cantilever shafts with pilot and retaining ring groove, stepped collar, 2019 US catalog p.920.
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
fn tail(text) {                 // the text after its first letter
    if text.len() < 2 { return ""; }
    text.sub_string(1)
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
// The first rule a whole code breaks; () when the generator makes it.
fn reading(text) {
    let at = letters_end(text);
    let typ = text.sub_string(0, at);
    let rest = text.sub_string(at);
    let wrong = "`" + text + "` is not a MISUMI cantilever shaft ordering code";
    if typ == "SLXNC" {
        let message = text + ": p.921 prints SLXNC once; the type table prints SLXNCA";
        return bad(message + "; did you mean SLXNCA" + rest + "?");
    }
    if typ == "HFXNCA" { return bad(text + ": no HFXNCA is offered: HFXCA has the fixed thread length only"); }
    let length_kind = table("types", typ, "thread");
    if length_kind == () || rest == "" { return bad(wrong); }
    parts_reading(text, typ, rest, length_kind.to_string())
}
fn written(y, f, g) {                 // Y is a number, F and G carry their letters
    if !decimal(y) { return false; }
    if !f.starts_with("F") || !decimal(tail(f)) { return false; }
    g.starts_with("G") && decimal(tail(g))
}
fn parts_reading(text, typ, rest, length_kind) {
    let page = " (2019 US catalog p.920)";
    let usage = typ + " is ordered as " + typ + "<No.>-<Y>-F<F>-G<G>";
    if length_kind == "configurable" { usage += "-N<N>"; }
    let parts = [];
    for part in rest.split("-") { parts.push(part); }
    let no = parts[0];
    let number = no;
    if no.ends_with("A") { number = no.sub_string(0, no.len() - 1); }
    if !whole(number) || parts.len() < 4 { return unread(usage + page); }
    let y = parts[1];
    let f = parts[2];
    let g = parts[3];
    if !written(y, f, g) { return unread(usage + page); }
    let n = "";
    let first = 4;
    if parts.len() > 4 && thread_field(parts[4]) {
        n = tail(parts[4]);
        first = 5;
    }
    let found = size_reading(typ, no, number, page);
    if found != () { return found; }
    found = thread_reading(text, typ, rest, length_kind, n, page);
    if found != () { return found; }
    let values = [["Y", y, "y"], ["F", tail(f), "f"], ["G", tail(g), "g"], ["N", n, "n"]];
    found = range_reading(text, typ, no, values, page);
    if found != () { return found; }
    let options = [];
    for i in first..parts.len() { options.push(parts[i]); }
    option_reading(text, typ, options, page)
}
fn thread_field(part) { part.starts_with("N") && decimal(tail(part)) }
fn size_reading(typ, no, number, page) {
    if table("sizes", no, "D") == () {
        let start = typ + no + ": ";
        if number + "A" == no && table("sizes", number, "D") != () {
            let message = start + "no No. " + no + " is listed for " + typ + page;
            return bad(message + "; did you mean " + typ + number + "?");
        }
        return bad(start + "No. " + no + " is not listed for " + typ + page);
    }
    let least = cell("types", typ, "d_least");
    let most = cell("types", typ, "no_most");
    let size = count_of(cell("sizes", no, "D"));
    if size < count_of(least) {
        let message = typ + no + ": " + typ + " is offered for D " + least;
        return bad(message + " and larger" + page);
    }
    if count_of(number) > count_of(most) {
        let message = typ + no + ": " + typ + " is offered for No. 3 to " + most;
        return bad(message + " only" + page);
    }
    ()
}
fn thread_reading(text, typ, rest, length_kind, n, page) {
    if length_kind == "configurable" && n == "" {
        let message = text + ": " + typ + " needs the thread length, -N<N> after -G<G>";
        return unread(message + page);
    }
    if length_kind == "fixed" && n != "" {
        let message = text + ": " + typ + " has the fixed thread length M x 1.5 and takes no N" + page;
        return bad(message + other_type(typ, rest));
    }
    ()
}
fn other_type(typ, rest) {            // the configurable thread type beside a fixed one
    let other = typ;
    if typ.ends_with("XCA") { other = typ.sub_string(0, typ.len() - 3) + "XNCA"; }
    if other == typ || table("types", other, "thread") == () { return ""; }
    "; did you mean " + other + rest + "?"
}
fn range_reading(text, typ, no, values, page) {
    for pair in values {
        if pair[0] == "N" && pair[1] == "" { continue; }
        let found = one_value(text, typ, no, pair, page);
        if found != () { return found; }
    }
    ()
}
fn one_value(text, typ, no, pair, page) {
    let letter = pair[0];
    let value = pair[1];
    if !whole(value) { return bad(text + ": " + letter + not_whole(value) + page); }
    let low = cell("sizes", no, pair[2] + "_min");
    let high = cell("sizes", no, pair[2] + "_max");
    if !outside(value, low, high) { return (); }
    let message = text + ": " + letter + " must be " + low;
    message += " to " + high + " for " + typ + no;
    bad(message + page)
}
fn not_whole(value) {
    if value.contains(".") { return " takes 1 mm steps"; }
    " is written without a leading zero"
}
fn outside(value, low, high) {
    if value.len() > 9 { return true; }
    let size = count_of(value);
    size < count_of(low) || size > count_of(high)
}
fn option_reading(text, typ, options, page) {
    let seen = [];
    for option in options {
        if option == "SET" {
            let message = text + ": SET adds a retaining ring, whose dimensions are not printed, so it is not modeled; ";
            return bad(message + "order the shaft without -SET" + page);
        }
        if option != "YKC" && option != "WSC" { return not_offered(text, typ, option, page); }
        if option == "WSC" && false { return bad(text + ": WSC applies to the standard and stepped types only" + page); }
        if seen.contains(option) { return bad(text + ": duplicate " + option); }
        seen.push(option);
    }
    ()
}
fn not_offered(text, typ, option, page) {
    let message = text + ": " + option + " is not an alteration of " + typ;
    message += "; the page lists YKC, WSC and SET";
    unread(message + page)
}
fn zero_led(code) {                   // a number that begins with 0 follows a hyphen
    for j in 0..code.len() - 2 {
        let pair = code.sub_string(j, 2);
        if pair == "-0" && digit_at(code, j + 2) { return true; }
    }
    false
}
fn digit_at(code, place) { digits(code.sub_string(place, 1)) }
fn suggest(text) {                    // one hyphen is missing: name the codes it stands for, when any
    let codes = [];
    for i in 1..text.len() {
        let before = text.sub_string(i - 1, 1);
        let after = text.sub_string(i, 1);
        if before == "-" || after == "-" { continue; }
        let code = text.sub_string(0, i) + "-" + text.sub_string(i);
        if zero_led(code) || reading(code) != () { continue; }
        codes.push(code);
    }
    if codes.len() == 0 { return false; }
    refuse("invalid", text + ": did you mean " + listed(codes) + "?");
}
fn listed(codes) {
    let names = codes[0];
    for i in 1..codes.len() {
        if i == codes.len() - 1 { names += " or "; } else { names += ", "; }
        names += codes[i];
    }
    names
}
fn resolve(fields) {
    let head = "HFXNCA";                // the second template of the round collar has no type field
    if fields.part_type != () { head = fields.part_type.to_string().to_upper(); }
    let text = head + fields.rest.to_upper();
    let found = reading(text);
    if found != () {
        if found.unknown { suggest(text); }
        refuse("invalid", found.message);
    }
    let at = letters_end(text);
    let typ = text.sub_string(0, at);
    let rest = text.sub_string(at);
    let parts = [];
    for part in rest.split("-") { parts.push(part); }
    let no = parts[0];
    let y = parts[1];
    let f = tail(parts[2]);
    let g = tail(parts[3]);
    let n = "";
    let wsc = 0;
    let ykc = false;
    for i in 4..parts.len() {
        let part = parts[i];
        if part.starts_with("N") { n = tail(part); }
        if part == "WSC" { wsc = 1; }
        if part == "YKC" { ykc = true; }
    }
    let number = typ + no + "-" + y + "-F" + f + "-G" + g;
    let thread_len = n;
    if n != "" { number += "-N" + n; }
    if ykc { number += "-YKC"; }
    if wsc == 1 { number += "-WSC"; }
    let thread_m = cell("sizes", no, "M");
    if n == "" {
        let factor = parse_float(cell("rules", "thread_factor", "value"));
        let long = factor * parse_int(thread_m);
        thread_len = long.to_string();
        if thread_len.ends_with(".0") { thread_len = thread_len.sub_string(0, thread_len.len() - 2); }
    }
    let flat_len = y;                       // W < V: the flats also cut the boss; W = V: they stay on the collar
    if parse_int(y) >= parse_int(cell("rules", "flats_from", "value")) { flat_len = cell("rules", "flats_length", "value"); }
    if parse_int(cell("sizes", no, "W")) >= parse_int(cell("sizes", no, "V")) { flat_len = cell("rules", "step_collar", "value"); }
    let desc = "MISUMI " + number + " cantilever shaft, 2019 US catalog p.920, thread M" + thread_m + ".";
    desc += " For a retaining ring (not included). The thread is a cosmetic thread; reliefs, chamfers, center holes and tolerances are not modeled.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, rest: rest, y_len: y, f_len: f, g_len: g, thread_len: thread_len, flat_len: flat_len, wsc: wsc };
    let props = #{ part_number: number, material: cell("types", typ, "material"), finish: cell("types", typ, "surface"), thread_size: "M" + thread_m, description: desc };
    #{ configuration: no, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
