// MISUMI RORPOWF plastic rollers with bearings, double flanged: the ordering code of 2019 US pp.1152-1153, checked against the printed ranges.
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
fn unknown(text) { refuse("invalid", "`" + text + "` is not a MISUMI RORPOS plastic roller with bearings ordering code"); }
// Why the catalog does not offer the sizes, or "" when it does. The checker gives the same words (src/catalogue.py).
fn page_of(typ) { "(2019 US catalog p." + table("types", typ, "page").to_string() + ")" }
fn size_fault(typ, size) {
    let sizes = table("types", typ, "sizes");
    if listed(sizes, size) { return ""; }
    let text = "No. " + size + " is not listed for ";
    text += typ + " " + page_of(typ);
    text + "; listed: " + spelled(sizes)
}
fn range_fault(typ, size, letter, value) {
    let key = table("types", typ, "group") + "-" + size;
    let low = table("sizes", key, letter + "_min").to_string();
    let high = table("sizes", key, letter + "_max").to_string();
    let given = parse_int(value);
    if given >= parse_int(low) && given <= parse_int(high) { return ""; }
    let text = letter + " " + value;
    text += " mm is outside the printed range " + low;
    text += " to " + high + " mm of ";
    text += typ + size;
    text + " " + page_of(typ)
}
fn describe(typ, number, key) {
    let desc = "MISUMI " + number + " plastic roller, 2019 US catalog p.";
    desc += table("types", typ, "page").to_string();
    desc += ". Two press-fit bearings " + table("sizes", key, "bearing") + " of ";
    desc += table("types", typ, "bearing") + ", each drawn as a plain ring and a body of its own.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn fault_of(typ, size, values) {
    let fault = size_fault(typ, size);
    let at = 0;
    for letter in ["D", "L", "E", "G"] {
        if fault == "" { fault = range_fault(typ, size, letter, values[at]); }
        at += 1;
    }
    fault
}
fn spell(typ, size, values) {
    let code = typ + size;
    code += "-D" + values[0];
    code += "-L" + values[1];
    code += "-E" + values[2];
    code += "-G" + values[3];
    code
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size.to_string();
    if fields.bare_d != () {                    // the letters are missing; always refuses
        let plain = [fields.bare_d.to_string(), fields.bare_l.to_string(), fields.bare_e.to_string(), fields.bare_g.to_string()];
        let run = typ + size;
        for value in plain { run += "-" + value; }
        if fault_of(typ, size, plain) != "" { unknown(run); }
        refuse("invalid", run + ": did you mean " + spell(typ, size, plain) + "?");
    }
    let values = [fields.barrel.to_string(), fields.length_mm.to_string(), fields.near.to_string(), fields.far.to_string()];
    let number = spell(typ, size, values);
    let fault = fault_of(typ, size, values);
    if fault != "" { refuse("invalid", number + ": " + fault); }
    let key = "F-" + size;
    let params = #{ part_type: typ, size_code: size, d_code: values[0], l_code: values[1], e_code: values[2], g_code: values[3], barrel_d: parse_float(values[0]), length: parse_float(values[1]), near_e: parse_float(values[2]), far_g: parse_float(values[3]) };
    let props = #{ part_number: number, material: table("types", typ, "material"), bearing: table("sizes", key, "bearing"), description: describe(typ, number, key) };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size: parse_int(parameters.size_code), barrel: parse_int(parameters.d_code), length_mm: parse_int(parameters.l_code), near: parse_int(parameters.e_code), far: parse_int(parameters.g_code) }
}
