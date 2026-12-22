// TBCS timing belt fittings: MISUMI 2019 US catalog, one row per belt type and width.
// The words of every refusal are the checker's (src/catalogue.py).
fn listed(belt) {
    let text = table("lists", "TBCS" + belt, "items");
    if text == () { return ""; }
    text.to_string()
}
fn is_code(kind, rest) {                // rest: <belt><width>, as printed
    table("sizes", kind + rest) != ()
}
fn suggest(kind, rest) {                // the code lacks the hyphen; always refuses
    if is_code(kind, rest) { refuse("invalid", kind + rest + ": did you mean " + kind + "-" + rest + "?"); }
    refuse("invalid", "`" + kind + rest + "` is not a MISUMI timing belt fitting ordering code");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let rest = fields.rest.to_upper();
    let name = typ + "-" + rest;
    let key = typ + rest;
    let page = " (2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    if !is_code(typ, rest) {
        for gt in ["2GT", "3GT"] {
            if rest.starts_with(gt) {
                let like = "S2M";
                if gt == "3GT" { like = "S3M"; }
                let text = name + ": no " + gt + " fitting is listed" + page;
                text += "; " + like + " has the same pitch, another tooth form, and is not interchangeable";
                refuse("invalid", text);
            }
        }
        for p in ["P2M", "P3M", "P5M", "P8M"] {
            if rest.starts_with(p) {
                let other = "S" + rest.sub_string(1);
                if is_code(typ, other) {
                    let text = name + ": the page lists no P_M fitting; an S_M fitting can be used with a P_M belt" + page;
                    refuse("invalid", text + "; did you mean " + typ + "-" + other + "?");
                }
            }
        }
        let belt = "";
        for item in table("lists", "belts", "items").split("|") {
            if rest.starts_with(item) && item.len() > belt.len() { belt = item; }
        }
        if belt == "" { refuse("invalid", "`" + name + "` is not a MISUMI timing belt fitting ordering code"); }
        let widths = listed(belt);
        if widths == "" {
            let types = "";
            for item in table("lists", "TBCS", "items").split("|") {
                if types != "" { types += ", "; }
                types += item;
            }
            refuse("invalid", name + ": " + belt + " is not offered as TBCS" + page + "; TBCS belt types: " + types);
        }
        let text = "";
        for width in widths.split("|") {
            if text != "" { text += ", "; }
            text += width;
        }
        refuse("invalid", name + ": not a listed width" + page + "; " + typ + "-" + belt + " widths: " + text);
    }
    let desc = "MISUMI " + name + " timing belt fitting, 2019 US catalog p." + table("types", typ, "page").to_string();
    desc += ". Toothed rack and flat support plate with printed A, B, T1, T2, L, P, d and hole count. Teeth are not modeled: the tooth face is flat at the tooth tips. The stacked position of the plate is appearance, approximate. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let belt = table("sizes", key, "belt");
    let params = #{ part_type: typ, rest: rest };
    let props = #{ part_number: name, material: table("types", typ, "material"), surface: table("types", typ, "surface"), belt_type: belt, belt_width: table("sizes", key, "W").to_string() + " mm", tooth_depth: table("sizes", key, "h").to_string() + " mm", description: desc };
    props.included_screws = table("sizes", key, "screw") + ", with nuts";
    if belt == "MXL" && table("sizes", key, "width_code").to_string() == "025" { props.applicable_belt = "MXL019"; }
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
