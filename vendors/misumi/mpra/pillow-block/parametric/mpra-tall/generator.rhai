// MISUMI oil-free bushing pillow blocks, tall block: 2019 US catalog p.456. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.456)" }
fn spelled(items) {
    let text = "";
    for item in items.split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn listed(items, wanted) {
    if wanted == "" { return false; }
    for item in items.split("|") { if item == wanted { return true; } }
    false
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn separator(c) { c == "-" || c == "." || c == " " || c == "_" || c == "/" }
fn unpadded(text) {
    let out = text;
    while out.starts_with("0") { out = out.sub_string(1); }
    out
}
fn marked(rest) { rest.starts_with("S") || rest.ends_with("S") }
// The text without a seal letter S before or after the size and without leading zeros.
fn core_of(rest) {
    let core = rest;
    if rest.starts_with("S") {
        core = rest.sub_string(1);
        if core != "" && separator(core.sub_string(0, 1)) { core = core.sub_string(1); }
    } else if rest.ends_with("S") {
        core = rest.sub_string(0, rest.len() - 1);
        if core != "" && separator(core.sub_string(core.len() - 1)) { core = core.sub_string(0, core.len() - 1); }
    }
    unpadded(core)
}
// Why the code is refused although the size is printed: it is written another way.
fn respelled(typ, rest, core) {
    let number = typ + rest;
    let seal = table("types", typ, "seal").to_string();
    if marked(rest) && seal == "none" {
        let text = number + ": no sealed type of " + typ + " is printed ";
        text += page() + "; " + typ + core + " is offered";
        return text;
    }
    if marked(rest) && seal == "no" { return number + ": did you mean " + typ + "-S" + core + "?"; }
    number + ": did you mean " + typ + core + "?"
}
fn problem(typ, rest, offered) {
    let core = core_of(rest);
    if listed(offered, core) { return respelled(typ, rest, core); }
    if core == rest && digits(rest) {
        let text = typ + rest + ": shaft size " + rest + " is not listed ";
        text += page() + "; listed: " + spelled(offered);
        return text;
    }
    "`" + typ + rest + "` is not a MISUMI oil-free bushing pillow block ordering code"
}
fn describe(number, sealed) {
    let text = "MISUMI " + number + " oil-free bushing pillow block, 2019 US catalog p.456: tall block. The top face is h above the bore axis; the counterbores are in the side face opposite the datum.";
    text += " The bushing is not a body of its own; its outside and the wider ends of the bore have no printed size.";
    if sealed == "yes" { text += " The -S form has a 0.3 mm seal at each ring; the shape drawn is the same."; }
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.joined.to_string().to_upper();
    let offered = table("types", typ, "sizes").to_string();
    if !listed(offered, rest) { refuse("invalid", problem(typ, rest, offered)); }
    let size = rest;
    let number = typ + size;
    let style = table("types", typ, "style").to_string();
    let sealed = table("types", typ, "seal").to_string();
    let params = #{ part_type: typ, size_code: size };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface") };
    props.bushing = "high tensile brass alloy, graphite embedded";
    props.bushing_length = table("sizes", size, style).to_string() + " mm";
    props.shaft_bore_tolerance = table("sizes", size, "tolerance");
    props.mounting_holes = table("sizes", size, "holes");
    props.seals = "none";
    if sealed == "yes" { props.seals = "non-contact, 0.3 mm"; }
    props.description = describe(number, sealed);
    #{ configuration: size, parameters: params, properties: props }
}
fn fields(configuration, parameters) { #{ part_type: parameters.part_type, joined: parameters.size_code } }
