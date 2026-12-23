// Knurled knobs with a tapped hole: MISUMI 2019 US catalog p.3211. One row per printed size, plain or stepped, and three for MC.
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
fn mc_problem(typ, parts, name) {
    if typ != "NKMS" {
        let text = name + ": MC is printed for NKMS only " + knob_page();
        if !listed(table("lists", "MC", "items"), parts[0]) { return text; }
        return text + "; NKMS" + parts[0] + "-MC is offered";
    }
    if parts.len() > 2 { return "~"; }
    let sizes = table("lists", "MC", "items");
    if listed(sizes, parts[0]) { return ""; }
    let text = "";
    for item in sizes.to_string().split("|") {
        if text != "" { text += ", "; }
        text += "M" + item;
    }
    name + ": MC is printed for " + text + " only " + knob_page()
}
fn form_problem(typ, parts, name) {
    let m = parts[0];
    let count = parts.len();
    if count > 1 && parts[count - 1] == "MC" { return mc_problem(typ, parts, name); }
    let most = if table("types", typ, "group") == "thick" { 3 } else { 2 };
    if count > most { return "~"; }
    for i in 1..count { if !number(parts[i]) { return "~"; } }
    if most == 3 && count == 1 { return missing_a(name, m); }
    if count == most {
        let code = m;
        if most == 3 { code += "-" + parts[2]; }
        return name + ": a tapped knob takes no length L " + knob_page() + also(typ, code);
    }
    if most == 3 { return head_problem(name, m, parts[1]); }
    ""
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.rest.to_upper();
    let wrong = problem(typ, rest);
    if wrong != "" { refuse("invalid", suggest(typ, rest, wrong)); }
    let row = table("types", typ, "step") + "-" + rest;
    let desc = "MISUMI " + typ + rest + " knurled knob, tapped through, 2019 US catalog p.3211. The knurl is not modeled: ";
    desc += "the head is a plain cylinder of the printed D. Edge chamfers are left out. ";
    desc += "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, rest: rest };
    let props = #{ part_number: typ + rest, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
