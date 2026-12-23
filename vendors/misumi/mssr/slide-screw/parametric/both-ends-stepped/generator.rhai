// MSSRW: MISUMI 2019 US catalog p.850. The checker gives the same words (src/catalogue.py).
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn whole(text) {                        // 0 or a number of up to four digits without a leading zero
    if !digits(text) || text.len() > 4 { return false; }
    text.len() == 1 || !text.starts_with("0")
}
fn number(text) {
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) || parts[0].len() > 4 { return false; }
    parts.len() == 1 || (digits(parts[1]) && parts[1].len() <= 3)
}
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    parse_float(value.to_string())
}
fn page() { "(2019 US catalog p.850)" }
fn written(name, size) {
    let text = name + ": written " + "MSSRW" + size + "-<L>-F<F>-V<V>-S<S>-Q<Q>";
    text + " " + page()
}
fn range_problem(name, size, length) {
    let n = parse_int(length);
    if n >= tnum("sizes", size, "l_min") && n <= tnum("sizes", size, "l_max") { return ""; }
    let text = name + ": L " + length + " mm is outside the printed range ";
    text += table("sizes", size, "l_min").to_string() + " to " + table("sizes", size, "l_max").to_string();
    text + " mm for size " + size + " " + page()
}
fn across_problem(name, size, letter, v) {
    if table("limits", size + "-" + v, "largest") != () { return ""; }
    let text = name + ": " + letter + " " + v + " is not printed for size " + size;
    text + "; printed: " + spelled(table("sizes", size, "vq")) + " " + page()
}
fn step_problem(name, size, letter, x, across, v) {
    let start = name + ": " + letter + " " + x;
    if !whole(x) { return start + " is not a whole number of mm " + page(); }
    let key = size + "-" + v;
    let n = parse_int(x);
    if n < 2 || n > tnum("limits", key, "largest") {
        let text = start + " mm is outside the printed range 2 to ";
        text += table("limits", key, "largest").to_string();
        return text + " mm for " + across + " " + v + " " + page();
    }
    if table("limits", key, "below") != () && n >= tnum("limits", key, "below") {
        let text = start + " mm with " + across + " " + v;
        text += " is not offered here: the page's footnote says less than 3 times it, so only up to ";
        text += (parse_int(table("limits", key, "below").to_string()) - 1).to_string();
        return text + " mm is accepted " + page();
    }
    ""
}
fn alteration_of(extra) {               // the alteration letters in front of a number, or ""
    for code in ["AC", "AQ", "SC", "SQ", "SW", "SY", "MC", "MQ", "BV", "BC", "ZC", "ZQ", "KV", "KC", "C", "W", "A"] {
        if !extra.starts_with(code) { continue; }
        let tail = extra.sub_string(code.len());
        let parts = tail.split(".");
        if !number(tail) || parts[0].len() > 3 { continue; }
        if parts.len() == 2 && parts[1].len() != 1 { continue; }
        return code;
    }
    ""
}
fn extra_problem(name, size, extra) {
    let code = alteration_of(extra);
    if code != "" { return name + ": the alteration " + code + " is not modeled " + page(); }
    name + ": " + extra + " is not a printed option " + page()
}
fn problem(size, rest) {
    let name = "MSSRW" + size;
    if rest != () { name += "-" + rest; }
    if !digits(size) { return "`" + name + "` is not a MISUMI miniature slide screw ordering code"; }    // another type's letter
    if table("sizes", size, "d") == () {
        let text = name + ": size " + size + " (D and lead) is not listed " + page();
        return text + "; listed: " + spelled(table("lists", "sizes", "items"));
    }
    let parts = [];
    if rest != () { parts = rest.split("-"); }
    if parts.len() < 5 { return written(name, size); }
    let length = parts[0];
    if !whole(length) {
        if number(length) { return name + ": L " + length + " is not a whole number of mm " + page(); }
        return written(name, size);
    }
    if !parts[1].starts_with("F") || !number(parts[1].sub_string(1)) { return written(name, size); }
    let f_text = parts[1].sub_string(1);
    if !parts[2].starts_with("V") || !number(parts[2].sub_string(1)) { return written(name, size); }
    let v_text = parts[2].sub_string(1);
    if !parts[3].starts_with("S") || !number(parts[3].sub_string(1)) { return written(name, size); }
    let s_text = parts[3].sub_string(1);
    if !parts[4].starts_with("Q") || !number(parts[4].sub_string(1)) { return written(name, size); }
    let q_text = parts[4].sub_string(1);
    let wrong = range_problem(name, size, length);
    if wrong != "" { return wrong; }
    wrong = across_problem(name, size, "V", v_text);
    if wrong != "" { return wrong; }
    wrong = across_problem(name, size, "Q", q_text);
    if wrong != "" { return wrong; }
    wrong = step_problem(name, size, "F", f_text, "V", v_text);
    if wrong != "" { return wrong; }
    wrong = step_problem(name, size, "S", s_text, "Q", q_text);
    if wrong != "" { return wrong; }
    if parts.len() > 5 { return extra_problem(name, size, parts[5]); }
    let free = parse_int(length) - parse_int(f_text) - parse_int(s_text);
    if free < tnum("sizes", size, "nut_a") {
        let text = name + ": the steps leave " + free.to_string() + " mm of thread, less than the nut length A ";
        return text + table("sizes", size, "nut_a").to_string() + " mm; not offered by this generator " + page();
    }
    ""
}
fn resolve(fields) {
    let size = fields.size_code.to_string();
    let rest = ();
    if fields.rest != () { rest = fields.rest.to_string().to_upper(); }
    let wrong = problem(size, rest);
    if wrong != "" {
        if wrong.contains("is not modeled") { refuse("not_modelled", wrong); }
        refuse("invalid", wrong);
    }
    let parts = rest.split("-");
    let length = parts[0];
    let f_text = parts[1].sub_string(1);
    let v_text = parts[2].sub_string(1);
    let s_text = parts[3].sub_string(1);
    let q_text = parts[4].sub_string(1);
    let code = "MSSRW" + size + "-" + length;
    code += "-F";
    code += f_text;
    code += "-V";
    code += v_text;
    code += "-S";
    code += s_text;
    code += "-Q";
    code += q_text;
    let params = #{ size_code: size, length_code: length, length: parse_float(length), f_code: f_text, step_f: parse_float(f_text), v_code: v_text, v_d: parse_float(v_text), s_code: s_text, step_s: parse_float(s_text), q_code: q_text, q_d: parse_float(q_text) };
    let desc = "MISUMI " + code + " slide screw, both ends stepped, with resin nut, 2019 US catalog p.850. The screw is drawn as a plain cylinder of D: its thread is not modeled.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let lead = table("sizes", size, "lead").to_string() + " mm, " + table("sizes", size, "starts").to_string() + " start(s), right hand";
    let props = #{ part_number: code, material: "screw 304 stainless steel, nut special resin (PPS base)", lead: lead, description: desc };
    #{ configuration: table("sizes", size, "d").to_string(), parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ size_code: parameters.size_code, rest: parameters.length_code + "-F" + parameters.f_code + "-V" + parameters.v_code + "-S" + parameters.s_code + "-Q" + parameters.q_code }
}
