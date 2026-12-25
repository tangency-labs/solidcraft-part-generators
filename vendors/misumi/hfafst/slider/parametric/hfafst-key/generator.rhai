// MISUMI sliders for aluminum extrusions, 2019 US catalog p.2909. The checker gives the same words (src/catalogue.py).
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let why = table("refused", typ, "why");
    if why != () { refuse("not_modelled", typ + ": " + why.to_string()); }
    if fields.joined != () {
        let code = typ + fields.joined.to_string().to_upper();
        if table("types", code, "shape") != () { refuse("invalid", code + " is written in one word, without a hyphen or a space"); }
        refuse("invalid", "`" + code + "` is not an ordering code of these MISUMI sliders");
    }
    let desc = "MISUMI " + typ + " " + table("types", typ, "shape").to_string() + ", 2019 US catalog p.2909.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: typ, material: table("types", typ, "material"), applicable_extrusion: table("types", typ, "extrusion"), applicable_screws: table("types", typ, "screws"), description: desc };
    #{ configuration: typ, parameters: #{ part_type: typ }, properties: props }
}

fn fields(configuration, parameters) { #{ part_type: parameters.part_type } }
