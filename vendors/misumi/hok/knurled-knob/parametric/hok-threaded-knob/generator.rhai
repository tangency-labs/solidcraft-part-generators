// Knurled knobs with a threaded stud: MISUMI 2019 US catalog p.3211. One row per printed size, plain or stepped.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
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
fn number(text) {                       // digits without a leading zero
    if text == "" || text.starts_with("0") { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn also(typ, rest) {                    // names the code when the page offers it
    if typ == () || problem(typ, rest) != "" { return ""; }
    "; " + typ + rest + " is offered"
}
fn suggest(typ, rest, text) {           // the code it stands for when only one hyphen is missing, else the reason
    if !text.starts_with("~") { return text; }
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let head = rest.sub_string(0, i);
        let tail = rest.sub_string(i);
        if head.ends_with("-") || tail.starts_with("-") { continue; }
        let code = head + "-" + tail;
        if problem(typ, code) != "" { continue; }
        if names != "" && last != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" {
        if text != "~" { return text.sub_string(1); }
        return "`" + typ + rest + "` is not a MISUMI knurled handwheel or knurled knob ordering code";
    }
    if names != "" { names += " or "; }
    typ + rest + ": did you mean " + names + last + "?"
}
fn knob_page() { "(2019 US catalog p.3211)" }
fn size_key(typ, m) { table("types", typ, "group") + "-" + m }
fn missing_a(name, m) {
    let text = name + ": the head thickness A is missing ";
    text += knob_page() + "; printed for M" + m;
    text + ": " + spelled(table("sizes", "thick-" + m, "A_list"))
}
fn head_problem(name, m, a) {
    let items = table("sizes", "thick-" + m, "A_list");
    if listed(items, a) { return ""; }
    let text = name + ": A " + a + " mm is not listed for M";
    text += m + " " + knob_page();
    text + "; listed: " + spelled(items)
}
fn problem(typ, rest) {                 // "" when the page offers the code; "~" first when a hyphen may be missing
    let parts = rest.split("-");
    let m = parts[0];
    if !number(m) { return "~"; }
    let items = table("lists", table("types", typ, "group"), "items");
    if !listed(items, m) {
        let text = "~" + typ + rest + ": M" + m;
        text += " is not listed " + knob_page();
        return text + "; listed: " + spelled(items);
    }
    form_problem(typ, parts, typ + rest)
}
fn offered(typ, m) {
    let key = size_key(typ, m);
    if table("types", typ, "L_form") == "stock" { return spelled(table("sizes", key, "L_stock")); }
    table("sizes", key, "L_min").to_string() + " to " + table("sizes", key, "L_max").to_string()
}
fn length_problem(typ, m, length, name) {
    let key = size_key(typ, m);
    if table("types", typ, "L_form") == "stock" {
        if listed(table("sizes", key, "L_stock"), length) { return ""; }
        let text = name + ": L " + length + " mm is not a stock length for M";
        text += m + " " + knob_page() + "; listed: ";
        text += offered(typ, m);
        return text + also(table("types", typ, "longer"), name.sub_string(typ.len()));
    }
    let value = parse_float(length);
    if value >= tnum("sizes", key, "L_min") && value <= tnum("sizes", key, "L_max") { return ""; }
    let text = name + ": L " + length + " mm is outside the printed range ";
    text += offered(typ, m) + " mm for M" + m;
    text + " " + knob_page()
}
fn form_problem(typ, parts, name) {
    let m = parts[0];
    if parts.len() == 1 {
        let text = name + ": the stud length L is missing " + knob_page();
        text += "; printed for M" + m + ": ";
        return text + offered(typ, m);
    }
    if parts.len() > 3 || !number(parts[1]) { return "~"; }
    if parts.len() == 3 && !number(parts[2]) { return "~"; }
    let wrong = length_problem(typ, m, parts[1], name);
    if wrong != "" { return wrong; }
    let thick = table("types", typ, "group") == "thick";
    if thick && parts.len() == 2 { return missing_a(name, m); }
    if thick { return head_problem(name, m, parts[2]); }
    if parts.len() == 2 { return ""; }
    let text = name + ": a thin knob takes no A, M" + m + " has A ";
    text += table("sizes", size_key(typ, m), "A_list").to_string() + " mm " + knob_page();
    text + also(table("types", typ, "thick"), name.sub_string(typ.len()))
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.rest.to_upper();
    let wrong = problem(typ, rest);
    if wrong != "" { refuse("invalid", suggest(typ, rest, wrong)); }
    let parts = rest.split("-");
    let row = table("types", typ, "step") + "-" + parts[0];
    if parts.len() == 3 { row += "-" + parts[2]; }
    let desc = "MISUMI " + typ + rest + " knurled knob with a threaded stud, 2019 US catalog p.3211. The knurl is not modeled: ";
    desc += "the head is a plain cylinder of the printed D. Edge chamfers and the stud point are left out. ";
    desc += "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, rest: rest, stud_l: parse_float(parts[1]) };
    let props = #{ part_number: typ + rest, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
