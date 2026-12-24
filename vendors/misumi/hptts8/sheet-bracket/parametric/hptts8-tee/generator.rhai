// MISUMI sheet metal brackets for the HFS8-45 series, 2019 US catalog p.2830. The checker gives the same words (src/catalogue.py).
fn not_made(typ) {                      // refuses a part number that is read only to be refused; returns for the others
    let why = table("refused", typ, "why");
    if why != () { refuse("not_modelled", typ + ": " + why.to_string()); }
}
fn unknown(code) {
    refuse("invalid", "`" + code + "` is not an ordering code of the MISUMI HFS8-45 sheet metal brackets");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    not_made(typ);
    if fields.joined != () {
        let rest = fields.joined.to_string().to_upper();
        if rest == "SET" { refuse("invalid", typ + "SET: did you mean " + typ + "-SET?"); }
        unknown(typ + rest);
    }
    let number = typ;
    let set_code = "NONE";
    if fields.tail != () {
        set_code = fields.tail.to_string().to_upper();
        number += "-" + set_code;
        if set_code != "SET" {
            let text = number + ": " + set_code + " is not a printed alteration; printed: SET (2019 US catalog p.";
            refuse("invalid", text + table("types", typ, "alt_page").to_string() + ")");
        }
    }
    let desc = "MISUMI " + number + " sheet metal bracket, " + table("types", typ, "shape").to_string();
    desc += ", 2019 US catalog p." + table("types", typ, "page").to_string() + ".";
    if set_code == "SET" { desc += " The screws and nuts of the set are not modeled; with them the order is not RoHS compliant."; }
    if table("types", typ, "design") == "angle" { desc += " Bend radii are scaled from the drawing, approximate."; }
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, set_code: set_code };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), applicable_screws: table("types", typ, "screws"), applicable_nuts: table("types", typ, "nuts"), description: desc };
    #{ configuration: typ, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    if parameters.set_code == "NONE" { return #{ part_type: parameters.part_type }; }
    #{ part_type: parameters.part_type, tail: parameters.set_code }
}
