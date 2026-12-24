// MISUMI side mounting brackets for stands, 2019 US catalog pp.2250 and 2251. The five designs share this reader; their tables differ.
// The checker gives the same words (src/catalogue.py).
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") {
        if c != "" && !("0123456789".contains(c)) { return false; }
    }
    true
}
fn page(typ) { "(2019 US catalog p." + table("types", typ, "page").to_string() + ")" }
fn unlisted(typ) {                      // a type the page does not print; always refuses
    let text = typ + " is not a printed type: ";
    text += table("not_printed_types", typ, "reason") + "; nearest: ";
    text += table("not_printed_types", typ, "nearest") + " (2019 US catalog p.";
    refuse("invalid", text + table("not_printed_types", typ, "page").to_string() + ")");
}
// Why the catalog does not offer the code, or "" when it does.
fn problem(typ, size) {
    let sizes = table("types", typ, "sizes");
    if listed(sizes, size) { return ""; }
    let name = typ + size;
    let others = table("sizes", size, "offered_by");
    if others == () {
        let text = name + ": D " + size + " mm is not listed for ";
        text += typ + " " + page(typ);
        return text + "; listed: " + spelled(sizes);
    }
    let tail = "; offered in D " + size + ": ";
    tail += spelled(others);
    let reason = table("refused", name, "reason");
    if reason != () { return name + ": " + reason + " " + page(typ) + tail; }
    let text = name + ": D " + size + " mm is not offered for ";
    text += typ + " " + page(typ);
    text += ", only " + spelled(sizes);
    text + tail
}
fn description(number, typ) {
    let text = "MISUMI " + number + " side mounting bracket for stand posts, 2019 US catalog p.";
    text += table("types", typ, "page").to_string() + ". ";
    text += "The slit opens away from the mounting face; the clamp screws go in from the side with the counterbores.";
    text + " Screws are not included. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let rest = fields.d_code.to_string().to_upper();
    if fields.unlisted_type != () { unlisted(fields.unlisted_type.to_string()); }
    let typ = fields.part_type.to_string();
    let longer = typ + rest.sub_string(0, 1);
    if table("not_printed_types", longer, "reason") != () { unlisted(longer); }
    if !digits(rest) {
        let text = typ + rest + ": expected a code like ";
        text += typ + table("types", typ, "sizes").to_string().split("|")[0];
        refuse("invalid", text + ": the type and D, nothing else, as printed " + page(typ));
    }
    let wrong = problem(typ, rest);
    if wrong != "" { refuse("invalid", wrong); }

    let number = typ + rest;
    let params = #{ part_type: typ, d_code: rest };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface") };
    props.accessories = table("types", typ, "accessories") + ", " + table("sizes", rest, "screws") + ", not modeled";
    props.description = description(number, typ);
    #{ configuration: rest, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, d_code: parameters.d_code }
}
