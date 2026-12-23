// Knurled handwheels with slit: MISUMI 2019 US catalog p.3210. One row per D, with and without handle.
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
fn wheel_page() { "(2019 US catalog p.3210)" }
fn altered(text) {                      // HC10: two letters and a number
    if text.len() < 3 || !listed("HC|KC|SC", text.sub_string(0, 2)) { return false; }
    number(text.sub_string(2))
}
fn bore_text(name, d, bore) {
    let text = name + ": d " + bore + " mm is not listed for D ";
    text += d + " mm " + wheel_page();
    text + "; listed: "
}
fn problem(typ, rest) {                 // "" when the page offers the code; "~" first when a hyphen may be missing
    let wrong = steel_problem(typ, rest);
    if wrong != "" { return wrong; }
    let parts = rest.split("-");
    let d = parts[0];
    if !number(d) { return "~"; }
    let items = table("lists", "D", "items");
    if !listed(items, d) {
        let text = "~" + typ + rest + ": D " + d;
        text += " mm is not listed for " + typ + " ";
        text += wheel_page() + "; listed: ";
        return text + spelled(items);
    }
    let name = typ + rest;
    if parts.len() == 1 { return ""; }
    if parts.len() == 2 && altered(parts[1]) { return altered_problem(typ, d, parts[1], name); }
    if parts.len() > 3 || !number(parts[1]) { return "~"; }
    if parts.len() == 2 { return bore_problem(typ, d, parts[1], name); }
    if !altered(parts[2]) { return "~"; }
    name + ": an alteration takes the place of d " + wheel_page() + also(typ, d + "-" + parts[2])
}
fn steel_problem(typ, rest) { "" }
fn altered_problem(typ, d, alt, name) { name + ": HC, KC and SC are not applicable to the types with slit " + wheel_page() }
fn bore_problem(typ, d, bore, name) {
    let only = table("sizes", d, "d").to_string();
    if bore == only { return ""; }
    bore_text(name, d, bore) + only
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.rest.to_upper();
    let wrong = problem(typ, rest);
    if wrong != "" { refuse("invalid", suggest(typ, rest, wrong)); }
    let d = rest.split("-")[0];
    let written = d + "-" + table("sizes", d, "d").to_string();
    let row = d;
    if table("types", typ, "handle") == "with" { row += "-handle"; }
    let desc = "MISUMI " + typ + written + " knurled handwheel with slit, 2019 US catalog p.3210. The knurl is not modeled: ";
    desc += "the rim is a plain cylinder of the printed D. ";
    if d == "40" { desc += "The depth of the cross slit is scaled from the drawing; it is not a printed dimension. "; }
    else { desc += "The cross slit is left out: its depth is not printed, and no scaled value fits the drawing for this size. "; }
    desc += "Chamfers, rounds, the relief slot below the bore and the screws are left out. ";
    desc += "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, rest: written };
    let props = #{ part_number: typ + written, material: table("types", typ, "material"), surface: table("types", typ, "surface"), handle_material: table("types", typ, "handle_material"), description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
