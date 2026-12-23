// AFBD and AFDF smooth idlers with bearings: MISUMI 2019 US catalog p.1428, one row per printed size with and without flanges.
fn listed(items, wanted) {
    for item in items.split("|") {
        if item != "" && item == wanted { return true; }
    }
    false
}
fn spelled(items) {
    let text = "";
    for item in items.split("|") {
        if item == "" { continue; }
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn made_of(text, allowed) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !(allowed.contains(c)) { return false; } }
    true
}
fn shaped(width, nominal) {             // the template also takes letters in a text field, so the shape is checked here
    if width.starts_with(".") || width.len() > 5 || !made_of(width, "0123456789.") { return false; }
    let number = nominal;
    if nominal.ends_with("W") { number = nominal.sub_string(0, nominal.len() - 1); }
    number.len() <= 3 && made_of(number, "0123456789")
}
fn offered(typ, key) {
    if table("sizes", key) == () { return false; }
    table("sizes", key, table("types", typ, "column")) == "yes"
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, width, nominal) {
    let page = "(2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    let key = width + "-" + nominal;
    let name = typ + key;
    let nominals = table("widths", "W" + width, "nominals");
    if nominals == () {
        let text = name + ": W " + width + " mm is not listed ";
        text += page + "; listed: ";
        return text + spelled(table("lists", "widths", "items"));
    }
    if !listed(nominals, nominal) {
        let text = name + ": " + nominal + " is not listed for W ";
        text += width + " mm " + page;
        text += "; listed: " + spelled(nominals);
        if nominal.ends_with("W") {
            let near = width + "-" + nominal.sub_string(0, nominal.len() - 1);
            if offered(typ, near) { text += "; did you mean " + typ + near + "?"; }
        }
        return text;
    }
    if !offered(typ, key) {
        let aluminum = "AFBD";
        if table("types", typ, "flanged") == "yes" { aluminum = "AFDF"; }
        let text = name + ": this size is not offered as " + typ;
        text += ", only as " + aluminum + " " + page;
        return text + "; did you mean " + aluminum + key + "?";
    }
    ""
}
fn is_code(typ, rest) {                 // rest: <W>-<D or Nominal>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 2 { return false; }
    if !shaped(parts[0], parts[1]) { return false; }
    problem(typ, parts[0], parts[1]) == ""
}
fn suggest(typ, rest) {                 // the code lacks a hyphen: names every real code with one more; always refuses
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
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI AFBD and AFDF smooth idlers with bearings ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn describe(number, typ, key, flanged) {
    let text = "MISUMI " + number + " smooth idler with bearing " + table("sizes", key, "bearings");
    text += ", 2019 US catalog p." + table("types", typ, "page").to_string();
    text += ". W, D, d, B";
    if table("sizes", key, "ring_rtws") != "none" { text += ", S"; }
    if flanged { text += ", F and A"; }
    text += " as printed; the bearing is a plain ring (appearance, approximate).";
    if flanged { text += " Thickness and lean of the flanges and the shoulder that carries them: measured from the drawing of AFDF16-40; not a printed dimension (appearance, approximate)."; }
    text += " The size of the opening beside the bearing is not printed (appearance, approximate).";
    if table("sizes", key, "ring_rtws") != "none" { text += " The retaining ring and its groove are not modeled."; }
    text += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    text
}
fn resolve(fields) {
    if fields.other_type != () {
        let other = fields.other_type.to_string();
        let text = other + ": resin idlers are not modeled, only the metal types ";
        text += spelled(table("lists", "types", "items"));
        text += " (2019 US catalog p." + table("other_types", other, "page").to_string() + ")";
        refuse("not_modelled", text);
    }
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let width = fields.width_code.to_string();
    let nominal = fields.nominal.to_upper();
    if !shaped(width, nominal) { suggest(typ, width + "-" + nominal); }
    let wrong = problem(typ, width, nominal);
    if wrong != "" { refuse("invalid", wrong); }

    let key = width + "-" + nominal;
    let flanged = table("types", typ, "flanged") == "yes";
    let row = key;
    if flanged { row += "-F"; }
    let number = typ + key;
    let kind = table("types", typ);
    let ring = table("sizes", key, kind.ring);
    let params = #{ part_type: typ, width_code: width, nominal: nominal };
    let props = #{ part_number: number, material: kind.material, flange_material: kind.flange_material, bearing_material: kind.bearing_material, surface: kind.surface, bearings: table("sizes", key, "bearings"), retaining_ring: ring, applicable_belt_width: table("sizes", key, "belt"), description: describe(number, typ, key, flanged) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, width_code: parameters.width_code, nominal: parameters.nominal }
}
