// MISUMI BVIS, BVISM and BVISA bearing cover plates with pilot and square flange: MISUMI 2019 US catalog p.1059. The messages are the checker's (src/catalogue.py).
fn strange(name) { refuse("invalid", "`" + name + "` is not a MISUMI BVIS, BVISM and BVISA bearing cover plates with pilot and square flange ordering code"); }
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
    let text = name + ": V " + size + " is not offered (2019 US catalog p.1059); offered: ";
    text + words(table("lists", "sizes", "items"))
}
fn wrong_depth(name, size, fc) {
    let text = name + ": FC " + fc + " is not offered for V " + size;
    text += " (2019 US catalog p.1059): 3 to T-1 in 1 mm steps; offered: ";
    text + words(table("sizes", size, "fc"))
}
fn not_round(typ, size, fc, plain) {         // six holes are printed for the round flange only; names the round type of the same material
    let text = named(typ, size, fc, true, plain);
    text += ": MXC is printed for the round flange types only (2019 US catalog p.1059)";
    let twin = table("types", typ, "round_type");
    if twin != () { text += "; did you mean " + named(twin, size, fc, true, plain) + "?"; }
    text
}
fn problem(typ, size, fc, six, plain) {     // why the page does not offer the code; "" when it does
    let name = named(typ, size, fc, six, plain);
    if table("sizes", size) == () { return wrong_size(name, size); }
    if fc != "" && !listed(table("sizes", size, "fc"), fc) { return wrong_depth(name, size, fc); }
    if six { return not_round(typ, size, fc, plain); }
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
    let text = "MISUMI " + name + " bearing cover plate with pilot and square flange, 2019 US catalog p.1059, for bearings ";
    text += table("sizes", size, "bearings").to_string() + ", mounting screws " + table("sizes", size, "screw") + ". ";
    text += "The V hole is drawn at the middle of its printed limits, V + 0.2 mm. ";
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
    let fc = "";
    if fields.fc != () { fc = fields.fc.to_string(); }
    let six = fields.mxc != ();
    let plain = fields.nc != ();
    let why = problem(typ, size, fc, six, plain);
    if why != "" { refuse("invalid", why); }
    let name = named(typ, size, fc, six, plain);
    let blind = 0;
    let depth = 3;
    if fc != "" { blind = 1; depth = fc.parse_int(); }
    let bores = 4;
    if plain { bores = 0; }
    let given = #{ part_type: typ, blind: blind, fc: depth, bores: bores };
    let props = #{ part_number: name, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: describe(typ, name, size) };
    #{ configuration: size, parameters: given, properties: props }
}

fn fields(configuration, parameters) {
    let fc = ();
    let mxc = ();
    let nc = ();
    if parameters.blind == 1 { fc = parameters.fc.to_string(); }
    if parameters.bores == 0 { nc = "NC"; }
    #{ part_type: parameters.part_type, size: configuration, fc: fc, mxc: mxc, nc: nc }
}
