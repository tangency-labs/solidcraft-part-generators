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
    length_kind = length_kind.to_string();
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
    if !(decimal(y) && f.starts_with("F") && decimal(tail(f)) && g.starts_with("G") && decimal(tail(g))) { return unread(usage + page); }
    f = tail(f);
    g = tail(g);
    let options = [];
    let n = "";
    for i in 4..parts.len() {
        let part = parts[i];
        if i == 4 && part.starts_with("N") && decimal(tail(part)) { n = tail(part); continue; }
        options.push(part);
    }
    if table("sizes", no, "D") == () {
        let start = typ + no + ": ";
        if number + "A" == no && table("sizes", number, "D") != () {
            return bad(start + "no No. " + no + " is listed for " + typ + page + "; did you mean " + typ + number + "?");
        }
        return bad(start + "No. " + no + " is not listed for " + typ + page);
    }
    let least = cell("types", typ, "d_least");
    let most = cell("types", typ, "no_most");
    if count_of(cell("sizes", no, "D")) < count_of(least) { return bad(typ + no + ": " + typ + " is offered for D " + least + " and larger" + page); }
    if count_of(number) > count_of(most) { return bad(typ + no + ": " + typ + " is offered for No. 3 to " + most + " only" + page); }
    if length_kind == "configurable" && n == "" { return unread(text + ": " + typ + " needs the thread length, -N<N> after -G<G>" + page); }
    if length_kind == "fixed" && n != "" {
        let message = text + ": " + typ + " has the fixed thread length M x 1.5 and takes no N" + page;
        let other = typ;
        if typ.ends_with("XCA") { other = typ.sub_string(0, typ.len() - 3) + "XNCA"; }
        if other != typ && table("types", other, "thread") != () { message += "; did you mean " + other + rest + "?"; }
        return bad(message);
    }
    for pair in [["Y", y, "y"], ["F", f, "f"], ["G", g, "g"], ["N", n, "n"]] {
        let letter = pair[0];
        let value = pair[1];
        if letter == "N" && value == "" { continue; }
        if !whole(value) {
            let why = " is written without a leading zero";
            if value.contains(".") { why = " takes 1 mm steps"; }
            return bad(text + ": " + letter + why + page);
        }
        let low = cell("sizes", no, pair[2] + "_min");
        let high = cell("sizes", no, pair[2] + "_max");
        let size = count_of(value);
        if value.len() > 9 || size < count_of(low) || size > count_of(high) {
            return bad(text + ": " + letter + " must be " + low + " to " + high + " for " + typ + no + page);
        }
    }
    let seen = [];
    for option in options {
        if option == "SET" {
            let message = text + ": SET adds a retaining ring, whose dimensions are not printed, so it is not modeled; ";
            return bad(message + "order the shaft without -SET" + page);
        }
        if option != "YKC" && option != "WSC" {
            return unread(text + ": " + option + " is not an alteration of " + typ + "; the page lists YKC, WSC and SET" + page);
        }
        if option == "WSC" && false { return bad(text + ": WSC applies to the standard and stepped types only" + page); }
        for had in seen {
            if had == option { return bad(text + ": duplicate " + option); }
        }
        seen.push(option);
    }
    ()
}
fn suggest(text) {                    // one hyphen is missing: name the codes it stands for, when any
    let codes = [];
    for i in 1..text.len() {
        let before = text.sub_string(i - 1, 1);
        let after = text.sub_string(i, 1);
        if before == "-" || after == "-" { continue; }
        let code = text.sub_string(0, i) + "-" + text.sub_string(i);
        let zero = false;
        for j in 0..code.len() - 2 {
            if code.sub_string(j, 2) == "-0" && digits(code.sub_string(j + 2, 1)) { zero = true; }
        }
        if zero || reading(code) != () { continue; }
        codes.push(code);
    }
    if codes.len() == 0 { return false; }
    let names = codes[0];
    for i in 1..codes.len() {
        if i == codes.len() - 1 { names += " or "; } else { names += ", "; }
        names += codes[i];
    }
    refuse("invalid", text + ": did you mean " + names + "?");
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
