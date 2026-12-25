// MISUMI DIN rails, sensor rails, strip brackets and grounding blocks: 2019 US catalog pp.2178 and 2179.
// The six designs of this generator share this reader; tables/types.csv holds the types of the design.
// The checker gives the same words (src/catalogue.py).
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn kind(typ, column) { table("types", typ, column).to_string() }
fn entries(typ, column) { kind(typ, column).split("|") }
fn page(typ) { " (2019 US catalog p." + kind(typ, "page") + ")" }
fn listed(list, wanted) {
    for item in list { if item == wanted { return true; } }
    false
}
fn spelled(list, before) {
    let text = "";
    for item in list {
        if text != "" { text += ", "; }
        text += before + item;
    }
    text
}
fn not_made(typ) {                      // the listed values the page does not define a part for
    let made = entries(typ, "made");
    let out = [];
    for item in entries(typ, "listed") { if !listed(made, item) { out.push(item); } }
    out
}
fn codes_of(typ) { spelled(entries(typ, "made"), typ + "-") }
fn reject(typ, value) {                 // a size that is not made; always refuses
    let code = typ + "-" + value + ": ";
    let cut = not_made(typ);
    if listed(cut, value) {
        let text = code + "rails of L " + spelled(cut, "");
        text += " mm are cut at random positions, so the page does not fix where their slots lie" + page(typ);
        text += "; made: " + codes_of(typ);
        refuse("not_modelled", text);
    }
    let text = code + kind(typ, "letter") + " " + value;
    if kind(typ, "letter") == "L" { text += " mm"; }
    text += " is not listed" + page(typ) + "; listed: ";
    refuse("invalid", text + spelled(entries(typ, "listed"), ""));
}
fn sizeless(typ, rest) {                // something after a type that is the whole code; always refuses
    let text = typ + "-" + rest;
    if listed(entries(typ, "others"), typ + rest) { refuse("invalid", text + ": did you mean " + typ + rest + "?"); }
    text += ": the code is " + typ;
    refuse("invalid", text + " alone, without a size" + page(typ));
}
fn misread(typ, rest) {                 // not written as the page prints it: names the right code where there is one; always refuses
    let letter = kind(typ, "letter");
    if letter == "none" { sizeless(typ, rest); }
    let value = rest;
    if rest.starts_with(letter) { value = rest.sub_string(1); }
    let text = typ + rest;
    if listed(entries(typ, "made"), value) {
        text += ": did you mean " + typ;
        refuse("invalid", text + "-" + value + "?");
    }
    if listed(not_made(typ), value) { reject(typ, value); }
    text += ": not a MISUMI ordering code; write it as " + typ;
    text += "-" + entries(typ, "made")[0];
    refuse("invalid", text + page(typ));
}
fn size_of(typ, fields) {
    if fields.size_code == () {
        let text = typ + ": " + kind(typ, "letter") + " is missing";
        text += page(typ) + "; write ";
        refuse("invalid", text + codes_of(typ));
    }
    let value = fields.size_code.to_string().to_upper();
    if !digits(value) { misread(typ, value); }
    if !listed(entries(typ, "made"), value) { reject(typ, value); }
    value
}
fn describe(number, typ) {
    let text = "MISUMI " + number + " " + kind(typ, "what") + ", 2019 US catalog p.";
    text += kind(typ, "page") + ". " + kind(typ, "drawn");
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if kind(typ, "made") == "none" && kind(typ, "letter") != "none" {
        let text = typ + ": the page shows this block from the front only and prints no thickness for it, so it is not made";
        refuse("not_modelled", text + page(typ) + "; made: ETB6 and ETB12");
    }
    if fields.joined != () { misread(typ, fields.joined.to_string().to_upper()); }
    let value = "NONE";
    let number = typ;
    if kind(typ, "letter") != "none" {
        value = size_of(typ, fields);
        number += "-" + value;
    }
    let params = #{ part_type: typ, size_code: value };
    let props = #{ part_number: number, material: kind(typ, "material"), surface: kind(typ, "surface"), description: describe(number, typ) };
    #{ configuration: number, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let out = #{ part_type: parameters.part_type };
    if parameters.size_code != "NONE" { out.size_code = parameters.size_code; }
    out
}
