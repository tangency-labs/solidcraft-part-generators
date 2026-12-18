// SKF GE radial spherical plain bearings: SKF catalog, one row per printed designation.
fn resolve(fields) {
    let suffix = fields.suffix.to_string();
    let size = fields.size.to_string();
    let key = "GE" + size + suffix;
    let page = table("types", suffix, "page").to_string();
    let bore = table("bearings", key, "d");
    if bore == () {
        let text = key + ": " + size + " is not a listed " + suffix + " size (SKF catalog p." + page + ")";
        text += "; listed: " + table("types", suffix, "listed");
        refuse("invalid", text);
    }
    let desc = "SKF " + key + " " + table("types", suffix, "name").to_string() + ", catalog p." + page;
    desc += ". Printed d, D, B and C; inner ring and outer ring as separate bodies. The ball diameter dk is not printed, so the sphere is appearance, approximate. https://www.skf.com Not made, endorsed or checked by SKF.";
    let params = #{ suffix: suffix, size: size };
    let props = #{ part_number: key, sliding_pair: table("types", suffix, "sliding_pair"), description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ suffix: parameters.suffix, size: parameters.size }
}
