// MISUMI magnets with holders (HX, HXM, HXMN, HXMN-S, HXSNS, HXMNH), 2019 US catalog p.2480.
// The words and the order of every refusal are the checker's (src/catalogue.py).
fn offered(typ, size) {
    let sizes = "|" + table("types", typ, "sizes").to_string() + "|";
    sizes.contains("|" + size + "|")
}
fn listed(typ) {
    let out = "";
    for item in table("types", typ, "sizes").to_string().split("|") {
        if out != "" { out = out + ", "; }
        out = out + item;
    }
    out
}
fn unpadded(text) {
    let whole = text;
    while whole.len() > 1 && whole.starts_with("0") { whole = whole.sub_string(1); }
    whole
}
// The samarium-cobalt magnet is not offered at D 4 and 5.
fn dash(typ, size) {
    if size != "4" && size != "5" { return ""; }
    if !"|HXU|HXUM|HXUS|HX|HXM|".contains("|" + typ + "|") { return ""; }
    ": the page prints a dash for the samarium-cobalt magnet at D 4 and 5"
}
fn no_size(typ, rest) {
    let text = typ + rest + ": " + typ + " is offered with D " + listed(typ);
    text += " (2019 US catalog p.2480)";
    text += dash(typ, unpadded(rest));
    text
}
// The first rule a whole code breaks; () when the generator makes it.
fn problem(typ, rest) {
    let size = unpadded(rest);
    if !offered(typ, size) { return no_size(typ, rest); }
    if size != rest {
        return typ + rest + ": the catalog writes this size " + size + "; did you mean " + typ + size + "?";
    }
    ()
}
fn about(code, typ, size) {
    let front = table("types", typ, "front").to_string();
    let back = table("types", typ, "back").to_string();
    let text = "MISUMI " + code + " magnet with holder, D " + size + " mm, L " + table("sizes", size, "L").to_string() + " mm, ";
    text += table("types", typ, "magnet").to_string() + ", heat-resistant to " + table("types", typ, "heat_c").to_string() + " C, ";
    text += "pocket face " + front + " and back face " + back + ", 2019 US catalog p.2480.";
    text += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    text
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.rest.to_string();
    if typ == "HXMNS" {
        let wrong = typ + rest + ": the catalog writes this type HXMN-S";
        if offered("HXMN-S", unpadded(rest)) { wrong += "; did you mean HXMN-S" + unpadded(rest) + "?"; }
        refuse("invalid", wrong);
    }
    let found = problem(typ, rest);
    if found != () { refuse("invalid", found); }
    let code = typ + rest;
    let props = #{ part_number: code, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: about(code, typ, rest) };
    #{ configuration: rest, parameters: #{ part_type: typ, size: rest }, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.size }
}
