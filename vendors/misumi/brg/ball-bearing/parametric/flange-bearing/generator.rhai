// MISUMI FL and MFL double shielded flanged small deep groove ball bearings: MISUMI 2019 US catalog, one row per printed part number.
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let series = fields.series.to_string().to_upper();
    let key = typ + series;
    let page = table("types", typ, "page").to_string();
    let bore = table("bearings", key, "d");
    if bore == () {
        let text = typ + series + "ZZ: " + series + " is not a listed " + typ + " series (2019 US catalog p." + page + ")";
        text += "; listed: " + table("types", typ, "listed");
        refuse("invalid", text);
    }
    let desc = "MISUMI " + typ + series + "ZZ " + table("types", typ, "name").to_string() + ", 2019 US catalog p." + page;
    desc += ". Printed d, D, B, flange diameter D1 and flange thickness C; one solid ring with a shallow recess on each face. The balls, the cage and the shields are appearance, approximate. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, series: series };
    let props = #{ part_number: typ + series + "ZZ", material: table("types", typ, "material"), closure: table("types", typ, "closure"), description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, series: parameters.series }
}
