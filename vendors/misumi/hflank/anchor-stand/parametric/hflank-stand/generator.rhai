// MISUMI L-shaped anchor stands for aluminum extrusions, 2019 US catalog p.2933. The checker gives the same words (src/catalogue.py).
fn refuse_joined(typ, rest) {           // something behind the part number, but no hyphen between them
    if rest == "SET" { refuse("invalid", typ + rest + ": did you mean " + typ + "-SET?"); }
    refuse("invalid", "`" + typ + rest + "` is not an ordering code of these MISUMI L-shaped anchor stands");
}
fn split_number(typ, tail) {            // HFLANK6-3030SET is read as HFLANK6 and 3030SET: refuses it as HFLANK6-3030 and SET
    if tail.len() < 5 { return; }
    let stand = typ + "-" + tail.sub_string(0, 4);
    if table("types", stand, "shape") != () { refuse_joined(stand, tail.sub_string(4)); }
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    if fields.tail != () { split_number(typ, fields.tail.to_string().to_upper()); }
    let why = table("refused", typ, "why");
    if why != () { refuse("invalid", typ + ": " + why.to_string()); }
    if fields.joined != () { refuse_joined(typ, fields.joined.to_string().to_upper()); }
    let number = typ;
    let set_code = "NONE";
    if fields.tail != () {
        set_code = fields.tail.to_string().to_upper();
        number += "-" + set_code;
        if set_code != "SET" { refuse("invalid", number + ": " + set_code + " is not a printed alteration; printed: SET, the screws and nuts (2019 US catalog p.2933)"); }
    }
    let desc = "MISUMI " + number + " " + table("types", typ, "shape").to_string() + ", 2019 US catalog p.2933.";
    if set_code != "NONE" { desc += " Supplied with the screws and nuts, which are not modeled."; }
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, set_code: set_code };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), applicable_extrusion: table("types", typ, "extrusion"), applicable_screws: table("types", typ, "screws"), applicable_nuts: table("types", typ, "nuts"), description: desc };
    #{ configuration: typ, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    if parameters.set_code == "NONE" { return #{ part_type: parameters.part_type }; }
    #{ part_type: parameters.part_type, tail: parameters.set_code }
}
