// MISUMI BVFPC, BVFPCM and BVFPCS bearing covers with seal: MISUMI 2019 US catalog p.1058. The messages are the checker's (src/catalogue.py).
fn strange(name) { refuse("invalid", "`" + name + "` is not a MISUMI BVFPC, BVFPCM and BVFPCS bearing covers with seal ordering code"); }
fn listed(items, wanted) {
    for item in items.to_string().split("|") { if item == wanted { return true; } }
    false
}
fn words(items) {                          // `a|b|c` as "a, b, c"
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn named(typ, size, fc, six, plain) {
    let name = typ + size;
    if fc != "" { name += "-FC" + fc; }
    if six { name += "-MXC"; }
    if plain { name += "-NC"; }
    name
}
fn wrong_size(name, size) {
    let text = name + ": No. " + size + " is not offered (2019 US catalog p.1058); offered: ";
    text + words(table("lists", "sizes", "items"))
}
fn problem(typ, size, fc, six, plain) {     // why the page does not offer the code; "" when it does
    let name = named(typ, size, fc, six, plain);
    if table("sizes", size) == () { return wrong_size(name, size); }
    if fc != "" || six || plain {
        return name + ": the alterations FC, MXC and NC are printed for the types of p.1059 only (2019 US catalog)";
    }
    ""
}
fn number_at(text, start, most) {           // the digits that stand at `start`, at most so many
    let found = "";
    for c in text.sub_string(start).split("") {
        if c == "" { continue; }
        if found.len() == most || !("0123456789".contains(c)) { break; }
        found += c;
    }
    found
}
fn loose(typ, rest) {                       // hyphens left out or alterations in another order: refused, with the code it stands for
    let text = "";
    for part in rest.split("-") { text += part; }
    let size = number_at(text, 0, 24);
    if size == "" || size.len() > 3 { strange(typ + rest); }
    let at = size.len();
    let fc = "";
    let six = false;
    let plain = false;
    while at < text.len() {
        let here = text.sub_string(at);
        let step = 0;
        if fc == "" && here.starts_with("FC") {
            fc = number_at(here, 2, 2);
            if fc != "" { step = 2 + fc.len(); }
        }
        if !six && here.starts_with("MXC") { six = true; step = 3; }
        if !plain && here.starts_with("NC") { plain = true; step = 2; }
        if step == 0 { strange(typ + rest); }
        at += step;
    }
    let why = problem(typ, size, fc, six, plain);
    if why == "" { why = typ + rest + ": did you mean " + named(typ, size, fc, six, plain) + "?"; }
    refuse("invalid", why);
}
fn describe(typ, name, size) {
    let text = "MISUMI " + name + " bearing cover with seal, 2019 US catalog p.1058, for bearings ";
    text += table("sizes", size, "bearings").to_string() + ". ";
    text += "The gasket is drawn uncompressed in its groove. The oil seal " + table("sizes", size, "seal");
    text += " for a " + table("sizes", size, "shaft").to_string() + " mm shaft and the 4 screws ";
    text += table("sizes", size, "screw") + " are included and not modeled. ";
    text += "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    text
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () {
        let rest = fields.joined.to_upper();
        if rest.starts_with("-") { rest = rest.sub_string(1); }
        loose(typ, rest);
    }
    let size = fields.size.to_string();
    if size.len() != number_at(size, 0, 3).len() { loose(typ, size); }      // a text field takes letters too: 7NC
    let why = problem(typ, size, "", false, false);
    if why != "" { refuse("invalid", why); }
    let name = typ + size;
    let props = #{ part_number: name, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: describe(typ, name, size) };
    #{ configuration: size, parameters: #{ part_type: typ }, properties: props }
}

fn fields(configuration, parameters) { #{ part_type: parameters.part_type, size: configuration } }
