// LMU and LMUW standard linear bushings: MISUMI 2019 US catalog, one row per printed shaft diameter.
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.shaft_dia.to_string();
    let key = typ + size;
    let page = table("types", typ, "page").to_string();
    let bore = table("bushings", key, "dr");
    if bore == () {
        let text = typ + size + ": " + size + " mm is not a listed " + typ + " shaft diameter (2019 US catalog p." + page + ")";
        text += "; listed: " + table("types", typ, "listed");
        refuse("invalid", text);
    }
    let desc = "MISUMI " + typ + size + " " + table("types", typ, "name").to_string() + ", 2019 US catalog p." + page;
    desc += ". Printed shaft diameter dr, outside diameter D and length L; a plain tube. The balls, the retainer, the seals and the retaining ring grooves are appearance, approximate. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, shaft_dia: size };
    let props = #{ part_number: typ + size, material: table("types", typ, "material"), closure: table("types", typ, "closure"), description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, shaft_dia: parameters.shaft_dia }
}
