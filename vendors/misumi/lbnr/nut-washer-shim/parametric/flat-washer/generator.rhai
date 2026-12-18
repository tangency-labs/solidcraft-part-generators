// PWF and SPWF flat washers: MISUMI 2019 US catalog p.2434, one row per offered type and nominal size.
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string();
    let key = typ + size;
    let page = table("types", typ, "page").to_string();
    let found = table("washers", key, "page");
    if found == () {
        let text = typ + size + ": not offered here; this generator models " + typ + " in ";
        text += table("types", typ, "sizes_text");
        text += " (2019 US catalog p." + page + ")";
        refuse("invalid", text);
    }
    let desc = "MISUMI " + typ + " flat washer, 2019 US catalog p." + page;
    desc += ". Printed d, D and t; a plain flat ring, edges are appearance, approximate. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size };
    let props = #{ part_number: typ + size, material: table("types", typ, "material"), surface: table("types", typ, "surface"), grade: table("types", typ, "grade"), description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
