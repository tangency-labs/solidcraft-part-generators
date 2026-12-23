// MISUMI round handles with pedestals: 2019 US catalog p.3241, one row per printed L.
fn is_length(text) {                    // one of the printed L values, written as printed
    if text == "" { return false; }
    for item in table("lists", "L", "items").to_string().split("|") {
        if item == text { return true; }
    }
    false
}
fn digits(text) {
    if text == "" || text.len() > 3 { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn near(typ, rest, base, extra, target) {   // a spelling the page does not print: always the words of src/catalogue.py
    if typ != base || !rest.starts_with(extra) || rest.len() <= extra.len() { return; }
    let length = rest.sub_string(extra.len());
    if !is_length(length) { return; }
    let text = typ + rest + ": the page prints this handle as " + target;
    refuse("invalid", text + "; did you mean " + target + length + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.l_code.to_string().to_upper();
    near(typ, rest, "UWANG", "S", "UWANSG");
    near(typ, rest, "UWANG", "SS", "UWANSG");
    if !digits(rest) { refuse("invalid", "`" + typ + rest + "` is not a MISUMI round bar handle ordering code"); }
    if !is_length(rest) {
        let listed = "";
        for item in table("lists", "L", "items").to_string().split("|") {
            if listed != "" { listed += ", "; }
            listed += item;
        }
        let text = typ + rest + ": L " + rest + " mm is not listed for " + typ;
        refuse("invalid", text + " (2019 US catalog p.3241); listed: " + listed);
    }

    let number = typ + rest;
    let desc = "MISUMI " + number + " handle, 2019 US catalog p.3241, drawn with its two pedestals in place and the printed bar diameter, L, P, L1, height, threads and countersunk holes.";
    desc += " The bend radius is scaled (appearance, approximate); pedestal ends and countersink angle are assumed; the screws are not modeled.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, l_code: rest };
    let props = #{ part_number: number, material: table("types", typ, "material"), finish: table("types", typ, "surface"), accessory: table("types", typ, "accessory"), description: desc };
    #{ configuration: rest, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, l_code: parameters.l_code }
}
