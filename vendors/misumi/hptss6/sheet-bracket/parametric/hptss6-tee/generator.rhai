// MISUMI sheet metal plates and brackets for the HFS6 series, 2019 US catalog pp.2754 and 2755. The checker gives the same words
// (src/catalogue.py).
fn page_of(typ) { "(2019 US catalog p." + table("types", typ, "page").to_string() + ")" }
fn squash(code) {
    let out = "";
    for part in code.split("-") { out += part; }
    out
}
fn not_made(typ) {                      // refuses a part number that is read only to be refused; returns for the others
    let why = table("refused", typ, "why");
    if why != () { refuse("not_modelled", typ + ": " + why.to_string()); }
}
fn near(typ, rest) {                    // the listed code that differs from this one in its hyphens only, or ""
    let wanted = squash(typ + rest);
    for base in [typ, typ + "-50"] {
        let offered = table("types", base, "set");
        if offered == () { continue; }
        if base != typ && squash(base) == wanted { return base; }
        let full = base + "-SET";
        if offered == "yes" && squash(full) == wanted { return full; }
    }
    ""
}
fn suggest(code, typ, rest) {           // refuses when a listed code is one hyphen away; returns otherwise
    let other = near(typ, rest);
    if other != "" { refuse("invalid", code + ": did you mean " + other + "?"); }
}
fn unknown(code) {
    refuse("invalid", "`" + code + "` is not an ordering code of the MISUMI HFS6 sheet metal plates and brackets");
}
fn check_tail(typ, tail) {              // refuses everything after the part number but the set of a part the set is listed for
    let code = typ + "-" + tail;
    let offered = table("types", typ, "set") == "yes";
    if tail == "SET" && offered { return; }
    if tail == "SET" {
        let text = code + ": the screw and nut set is not listed for " + typ;
        text += " " + page_of(typ);
        refuse("invalid", text + "; order " + typ + " and the screws and nuts on their own");
    }
    suggest(code, typ, tail);
    let text = code + ": " + tail + " is not a printed alteration; ";
    if offered { refuse("invalid", text + "printed: SET " + page_of(typ)); }
    refuse("invalid", text + "no alteration is printed for " + typ + " " + page_of(typ));
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    not_made(typ);
    if fields.joined != () {
        let rest = fields.joined.to_string().to_upper();
        suggest(typ + rest, typ, rest);
        unknown(typ + rest);
    }
    let number = typ;
    let set_code = "NONE";
    if fields.tail != () {
        set_code = fields.tail.to_string().to_upper();
        check_tail(typ, set_code);
        number += "-" + set_code;
    }
    let desc = "MISUMI " + number + " sheet metal bracket, " + table("types", typ, "shape").to_string();
    desc += ", 2019 US catalog p." + table("types", typ, "page").to_string() + ".";
    if set_code == "SET" { desc += " The screws and nuts of the set are not modeled; with them the order is not RoHS compliant."; }
    if table("types", typ, "design") == "angle" && typ != "HPTBD6-50" { desc += " The bend is drawn from the side view, approximate."; }
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, set_code: set_code };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), applicable_screws: table("types", typ, "screws"), applicable_nuts: table("types", typ, "nuts"), description: desc };
    #{ configuration: typ, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    if parameters.set_code == "NONE" { return #{ part_type: parameters.part_type }; }
    #{ part_type: parameters.part_type, tail: parameters.set_code }
}
