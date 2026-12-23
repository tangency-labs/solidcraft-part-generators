// MISUMI adjusting bolts, 2019 US catalog pp.1710 and 1711. Both designs of this generator use this reader; their tables differ.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    // Numeric table cells already carry a number; preserve its runtime type.
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn listed(items, wanted) {
    for item in items.to_string().split("|") {
        if item == wanted { return true; }
    }
    false
}
fn joined(items) {
    let text = "";
    for item in items {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn whole(text) {                        // a length as the catalog prints it: digits, no leading zero
    digits(text) && !text.starts_with("0")
}
fn shaped(m, length) {                  // the template also takes letters in a text field, so the shape is checked here
    if !digits(m) || length == "" || length.starts_with(".") { return false; }
    for c in length.split("") { if c != "" && !("0123456789.".contains(c)) { return false; } }
    true
}
fn instead(typ, key, tail) {            // the codes to order instead of one with a dash: the same thread first, else the other one
    let there = table("sizes", key, "offered").to_string().split("|");
    let same = [];
    let every = [];
    for other in there {
        every.push(other + tail);
        if table("types", other, "thread") == table("types", typ, "thread") { same.push(other + tail); }
    }
    if same.len() > 0 { return joined(same); }
    joined(every)
}
fn length_problem(name, typ, m, length) {
    let page = "(2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    let key = table("types", typ, "family") + "-" + m;
    if !whole(length) {
        let text = name + ": L " + length;
        return text + " is not a whole number of millimeters, such as 25 " + page;
    }
    let value = parse_int(length);
    if value < tnum("sizes", key, "l_min") || value > tnum("sizes", key, "l_max") {
        let text = name + ": L " + length + " mm is outside the printed range ";
        text += table("sizes", key, "l_min").to_string() + " to ";
        text += table("sizes", key, "l_max").to_string() + " mm for M";
        return text + m + " " + page;
    }
    let over = parse_int(length.sub_string(length.len() - 1));
    if over >= 5 { over = over - 5; }
    if over == 0 { return ""; }
    let below = value - over;
    let above = below + 5;
    let text = name + ": L is offered in 5 mm steps " + page;
    text += "; did you mean " + typ + m + "-";
    text += below.to_string() + " or " + typ + m;
    text + "-" + above.to_string() + "?"
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, m, length) {
    let page = "(2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    let key = table("types", typ, "family") + "-" + m;
    let name = typ + m + "-" + length;
    let types = table("sizes", key, "offered");
    if types == () {
        let text = name + ": M" + m + " is not listed for ";
        text += typ + " " + page + "; listed: ";
        return text + joined(table("types", typ, "sizes").to_string().split("|"));
    }
    let wrong = length_problem(name, typ, m, length);
    if wrong != "" { return wrong; }
    if listed(types, typ) { return ""; }
    let text = name + ": M" + m + " is not offered as ";
    text += typ + " " + page + "; offered: ";
    text + instead(typ, key, m + "-" + length)
}
fn reason(typ, rest) {                  // rest: <M>-<L>, written as printed: why it is not offered, or ""; () when it is written otherwise
    let parts = rest.split("-");
    if parts.len() != 2 { return (); }
    if !shaped(parts[0], parts[1]) || parts[0].len() > 3 || parts[1].len() > 6 { return (); }
    problem(typ, parts[0], parts[1])
}
fn is_code(typ, rest) {
    let wrong = reason(typ, rest);
    wrong != () && wrong == ""
}
fn leading_letters(rest) {
    let count = 0;
    for c in rest.split("") {
        if c == "" { continue; }
        if !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(c)) { break; }
        count += 1;
    }
    count
}
fn whole_type(typ, rest) {              // [type, rest] when the letters after the type belong to it: AJST-MF8-25, or AJSTCF-620 read as AJSTC
    let count = leading_letters(rest);
    if count == 0 { return [typ, rest]; }
    let other = typ + rest.sub_string(0, count);
    if table("types", other, "family") == () { return [typ, rest]; }
    let tail = rest.sub_string(count);
    if tail.starts_with("-") { tail = tail.sub_string(1); }
    if is_code(other, tail) { refuse("invalid", typ + "-" + rest + ": did you mean " + other + tail + "?"); }
    let wrong = reason(other, tail);
    if wrong != () { refuse("invalid", wrong); }
    [other, tail]
}
fn suggest(kind, tail) {                // the code lacks a hyphen: names the real code with one more; always refuses
    let read = whole_type(kind, tail);
    let typ = read[0];
    let rest = read[1];
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI AJST, AJSTC, AJSTR, AJKTN and AJSTK adjusting bolt ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn describe(typ, number) {
    let text = "MISUMI " + number + " adjusting bolt, ";
    text += table("types", typ, "head") + ", 2019 US catalog p.";
    text += table("types", typ, "page").to_string() + ". ";
    text += table("texts", "note", "text");
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let m = fields.size_code.to_string();
    let length = fields.length_code.to_string();
    if !shaped(m, length) { suggest(typ, m.to_upper() + "-" + length.to_upper()); }
    let wrong = problem(typ, m, length);
    if wrong != "" { refuse("invalid", wrong); }

    let key = table("types", typ, "family") + "-" + m;
    let kind = table("types", typ, "thread");
    let row = key;
    if kind == "fine" { row += "-fine"; }
    let number = typ + m + "-" + length;
    let params = #{ part_type: typ, size_code: m, length_code: length, length: parse_float(length) };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), thread_size: table("sizes", key, kind), description: describe(typ, number) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length_code: parameters.length_code }
}
