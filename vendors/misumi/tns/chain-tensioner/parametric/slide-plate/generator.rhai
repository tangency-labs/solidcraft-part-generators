// SDPT slide plates for tension: MISUMI 2019 US catalog p.1530, one row per printed D.
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () {
        let text = "`" + typ + fields.joined.to_upper() + "` is not a MISUMI chain tensioner slide plate ordering code";
        refuse("invalid", text + "; write it like SDPT8");
    }
    let d = fields.d_code.to_string();
    if table("sizes", d, "D") == () {
        let text = "SDPT" + d + ": D " + d + " mm is not listed (2019 US catalog p.1530); listed: ";
        refuse("invalid", text + spelled(table("lists", "d", "items")));
    }
    let number = "SDPT" + d;
    let desc = "MISUMI " + number + " slide plate for tension, 2019 US catalog p.1530.";
    desc += " The inner radius at the tab is scaled from the drawing; the unsized corner rounds are not modeled.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, d_code: d };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc };
    #{ configuration: d, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, d_code: parameters.d_code }
}
