// MISUMI RORPOS plastic rollers with bearings, straight: the ordering code of 2019 US pp.1152-1153, checked against the printed ranges.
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
fn fault_of(typ, size, length) {
    let fault = size_fault(typ, size);
    if fault != "" { return fault; }
    range_fault(typ, size, "L", length)
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size.to_string();
    if fields.bore != () { size += "-" + fields.bore.to_string(); }
    if fields.bare != () {                      // the letter L is missing; always refuses
        let plain = fields.bare.to_string();
        let run = typ + size + "-" + plain;
        if fault_of(typ, size, plain) != "" { unknown(run); }
        refuse("invalid", run + ": did you mean " + typ + size + "-L" + plain + "?");
    }
    let length = fields.length_mm.to_string();
    let number = typ + size + "-L" + length;
    let fault = fault_of(typ, size, length);
    if fault != "" { refuse("invalid", number + ": " + fault); }
    let key = "S-" + size;
    let params = #{ part_type: typ, size_code: size, length_code: length, length: parse_float(length) };
    let props = #{ part_number: number, material: table("types", typ, "material"), bearing: table("sizes", key, "bearing"), description: describe(typ, number, key) };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let parts = parameters.size_code.to_string().split("-");
    let out = #{ part_type: parameters.part_type, size: parse_int(parts[0]), length_mm: parse_int(parameters.length_code) };
    if parts.len() > 1 { out.bore = parse_int(parts[1]); }
    out
}
