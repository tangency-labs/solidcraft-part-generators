// MSSR: MISUMI 2019 US catalog p.851. The checker gives the same words (src/catalogue.py).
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
fn page() { "(2019 US catalog p.851)" }
fn written(name, size) {
    let text = name + ": written " + "MSSR" + size + "-<L>";
    text + " " + page()
}
fn range_problem(name, size, length) {
    let n = parse_int(length);
    if n >= tnum("sizes", size, "l_min") && n <= tnum("sizes", size, "l_max") { return ""; }
    let text = name + ": L " + length + " mm is outside the printed range ";
    text += table("sizes", size, "l_min").to_string() + " to " + table("sizes", size, "l_max").to_string();
    text + " mm for size " + size + " " + page()
}
fn extra_problem(name, size, extra) {
    let text = name + ": MSSR has no field after L; written " + "MSSR" + size + "-<L>";
    text + " " + page()
}
fn problem(size, rest) {
    let name = "MSSR" + size;
    if rest != () { name += "-" + rest; }
    if !digits(size) { return "`" + name + "` is not a MISUMI miniature slide screw ordering code"; }    // another type's letter
    if table("sizes", size, "d") == () {
        let text = name + ": size " + size + " (D and lead) is not listed " + page();
        return text + "; listed: " + spelled(table("lists", "sizes", "items"));
    }
    let parts = [];
    if rest != () { parts = rest.split("-"); }
    if parts.len() < 1 { return written(name, size); }
    let length = parts[0];
    if !whole(length) {
        if number(length) { return name + ": L " + length + " is not a whole number of mm " + page(); }
        return written(name, size);
    }
    let wrong = range_problem(name, size, length);
    if wrong != "" { return wrong; }
    if parts.len() > 1 { return extra_problem(name, size, parts[1]); }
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
    let code = "MSSR" + size + "-" + length;
    let params = #{ size_code: size, length_code: length, length: parse_float(length) };
    let desc = "MISUMI " + code + " straight slide screw with resin nut, 2019 US catalog p.851. The screw is drawn as a plain cylinder of D: its thread is not modeled.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let lead = table("sizes", size, "lead").to_string() + " mm, " + table("sizes", size, "starts").to_string() + " start(s), right hand";
    let props = #{ part_number: code, material: "screw 304 stainless steel, nut special resin (PPS base)", lead: lead, description: desc };
    #{ configuration: table("sizes", size, "d").to_string(), parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ size_code: parameters.size_code, rest: parameters.length_code }
}
