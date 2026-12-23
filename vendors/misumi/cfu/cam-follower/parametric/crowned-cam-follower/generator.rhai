// MISUMI standard cam followers, d 5 to 10, crowned outer ring: 2019 US catalog p.1070, one row per printed d and D.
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
fn low_dust(typ, d, outer) {
    let text = typ + d + "-" + outer + ": the low dust type is printed with a seal only (2019 US catalog p.1070)";
    let outers = table("bores", d, "D_list");
    if outers == () || !listed(outers, outer) { return text; }
    text + "; did you mean " + table("unprinted", typ, "near").to_string() + d + "-" + outer + "?"
}
fn no_bore(typ, d, name) {
    if !d.starts_with("0") && parse_int(d) >= 12 {
        let text = name + ": d 12 and above was changed to a new part type, ";
        text += table("types", typ, "replacement").to_string();
        return text + ", which is not modeled (2019 US catalog p.1071)";
    }
    let text = name + ": d " + d + " mm is not listed (2019 US catalog p.1070); listed: ";
    text + spelled(table("lists", "d", "items"))
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, d, outer) {
    if table("unprinted", typ, "near") != () { return low_dust(typ, d, outer); }
    let name = typ + d + "-" + outer;
    let outers = table("bores", d, "D_list");
    if outers == () { return no_bore(typ, d, name); }
    if !listed(outers, outer) {
        let text = name + ": D " + outer + " mm is not listed for d ";
        text += d + " mm (2019 US catalog p.1070)";
        return text + "; listed: " + spelled(outers);
    }
    ""
}
fn is_code(typ, rest) {                 // rest: <d>-<D>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 2 || !digits(parts[0]) || !digits(parts[1]) { return false; }
    if parts[0].len() > 3 || parts[1].len() > 3 { return false; }
    problem(typ, parts[0], parts[1]) == ""
}
fn is_pair(parts) {                     // [d, D] as printed
    parts.len() == 2 && digits(parts[0]) && digits(parts[1]) && parts[0].len() <= 3 && parts[1].len() <= 3
}
fn longest(kind, tail) {                // CFUS-5 can arrive as CFU and "S-5": the letters belong to the type
    let typ = kind;
    let rest = tail;
    for i in 0..2 {
        if rest.len() < 1 { break; }
        let more = typ + rest.sub_string(0, 1);
        if table("types", more, "page") == () && table("unprinted", more, "near") == () { break; }
        typ = more;
        rest = rest.sub_string(1);
    }
    [typ, rest]
}
fn suggest(kind, tail) {                 // the code lacks a hyphen: names every real code with one more; always refuses
    let read = longest(kind, tail);
    let typ = read[0];
    let rest = read[1];
    if rest.len() > 1 && (rest.starts_with("-") || rest.starts_with(".")) {      // one separator after the type, as the checker reads it
        let after = rest.sub_string(1);
        if !after.starts_with("-") && !after.starts_with(".") { rest = after; }
    }
    let parts = rest.split("-");
    if table("unprinted", typ, "near") != () && is_pair(parts) { refuse("invalid", problem(typ, parts[0], parts[1])); }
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
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI cam follower ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let d = fields.d_code.to_string();
    let outer = fields.outer_code.to_string();
    if !digits(d) || !digits(outer) { suggest(typ, (d + "-" + outer).to_upper()); }
    let wrong = problem(typ, d, outer);
    if wrong != "" { refuse("invalid", wrong); }

    let number = typ + d + "-" + outer;
    let desc = "MISUMI " + number + " cam follower, 2019 US catalog p.1070, drawn as one solid with the printed d, D, B, B1, L, d1 and r.";
    desc += " The side plate diameter and the grease hole depth are scaled from the drawing (appearance, approximate); the inside of the roller, the seals and the hex nut are not modeled.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, d_code: d, outer_code: outer };
    let props = #{ part_number: number, material: table("types", typ, "material"), application: table("types", typ, "use"), accessory: table("types", typ, "nut"), description: desc };
    #{ configuration: d + "-" + outer, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, d_code: parameters.d_code, outer_code: parameters.outer_code }
}
