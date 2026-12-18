// LBNR, SLBNR, KNTR and SKNTR hex nuts: MISUMI 2019 US catalog p.2429, one row per offered type and size.
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string();
    let key = typ + size;
    let page = table("types", typ, "page").to_string();
    let height = table("nuts", key, "height");
    if height == () {
        let text = typ + size + ": not offered here; this generator models " + typ + " in ";
        text += table("types", typ, "sizes_text");
        text += " (2019 US catalog p." + page + ")";
        refuse("invalid", text);
    }
    let desc = "MISUMI " + typ + " hex nut, 2019 US catalog p." + page;
    desc += ". Printed width across flats B and height T (JIS class 1) or T1 (JIS class 3); the thread is a plain bore at the major diameter M, no helix. The (e) across corners, chamfers and the thread are appearance, approximate. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size };
    let props = #{ part_number: typ + size, material: table("types", typ, "material"), surface: table("types", typ, "surface"), grade: table("types", typ, "grade"), description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
