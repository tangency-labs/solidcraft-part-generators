// SKF GE radial spherical plain bearings: SKF catalog, one row per printed designation.
fn resolve(fields) {
    let suffix = fields.suffix.to_string();
    let size = fields.size.to_string();
    let key = "GE";
    if fields.heavy == true { key += "H"; }
    key += size + suffix;
    let bore = table("bearings", key, "d");
    if bore == () {
        let printed = table("unmodelled", key, "page");
        if printed != () { refuse("not_modelled", key + " (SKF catalog p." + printed.to_string() + ") is not modeled"); }
        if suffix == "ESL" { refuse("not_modelled", key + ": the ESL multi-groove version (SKF catalog p.104, on request) is not modeled"); }
        if fields.heavy == true || suffix == "ES-2RS" || suffix == "ES-2LS" {
            refuse("invalid", key + ": the SKF catalog prints no such designation (pp.104, 106, 108 and 132)");
        }
        let page = table("types", suffix, "page").to_string();
        let text = key + ": " + size + " is not a listed " + suffix + " size (SKF catalog p." + page + ")";
        text += "; listed: " + table("types", suffix, "listed");
        refuse("invalid", text);
    }
    let page = table("types", suffix, "page").to_string();
    let desc = "SKF " + key + " " + table("types", suffix, "name").to_string() + ", catalog p." + page;
    desc += ". Printed d, D, B and C; inner ring and outer ring as separate bodies. The ball diameter dk is not printed, so the sphere is appearance, approximate. https://www.skf.com Not made, endorsed or checked by SKF.";
    let params = #{ suffix: suffix, size: size };
    let props = #{ part_number: key, sliding_pair: table("types", suffix, "sliding_pair"), description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ suffix: parameters.suffix, size: parse_int(parameters.size.to_string()) }
}
