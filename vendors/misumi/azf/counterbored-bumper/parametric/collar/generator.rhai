// Flanged collars for the counterbored bumpers: MISUMI 2019 US catalog p.2580, one row per printed No.
fn spelled(items, joint) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += joint; }
        text += item;
    }
    text
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, number) {
    let page = " (2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    let types = table("sizes", number, "types");
    let text = typ + number + ": No. " + number;
    if types == () {
        text += " is not listed" + page + "; listed: ";
        return text + spelled(table("types", typ, "numbers"), ", ");
    }
    for item in types.split("|") { if item == typ { return ""; } }
    text += " is for " + spelled(types, " and ");
    text += " only" + page + "; the code is ";
    text + types.split("|")[0] + number
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string().to_upper();
    let wrong = problem(typ, size);
    if wrong != "" { refuse("invalid", wrong); }
    let number = typ + size;
    let desc = "MISUMI " + number + " collar for counterbored urethane bumpers, 2019 US catalog p.";
    desc += table("types", typ, "page").to_string();
    desc += ". H is the sleeve without the flange, h is the flange diameter. Drawn at the nominal sizes with sharp edges, as printed.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
