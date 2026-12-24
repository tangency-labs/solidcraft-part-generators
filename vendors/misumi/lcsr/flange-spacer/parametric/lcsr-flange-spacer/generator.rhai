// LCSR, LCSS and LCSC height adjusting spacers: MISUMI 2019 US catalog p.384, one row per flange shape and nominal.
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
fn plain(text) {                         // digits, and at most points after the first digit
    if text == "" || text.starts_with(".") { return false; }
    for c in text.split("") { if c != "" && !("0123456789.".contains(c)) { return false; } }
    true
}
fn page_note() { "(2019 US catalog p.384)" }
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, nominal, thickness) {
    let name = typ + nominal + "-" + thickness;
    let nominals = table("lists", "nominal", "items");
    if !listed(nominals, nominal) {
        let text = name + ": nominal " + nominal;
        text += " is not listed " + page_note();
        return text + "; listed: " + spelled(nominals);
    }
    let offered = table("lists", "thickness", "items");
    if !listed(offered, thickness) {
        let text = name + ": T " + thickness;
        text += " mm is not offered " + page_note();
        return text + "; listed: " + spelled(offered);
    }
    ""
}
fn missing_thickness(typ, nominal) {
    let text = "";
    let last = "";
    for item in table("lists", "thickness", "items").to_string().split("|") {
        if text != "" { text += ", "; }
        text += last;
        last = typ + nominal + "-" + item;
    }
    let whole = typ + nominal + ": the thickness T is missing; write ";
    whole += text + " or " + last;
    refuse("invalid", whole + " " + page_note());
}
fn is_code(typ, rest) {                 // rest: <nominal>-<T>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 2 { return false; }
    if !plain(parts[0]) || !plain(parts[1]) { return false; }
    problem(typ, parts[0], parts[1]) == ""
}
fn suggest(typ, rest) {                 // names every real code with one more hyphen; always refuses
    if listed(table("lists", "nominal", "items"), rest) { missing_thickness(typ, rest); }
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
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI LCSR, LCSS and LCSC height adjusting spacers ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn digits(text) {                       // a text field takes letters too
    for c in text.split("") {
        if c != "" && !"0123456789".contains(c) { return false; }
    }
    true
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let nominal = fields.nominal.to_string();
    let thickness = fields.t_code.to_string();
    if !plain(thickness) || !digits(nominal) { suggest(typ, nominal + "-" + thickness); }
    let wrong = problem(typ, nominal, thickness);
    if wrong != "" { refuse("invalid", wrong); }

    let number = typ + nominal + "-" + thickness;
    let desc = "MISUMI " + number + " height adjusting spacer for flanged linear bushings, ";
    desc += table("types", typ, "name").to_string();
    desc += ", 2019 US catalog p.384. The bore is drawn at its nominal diameter, the lower end of its limits.";
    if table("types", typ, "shape") == "square" { desc += " The form of the rounded corners is approximate: only their overall size H is printed."; }
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, nominal: nominal, t_code: thickness, thickness: parse_float(thickness) };
    let props = #{ part_number: number, material: table("types", typ, "material"), description: desc };
    #{ configuration: table("types", typ, "shape") + "-" + nominal, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, nominal: parameters.nominal, t_code: parameters.t_code }
}
