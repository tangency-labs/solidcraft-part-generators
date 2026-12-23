// MISUMI cover screws: 2019 US catalog p.2400 and p.2401. The three cover screw designs share this text; their tables differ.
// Code: <type><M>-<thread length>-<L>; CBBT has a fixed thread length and only L in the code.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    value
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn whole(text) {                        // a number of millimeters without a leading zero
    if !digits(text) { return false; }
    text == "0" || !text.starts_with("0")
}
fn written(text) {                      // starts with a digit; the template also takes letters in a text field, so it is checked here
    if text == "" || text.len() > 6 || text.starts_with(".") { return false; }
    for c in text.split("") { if c != "" && !("0123456789.".contains(c)) { return false; } }
    true
}
fn shaped(size, first, second) {
    if !digits(size) || size.len() > 2 || !written(first) { return false; }
    second == "" || written(second)
}
fn spelled(items, last) {               // "a, b" and the word before the last one
    let text = "";
    for i in 0..items.len() {
        if i > 0 && i == items.len() - 1 { text += last; }
        if i > 0 && i < items.len() - 1 { text += ", "; }
        text += items[i];
    }
    text
}
fn style(typ) { table("types", typ, "style") }
fn page_of(typ) { "(2019 US catalog p." + table("types", typ, "page").to_string() + ")" }
fn row_key(typ, size) { table("types", typ, "family") + size }
fn size_names(typ) { table("types", typ, "sizes").split("|") }
fn thread_lengths(typ, size) {          // the printed thread lengths of a size, as texts
    let out = [];
    let lists = table("sizes", row_key(typ, size), "lists");
    if lists == () { return out; }
    for entry in lists.split("|") { out.push(entry.split(":")[0]); }
    out
}
fn lengths_of(typ, size, tlen) {      // the printed L of a size and thread length; [] when there is none
    let lists = table("sizes", row_key(typ, size), "lists");
    if lists == () { return []; }
    for entry in lists.split("|") {
        let parts = entry.split(":");
        if parts[0] == tlen { return parts[1].split("/"); }
    }
    []
}
fn write(typ, size, tlen, length) {
    let code = typ + size + "-";
    if style(typ) != "fixed" && tlen != "" { code += tlen + "-"; }
    code + length
}
fn inside(key, what, value) {
    let low = tnum("sizes", key, what + "_min");
    let high = tnum("sizes", key, what + "_max");
    value >= low && value <= high
}
fn offered(typ, size, tlen, length) {
    if style(typ) != "range" { return lengths_of(typ, size, tlen).contains(length); }
    if !whole(tlen) || !whole(length) { return false; }
    let key = row_key(typ, size);
    let t = parse_int(tlen);
    let l = parse_int(length);
    if !inside(key, "thread", t) || !inside(key, "length", l) { return false; }
    t <= l
}
fn meant(typ, size, tlen, length) {
    if !offered(typ, size, tlen, length) { return ""; }
    "; did you mean " + write(typ, size, tlen, length) + "?"
}
fn others(typ, size, length) {          // the other screws of the size that the page lists with this L
    let codes = [];
    for tlen in thread_lengths(typ, size) {
        if offered(typ, size, tlen, length) { codes.push(write(typ, size, tlen, length)); }
    }
    if codes.len() == 0 { return ""; }
    "; L " + length + " mm is offered as " + spelled(codes, " or ")
}
fn fixed_problem(name, typ, size, tlen, length) {
    let fixed = thread_lengths(typ, size)[0];
    if tlen != "" {
        let text = name + ": " + typ + " takes no thread length; for M";
        text += size + " it is always " + fixed;
        text += " mm " + page_of(typ);
        if tlen == fixed { return text + meant(typ, size, fixed, length); }
        return text + meant("FCBBS", size, tlen, length);
    }
    let lengths = lengths_of(typ, size, fixed);
    if lengths.contains(length) { return ""; }
    let text = name + ": L " + length + " mm is not listed for M";
    text += size + " " + page_of(typ);
    text += "; listed: " + spelled(lengths, ", ");
    if offered("FCBBS", size, fixed, length) {
        text += "; L " + length + " mm is offered as ";
        text += write("FCBBS", size, fixed, length);
    }
    text
}
fn list_problem(name, typ, size, tlen, length) {
    let lengths = lengths_of(typ, size, tlen);
    if lengths.len() == 0 {
        let text = name + ": thread length " + tlen + " mm is not listed for M";
        text += size + " " + page_of(typ);
        text += "; listed: " + spelled(thread_lengths(typ, size), ", ");
        return text + meant(typ, size, length, tlen);
    }
    if lengths.contains(length) { return ""; }
    let text = name + ": L " + length + " mm is not listed for M";
    text += size + " with thread length " + tlen;
    text += " mm " + page_of(typ);
    text += "; listed: " + spelled(lengths, ", ");
    text + others(typ, size, length)
}
fn outside(name, what, value, typ, size, column) {
    let key = row_key(typ, size);
    let text = name + ": " + what + " " + value;
    text += " mm is outside the printed range ";
    text += tnum("sizes", key, column + "_min").to_string() + " to ";
    text += tnum("sizes", key, column + "_max").to_string() + " mm for M";
    text + size + " " + page_of(typ)
}
fn range_problem(name, typ, size, tlen, length) {
    let key = row_key(typ, size);
    if !whole(tlen) || !whole(length) {
        let text = name + ": the thread length and L come in 1 mm steps ";
        text += page_of(typ) + ", such as ";
        let low = tnum("sizes", key, "thread_min").to_string();
        let high = tnum("sizes", key, "length_max").to_string();
        return text + write(typ, size, low, high);
    }
    let near = meant(typ, size, length, tlen);
    if !inside(key, "thread", parse_int(tlen)) { return outside(name, "thread length", tlen, typ, size, "thread") + near; }
    if !inside(key, "length", parse_int(length)) { return outside(name, "L", length, typ, size, "length") + near; }
    if parse_int(tlen) <= parse_int(length) { return ""; }
    let text = name + ": thread length " + tlen + " mm is longer than L ";
    text += length + " mm; the page allows at most L ";
    text + page_of(typ) + near
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, size, tlen, length) {
    let name = typ + size + "-";
    if tlen != "" { name += tlen + "-"; }
    name += length;
    if !size_names(typ).contains("M" + size) {
        let text = name + ": M" + size + " is not listed " + page_of(typ);
        return text + "; listed: " + spelled(size_names(typ), ", ");
    }
    let kind = style(typ);
    if kind == "fixed" { return fixed_problem(name, typ, size, tlen, length); }
    if kind == "list" { return list_problem(name, typ, size, tlen, length); }
    range_problem(name, typ, size, tlen, length)
}
fn is_code(typ, rest) {                 // rest: <M>-<L> for CBBT, <M>-<thread length>-<L> for the others, exactly as printed
    let parts = rest.split("-");
    let count = 3;
    if style(typ) == "fixed" { count = 2; }
    if parts.len() != count { return false; }
    if count == 2 { return shaped(parts[0], parts[1], "") && problem(typ, parts[0], "", parts[1]) == ""; }
    if parts[2] == "" || !shaped(parts[0], parts[1], parts[2]) { return false; }
    problem(typ, parts[0], parts[1], parts[2]) == ""
}
fn suggest_or(typ, rest, otherwise) {   // names every real code with one more hyphen; always refuses
    let codes = [];
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if is_code(typ, code) { codes.push(typ + code); }
    }
    if codes.len() == 0 { refuse("invalid", otherwise); }
    refuse("invalid", typ + rest + ": did you mean " + spelled(codes, " or ") + "?");
}
fn suggest(typ, rest) { suggest_or(typ, rest, "`" + typ + rest + "` is not a MISUMI cover screw ordering code"); }
fn missing(typ, size, length) {         // one length only, of a type whose code has two
    if !size_names(typ).contains("M" + size) { return problem(typ, size, "", length); }
    let text = typ + size + "-" + length + ": the thread length is missing; the code is ";
    text += typ + size + "-<thread length>-<L> ";
    text += page_of(typ);
    if style(typ) == "list" { text += others(typ, size, length); }
    text
}
fn description(typ, number) {
    let text = "MISUMI " + number + " " + table("types", typ, "name");
    text += ", 2019 US catalog " + page_of(typ).sub_string(17, 6);
    text += ". Printed sizes; the shank between the head and the thread is thinner than the thread, L is measured from the seat to the tip. ";
    text += "The thread is a plain cylinder at its major diameter. Not modeled: helix, end chamfer, knurl and the cone under the hexagon. ";
    text += "The depth of the hexagon (FGUTM, FGUTS, GUTBG) and the top of the button head are scaled from the catalog drawing, not printed. ";
    text + "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let size = fields.size_code.to_string();
    let first = fields.first_code.to_string();
    let second = "";
    if fields.second_code != () { second = fields.second_code.to_string(); }
    let rest = size + "-" + first;
    if second != "" { rest += "-" + second; }
    if !shaped(size, first, second) { suggest(typ, rest.to_upper()); }
    let fixed = style(typ) == "fixed";
    if second == "" && !fixed { suggest_or(typ, rest, missing(typ, size, first)); }

    let tlen = first;
    let length = second;
    if second == "" { tlen = ""; length = first; }
    let wrong = problem(typ, size, tlen, length);
    if wrong != "" { refuse("invalid", wrong); }
    if fixed { tlen = thread_lengths(typ, size)[0]; }

    let thread_mm = parse_float(tlen);
    let length_mm = parse_float(length);
    let neck = length_mm - thread_mm;
    let relieved = 1;
    if neck <= 0.0 { relieved = 0; neck = 1.0; }        // threaded up to the head: the feature is off, its sketch stays valid
    let number = write(typ, size, tlen, length);
    let shown = "NONE";
    if second != "" { shown = second; }
    let params = #{ part_type: typ, size_code: size, first_code: first, second_code: shown, thread_length: thread_mm, length: length_mm, neck: neck, relieved: relieved };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), strength_class: table("types", typ, "strength_class"), thread_size: "M" + size + ", thread length " + tlen + " mm", description: description(typ, number) };
    #{ configuration: row_key(typ, size), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let second = ();
    if parameters.second_code != "NONE" { second = parameters.second_code; }
    #{ part_type: parameters.part_type, size_code: parameters.size_code, first_code: parameters.first_code, second_code: second }
}
