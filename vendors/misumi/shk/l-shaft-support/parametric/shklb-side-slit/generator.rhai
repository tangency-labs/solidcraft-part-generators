// MISUMI L-shaped cast shaft supports, 2019 US catalog pp.314 and 315. The four designs share this reader; their tables differ.
// The checker gives the same words (src/catalogue.py).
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
    for c in text.split("") {
        if c != "" && !("0123456789".contains(c)) { return false; }
    }
    true
}
fn page() { "(2019 US catalog p." + table("design", "page", "value").to_string() + ")" }
fn no_type(typ, rest) {                 // a type the page does not print; always refuses
    let letters = typ.sub_string(0, 4);
    let material = typ.sub_string(4, 1);
    if (material == "B" || material == "M" || material == "S") && typ.len() == 5 {
        let tail = rest;
        if tail.starts_with("T") { tail = tail.sub_string(1); }
        let text = typ + tail + ": the type is printed with a T, " + typ + "T";
        if digits(tail) && table("sizes", tail, "d") != () { text += "; order " + typ + "T" + tail; }
        refuse("invalid", text + " " + page());
    }
    let text = typ + " is not a printed type; printed: ";
    text += letters + "BT, " + letters + "MT, " + letters + "ST ";
    refuse("invalid", text + page());
}
fn zeros(text) {                        // 0, 00 and so on
    for c in text.split("") {
        if c != "" && c != "0" { return false; }
    }
    text != ""
}
fn bare(size) {                         // 08 and 8.0 as 8; "" when the text is not a number written that way
    let parts = size.split(".");
    if parts.len() > 2 || !digits(parts[0]) { return ""; }
    if parts.len() == 2 && !zeros(parts[1]) { return ""; }
    let text = parts[0];
    while text.starts_with("0") { text = text.sub_string(1); }
    text
}
fn bad_size(typ, size) {
    let text = typ + size + ": D " + size + " is not listed for " + typ + " " + page();
    text += "; listed: " + spelled(table("design", "sizes", "value"));
    let plain = bare(size);
    if plain != "" && table("sizes", plain, "d") != () { text += "; order " + typ + plain; }
    refuse("invalid", text);
}
fn description(number, typ) {
    let text = "MISUMI " + number + " L-shaped cast shaft support, 2019 US catalog p.";
    text += table("types", typ, "page").to_string() + ". ";
    text += "Threads are cosmetic on bores of tap drill size. The cast characters on the back and the screws are not modeled.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    if fields.unlisted_type != () { no_type(fields.unlisted_type.to_string().to_upper(), fields.joined.to_string().to_upper()); }
    let typ = fields.part_type.to_string().to_upper();
    let size = "";
    if fields.joined != () { size = fields.joined.to_string().to_upper(); }
    else { size = fields.d_code.to_string(); }
    if table("sizes", size, "d") == () { bad_size(typ, size); }

    let number = typ + size;
    let params = #{ part_type: typ, d_code: size };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface") };
    props.accessories = table("types", typ, "accessories") + ", not modeled";
    props.description = description(number, typ);
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, d_code: parameters.d_code }
}
