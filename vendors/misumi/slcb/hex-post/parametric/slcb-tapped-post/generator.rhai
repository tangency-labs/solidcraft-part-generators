// MISUMI hexagonal posts, both ends tapped: 2019 US catalog pp.2208-2209.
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
fn on_step(value, step) {
    let q = value / step;
    (q - q.round()).abs() < 0.000001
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
    let value = parse_float(code.length);
    let items = text_or_blank("sizes", row, "lengths");
    if items != "" { return unlisted_length(typ, name, code, page, items); }
    let lo = num("ranges", row, "l_min");
    let hi = num("ranges", row, "l_max");
    let step = num("drawing", "l_step", "value");
    if code.extra == "LKC" { step = num("drawing", "lkc_step", "value"); }
    if value < lo || value > hi || !on_step(value, step) {
        let text = name + ": L must be " + shown(lo);
        text += " to " + shown(hi) + " mm in 0.5 mm steps, or 0.1 mm steps with LKC, for B ";
        return text + code.size + " " + page;
    }
    let top = num("drawing", "lvc_l_max", "value");
    if code.extra == "LVC" && value > top {
        return name + ": LVC is offered only for L up to " + shown(top) + " mm " + page;
    }
    ""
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
fn threads_problem(name, code, page) {
    let items = cell("sizes", "threads-" + code.size, "threads");
    for letter in ["M", "N"] {
        let size = code.m.size;
        if letter == "N" { size = code.n.size; }
        if listed(items, size) { continue; }
        let text = name + ": " + letter + " " + size + " is not listed for B ";
        return text + code.size + " " + page + "; listed: " + spelled(items);
    }
    let deep = code.m.deep || code.n.deep;
    if deep && code.size == "5" { return name + ": MD and ND are not available for B 5 " + page; }
    let fm = end_factor(code.m);
    let fn_ = end_factor(code.n);
    let least = parse_float(code.m.size) * fm + parse_float(code.n.size) * fn_;
    if parse_float(code.length) >= least - 0.000001 { return ""; }
    let text = name + ": L must be at least M x " + shown(fm);
    text += " + N x " + shown(fn_);
    text += " = " + shown(least) + " mm";
    if deep { text += ", with MD or ND,"; }
    text + " " + page
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let reason = table("absent", typ, "reason");
    if reason != () {
        let text = typ + ": the page has no type of this name (2019 US catalog p.";
        return text + cell("absent", typ, "page") + "); " + reason;
    }
    let code = split_code(rest);
    if code == () { return (); }
    let page = "(2019 US catalog p." + cell("types", typ, "page") + ")";
    let name = typ + rest;
    let found = size_problem(typ, name, code.size, page);
    if found == "" { found = thread_letters(typ, name, code, page); }
    if found == "" { found = alteration_problem(typ, name, code.extra, page); }
    if found == "" { found = length_problem(typ, name, code, page); }
    if found == "" && cell("types", typ, "form") == "threads" { found = threads_problem(name, code, page); }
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
    let typ = "";
    if fields.part_type != () { typ = fields.part_type.to_string().to_upper(); }
    if fields.absent_type != () { typ = fields.absent_type.to_string().to_upper(); }
    let rest = separated(fields.rest.to_string().to_upper());
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(rest);
    let form = cell("types", typ, "form");
    let sizes = form + "-" + code.size;
    let length = parse_float(code.length);
    let tail = code.size + "-" + shown(length);
    let m = #{ size: "", deep: false };
    let n = #{ size: "", deep: false };
    if form == "threads" {
        m = code.m;
        n = code.n;
        tail += "-" + spelled_thread("M", m);
        tail += "-" + spelled_thread("N", n);
    } else {
        m.size = cell("sizes", sizes, "thread");
        n.size = m.size;
    }
    if code.extra != "" { tail += "-" + code.extra; }
    let tap_m = thread_depth(sizes, m);
    let tap_n = thread_depth(sizes, n);
    let row = "M" + m.size + "-N" + n.size;
    let bore_m = tap_m;
    let bore_n = tap_n;
    if tap_m + tap_n >= length - 0.000001 {      // the two thread depths meet: one bore, or the smaller one opens into the larger
        if m.size == n.size { row = "M" + m.size + "-through"; }
        if parse_float(m.size) < parse_float(n.size) { bore_m += 1.0; }
        if parse_float(n.size) < parse_float(m.size) { bore_n += 1.0; }
    }
    let number = typ + tail;
    let params = #{ part_type: typ, rest: tail, b: parse_float(code.size), length: length, tap_m: tap_m, tap_n: tap_n, bore_m: bore_m, bore_n: bore_n };
    params.thread_m = parse_float(m.size);
    params.thread_n = parse_float(n.size);
    params.drill_m = num("taps", m.size, "drill");
    params.drill_n = num("taps", n.size, "drill");
    let desc = "MISUMI " + number + " hexagonal post, both ends tapped, 2019 US catalog p." + cell("types", typ, "page");
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    desc += " Threads are cosmetic on approximate tap drill bores that end at the printed thread depth; the real drill goes deeper";
    desc += " and may go through on short posts. End chamfers are left out.";
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface_treatment: cell("types", typ, "surface"),
        m_thread: "M" + m.size, n_thread: "M" + n.size, description: desc };
    let limit = tolerance(form, length, code.extra);
    if limit != "" { props.l_tolerance = "+/-" + limit + " mm"; }
    #{ configuration: row, parameters: params, properties: props }
}
fn spelled_thread(letter, end) {
    if end.deep { return letter + "D" + end.size; }
    letter + end.size
}
fn thread_depth(sizes, end) {         // the printed depth of the small posts, else M x 2, or M x 3 with MD and ND
    let printed = text_or_blank("sizes", sizes, "depth");
    if printed != "" { return parse_float(printed); }
    parse_float(end.size) * end_factor(end)
}
fn end_factor(end) {                  // M x 2, or M x 3 with MD or ND: each deepens its own end
    let factor = "tap_factor";
    if end.deep { factor = "altered_factor"; }
    num("drawing", factor, "value")
}
fn fields(configuration, parameters) { #{ part_type: parameters.part_type, rest: parameters.rest } }
