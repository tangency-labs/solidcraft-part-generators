// MISUMI hexagonal posts, one end threaded, one end tapped: 2019 US catalog pp.2208-2209.
// The words and the order of every refusal are the checker's (src/catalogue.py).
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
fn num(tbl, key, column) { parse_float(cell(tbl, key, column)) }
fn text_or_blank(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () { return ""; }
    value.to_string()
}
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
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
fn number_shaped(text) {                 // 0, 15, 210.5: no leading zero, at most three decimals
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) { return false; }
    if parts[0].len() > 4 || (parts[0].len() > 1 && parts[0].starts_with("0")) { return false; }
    parts.len() == 1 || (digits(parts[1]) && parts[1].len() <= 3)
}
fn thread_shaped(text) {
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) || parts[0].len() > 2 { return false; }
    parts.len() == 1 || (digits(parts[1]) && parts[1].len() == 1)
}
fn extra_shaped(text) {
    if text == "" { return false; }
    let first = text.sub_string(0, 1);
    if !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(first)) { return false; }
    if first == "M" || first == "N" {      // a thread in the wrong place or with a missing hyphen is no alteration
        let tail = text.sub_string(1);
        if tail.starts_with("D") { tail = tail.sub_string(1); }
        if tail != "" && digits(tail.sub_string(0, 1)) { return false; }
    }
    for c in text.split("") { if c != "" && !("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.".contains(c)) { return false; } }
    true
}
fn thread_part(parts, at, letter) {      // M4 or MD4 at this place; () when it is written in another way
    if at >= parts.len() || !parts[at].starts_with(letter) { return (); }
    let size = parts[at].sub_string(1);
    let deep = size.starts_with("D");
    if deep { size = size.sub_string(1); }
    if !thread_shaped(size) { return (); }
    #{ size: size, deep: deep }
}
// B-L[-M][-N][-alterations]; () when the text is not written this way
fn split_code(rest) {
    let parts = rest.split("-");
    if parts.len() < 2 { return (); }
    if !number_shaped(parts[0]) || !number_shaped(parts[1]) { return (); }
    let at = 2;
    let m = thread_part(parts, at, "M");
    if m != () { at += 1; }
    let n = thread_part(parts, at, "N");
    if n != () { at += 1; }
    let extra = "";
    while at < parts.len() {
        if !extra_shaped(parts[at]) { return (); }
        if extra != "" { extra += "-"; }
        extra += parts[at];
        at += 1;
    }
    #{ size: parts[0], length: parts[1], m: m, n: n, extra: extra }
}
fn shown(value) {
    let text = value.to_string();
    if text.ends_with(".0") { text = text.sub_string(0, text.len() - 2); }
    text
}
fn order(typ) {
    let text = typ + "<B>-<L>";
    if cell("types", typ, "form") == "threads" { text += "-M<M>-N<N>"; }
    text
}
fn size_problem(typ, name, size, page) {
    let form = cell("types", typ, "form");
    let all = cell("lists", form, "items");
    if !listed(all, size) { return name + ": B " + size + " mm is not listed " + page + "; listed: " + spelled(all); }
    let only = text_or_blank("types", typ, "only_b");
    if only != "" && size != only {
        let text = name + ": B 4 and 5 are offered only as SLCB and SLCG " + page;
        return text + "; " + typ + " has B " + only + " only";
    }
    if size == text_or_blank("types", typ, "not_b") {
        return name + ": B " + size + " is not available in aluminum alloy " + page;
    }
    ""
}
fn thread_letters(typ, name, code, page) {      // M and N belong to the types with configurable threads, both of them, and to no other
    let form = cell("types", typ, "form");
    if form == "threads" {
        if code.m != () && code.n != () { return ""; }
        let text = name + ": M and N are both needed; the code is " + order(typ);
        return text + " " + page + "; with a fixed thread it is " + cell("types", typ, "configurable_type");
    }
    if code.m == () && code.n == () { return ""; }
    let text = name + ": " + typ + " takes no M or N, its thread is M";
    text += cell("sizes", form + "-" + code.size, "thread");
    text += " for B " + code.size + " " + page;
    let other = text_or_blank("types", typ, "threads_type");
    if other != "" { text += "; with chosen threads it is " + other; }
    text
}
fn alteration_problem(typ, name, extra, page) {
    if extra == "" { return ""; }
    let form = cell("types", typ, "form");
    if form == "small" || form == "stud" { return name + ": no alteration is printed for " + typ + " " + page; }
    if extra.contains("-") { return name + ": the page shows a code with one alteration only, not " + extra + " " + page; }
    if extra != "LKC" && extra != "LVC" {
        let text = name + ": the alteration " + extra + " is not printed for ";
        return text + typ + " " + page + "; printed: LKC, LVC";
    }
    if form == "selectable" {
        let text = name + ": " + extra + " is not available for the types with selectable L ";
        return text + page + "; with configurable L it is " + cell("types", typ, "configurable_type");
    }
    ""
}
fn length_problem(typ, name, code, page) {
    let form = cell("types", typ, "form");
    let row = form + "-" + code.size;
    let items = text_or_blank("sizes", row, "lengths");
    unlisted_length(typ, name, code, page, items)
}
fn unlisted_length(typ, name, code, page, items) {
    let value = shown(parse_float(code.length));
    if listed(items, value) { return ""; }
    let text = name + ": L " + code.length + " mm is not listed for B ";
    text += code.size + " " + page;
    text += "; listed: " + spelled(items);
    let other = text_or_blank("types", typ, "configurable_type");
    if other == "" { return text; }
    let near = code.size + "-" + value;
    if problem(other, near) == "" { text += "; it is offered as " + other + near; }
    text
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let code = split_code(rest);
    if code == () { return (); }
    let page = "(2019 US catalog p." + cell("types", typ, "page") + ")";
    let name = typ + rest;
    let found = size_problem(typ, name, code.size, page);
    if found == "" { found = thread_letters(typ, name, code, page); }
    if found == "" { found = alteration_problem(typ, name, code.extra, page); }
    if found == "" { found = length_problem(typ, name, code, page); }
    found
}
fn separated(rest) {                     // one separator between the type and the rest is not part of the code
    for mark in [" ", "-", "_", "/", "."] {
        if rest.starts_with(mark) { return rest.sub_string(1); }
    }
    rest
}
fn suggest(typ, rest) {                  // one hyphen is missing: names every real code with one more; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        if rest.sub_string(i - 1, 1) == "-" || rest.sub_string(i, 1) == "-" { continue; }
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if problem(typ, code) != "" { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI hexagonal post ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn tolerance(form, length, extra) {      // the printed tolerance of L; "" when the page prints none for this length
    if form == "small" || form == "stud" { return cell("tolerance", "small", "normal"); }
    let column = "normal";
    if extra == "LKC" { column = "lkc"; }
    for key in ["short", "middle", "long"] {
        let from = num("tolerance", key, "l_from");
        let to = num("tolerance", key, "l_to");
        if length >= from && length <= to { return cell("tolerance", key, column); }
    }
    ""
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = separated(fields.rest.to_string().to_upper());
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(rest);
    let sizes = "stud-" + code.size;
    let length = parse_float(code.length);
    let tail = code.size + "-" + shown(length);
    let size = cell("sizes", sizes, "thread");
    let depth = num("sizes", sizes, "depth");
    let short = table("short", shown(length), "depth");
    if short != () { depth = parse_float(short.to_string()); }      // L 5 and 6
    let number = typ + tail;
    let params = #{ part_type: typ, rest: tail, b: parse_float(code.size), length: length, thread_len: depth };
    params.thread_m = parse_float(size);
    params.drill_m = num("taps", size, "drill");
    let desc = "MISUMI " + number + " hexagonal post, one end threaded, one end tapped, 2019 US catalog p.2208";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    desc += " Threads are cosmetic; the bore ends at the printed thread depth and the real drill goes deeper.";
    desc += " End chamfers and the neck under the stud thread are left out.";
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface_treatment: cell("types", typ, "surface"),
        m_thread: "M" + size, description: desc };
    props.l_tolerance = "+/-" + tolerance("stud", length, "") + " mm";
    #{ configuration: code.size, parameters: params, properties: props }
}
fn fields(configuration, parameters) { #{ part_type: parameters.part_type, rest: parameters.rest } }
