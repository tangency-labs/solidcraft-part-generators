// MISUMI circular posts, both ends threaded (NETL and NETPS and their forms): MISUMI 2019 US catalog pp.2220-2221.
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
    for c in text.split("") { if c != "" && !("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.".contains(c)) { return false; } }
    true
}
fn after(part, letters) {                // the number after these letters, "" when the part is written in another way
    if !part.starts_with(letters) { return ""; }
    let text = part.sub_string(letters.len());
    if !number_shaped(text) { return ""; }
    text
}
// D-L-F[-G][-SC]-M-N[-alterations]; () when the text is not written this way
fn split_code(rest) {
    let parts = rest.split("-");
    if parts.len() < 5 { return (); }
    let size = parts[0];
    let length = parts[1];
    if !number_shaped(size) || !number_shaped(length) { return (); }
    let f = after(parts[2], "F");
    if f == "" { return (); }
    let at = 3;
    let g = after(parts[at], "G");
    if g != "" { at += 1; }
    let sc = "";
    if at < parts.len() {
        sc = after(parts[at], "SC");
        if sc != "" { at += 1; }
    }
    if at + 2 > parts.len() { return (); }
    let first = parts[at];
    let second = parts[at + 1];
    if !first.starts_with("M") || !second.starts_with("N") { return (); }
    let m = first.sub_string(1);
    let n = second.sub_string(1);
    if !thread_shaped(m) || !thread_shaped(n) { return (); }
    let extra = "";
    let i = at + 2;
    while i < parts.len() {
        if !extra_shaped(parts[i]) { return (); }
        if extra != "" { extra += "-"; }
        extra += parts[i];
        i += 1;
    }
    #{ size: size, length: length, f: f, g: g, sc: sc, m: m, n: n, extra: extra }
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
fn order(kind, flats) {
    let text = "D-L-F";
    if kind == "P" { text += "-G"; }
    if flats == "yes" { text += "-SC"; }
    text + "-M-N"
}
fn range_problem(name, sheet, size, letter, text, low, high) {
    if text == "" { return ""; }
    let lo = num(sheet, size, low);
    let hi = num(sheet, size, high);
    let value = parse_float(text);
    if value >= lo && value <= hi && on_step(value, 0.5) { return ""; }
    let out = name + ": " + letter + " must be " + shown(lo);
    out += " to " + shown(hi) + " mm in 0.5 mm steps for D ";
    out + size + " "
}
fn thread_problem(name, sheet, size, letter, text, column) {
    let items = cell(sheet, size, column);
    if listed(items, text) { return ""; }
    let out = name + ": " + letter + text + " is not listed for D ";
    out + size + " "
}
// Why the catalog does not offer the code, or "" when it does; () when it is not written as a code. The checker gives the same words.
fn problem(typ, rest) {
    let other = table("absent", typ, "with_flats");
    if other != () {
        let text = typ + ": both thread lengths are configurable without wrench flats only as PETP and SETP (2019 US catalog p.2221); ";
        return text + "with wrench flats this material is " + other.to_string();
    }
    let code = split_code(rest);
    if code == () { return (); }
    let kind = cell("types", typ, "kind");
    let flats = cell("types", typ, "flats");
    let page = "(2019 US catalog p." + cell("types", typ, "page") + ")";
    let name = typ + rest;
    if code.extra != "" { return name + ": the alteration " + code.extra + " is not modeled " + page; }
    let sheet = "sizes";
    if kind == "P" { sheet = "psizes"; }
    let size = code.size;
    if table(sheet, size, "w") == () {
        let text = name + ": D " + size + " mm is not listed " + page;
        return text + "; listed: " + spelled(cell("lists", "D", "items"));
    }
    if parse_float(size) >= 35.0 && cell("types", typ, "large") == "no" {
        return name + ": D 35 and larger is offered only for the five-letter types starting with N, E or P " + page;
    }
    if flats == "yes" && code.sc == "" {
        return name + ": SC is missing; " + typ + " is ordered " + order(kind, flats) + " " + page;
    }
    if flats == "no" && code.sc != "" {
        let text = name + ": " + typ + " has no wrench flats and takes no SC; the type with flats is ";
        return text + typ + "S " + page;
    }
    if kind == "P" && code.g == "" {
        return name + ": G is missing; " + typ + " is ordered " + order(kind, flats) + " " + page;
    }
    if kind != "P" && code.g != "" {
        return name + ": " + typ + " takes no G; it is ordered " + order(kind, flats) + " " + page;
    }
    let step = num(sheet, size, "l_step");
    let lo = num(sheet, size, "l_min");
    let hi = num(sheet, size, "l_max");
    let length = parse_float(code.length);
    if length < lo || length > hi || !on_step(length, step) {
        let text = name + ": L must be " + shown(lo);
        text += " to " + shown(hi) + " mm in " + shown(step);
        return text + " mm steps for D " + size + " " + page;
    }
    let wrong = range_problem(name, sheet, size, "F", code.f, "f_min", "f_max");
    if wrong != "" { return wrong + page; }
    if code.g != "" {
        wrong = range_problem(name, sheet, size, "G", code.g, "g_min", "g_max");
        if wrong != "" { return wrong + page; }
    }
    if code.sc != "" {
        let top = num(sheet, size, "sc_max");
        let sc = parse_float(code.sc);
        if sc > top || !on_step(sc, 0.5) {
            let text = name + ": SC must be 0 to " + shown(top);
            return text + " mm in 0.5 mm steps for D " + size + " " + page;
        }
        if sc + num(sheet, size, "l1") > length + 0.000001 {
            return name + ": SC must not be more than L - " + cell(sheet, size, "l1") + " " + page;
        }
    }
    let n_column = "n";
    if kind == "P" { n_column = "m"; }
    wrong = thread_problem(name, sheet, size, "M", code.m, "m");
    if wrong != "" { return wrong + page + "; listed: " + spelled(cell(sheet, size, "m")); }
    wrong = thread_problem(name, sheet, size, "N", code.n, n_column);
    if wrong != "" { return wrong + page + "; listed: " + spelled(cell(sheet, size, n_column)); }
    if kind != "P" { return tap_rules(name, sheet, code, page); }
    ""
}
fn tap_rules(name, sheet, code, page) {
    let n = parse_float(code.n);
    let length = parse_float(code.length);
    if length < n * 3.0 + 2.0 - 0.000001 {
        return name + ": L must be at least N x 3 + 2 = " + shown(n * 3.0 + 2.0) + " " + page;
    }
    if code.sc == "" { return ""; }
    let near = length - parse_float(code.sc) <= n * 3.0 + 0.000001;
    let thin = num(sheet, code.size, "w") - n < 2.0 - 0.000001;
    if near && thin {
        let text = name + ": when L - SC is N x 3 or less, W - N must be 2 or more; W is ";
        return text + cell(sheet, code.size, "w") + " " + page;
    }
    ""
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
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI circular post ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = separated(fields.rest.to_string().to_upper());
    let wrong = problem(typ, rest);
    if wrong == () { suggest(typ, rest); }
    if wrong != "" { refuse("invalid", wrong); }
    let code = split_code(rest);
    let kind = cell("types", typ, "kind");
    let flats = cell("types", typ, "flats");
    let sheet = "sizes";
    if kind == "P" { sheet = "psizes"; }
    let size = code.size;
    let length = parse_float(code.length);
    let f = parse_float(code.f);
    let sc = 0.0;
    let row = "M" + code.m + "-N" + code.n;
    let number = typ + size + "-" + shown(length);
    number += "-F" + shown(f);
    if kind == "P" { number += "-G" + shown(parse_float(code.g)); }
    if flats == "yes" {
        sc = parse_float(code.sc);
        number += "-SC" + shown(sc);
        row += "-SC";
    }
    number += "-M" + code.m + "-N" + code.n;
    let params = #{ part_type: typ, d: parse_float(size), length: length, f_len: f, a_len: num(sheet, size, "a"),
        thread_m: parse_float(code.m), thread_n: parse_float(code.n), flat_w: num(sheet, size, "w"), flat_l: num(sheet, size, "l1"), sc: sc };
    let tip = parse_float(code.n) * 1.5;
    if kind == "P" { tip = parse_float(code.g); }
    params.tip_len = tip;
    let desc = "MISUMI " + number + " circular post, 2019 US catalog p." + cell("types", typ, "page");
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    desc += " The unsized relief neck of the N stud is not modeled.";
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface_treatment: cell("types", typ, "surface"),
        m_thread: "M" + code.m, n_thread: "M" + code.n, description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let typ = parameters.part_type.to_string();
    let rest = shown(parameters.d) + "-" + shown(parameters.length);
    rest += "-F" + shown(parameters.f_len);
    if cell("types", typ, "kind") == "P" { rest += "-G" + shown(parameters.tip_len); }
    if cell("types", typ, "flats") == "yes" { rest += "-SC" + shown(parameters.sc); }
    rest += "-M" + shown(parameters.thread_m);
    rest += "-N" + shown(parameters.thread_n);
    #{ part_type: typ, rest: rest }
}
