// MISUMI steel and aluminum panel brackets with fixed sizes, 2019 US catalog pp.2899 and 2900. The checker gives the same words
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
    let bases = [typ, typ + "-45"];
    if typ.ends_with("S") { bases.push(typ.sub_string(0, typ.len() - 1)); }      // HCBA6SET reads as HCBA6S and ET
    for base in bases {
        if table("types", base, "page") == () { continue; }
        if base != typ && squash(base) == wanted { return base; }
        if squash(base + "-SET") == wanted { return base + "-SET"; }
    }
    ""
}
fn suggest(code, typ, rest) {           // refuses when a listed code is one hyphen away; returns otherwise
    let other = near(typ, rest);
    if other != "" { refuse("invalid", code + ": did you mean " + other + "?"); }
}
fn check_tail(typ, tail) {              // refuses everything after the part number but the set
    if tail == "SET" { return; }
    let code = typ + "-" + tail;
    suggest(code, typ, tail);
    refuse("invalid", code + ": " + tail + " is not a printed alteration; printed: SET " + page_of(typ));
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    not_made(typ);
    if fields.joined != () {
        let rest = fields.joined.to_string().to_upper();
        suggest(typ + rest, typ, rest);
        refuse("invalid", "`" + typ + rest + "` is not an ordering code of the MISUMI panel brackets");
    }
    let number = typ;
    let set_code = "NONE";
    if fields.tail != () {
        set_code = fields.tail.to_string().to_upper();
        check_tail(typ, set_code);
        number += "-" + set_code;
    }
    let desc = "MISUMI " + number + " panel bracket, " + table("types", typ, "shape").to_string();
    desc += ", 2019 US catalog p." + table("types", typ, "page").to_string() + ".";
    if set_code == "SET" { desc += " The screws and nuts of the set are not modeled."; }
    if set_code == "SET" && table("types", typ, "design") != "bent" { desc += " With them the order is not RoHS compliant."; }
    if table("types", typ, "design") == "bent" { desc += " The bend is drawn from the picture, approximate."; }
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, set_code: set_code };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), applicable_screws: table("types", typ, "screws"), applicable_nuts: table("types", typ, "nuts"), description: desc };
    #{ configuration: typ, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    if parameters.set_code == "NONE" { return #{ part_type: parameters.part_type }; }
    #{ part_type: parameters.part_type, tail: parameters.set_code }
}
