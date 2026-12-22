// BCB hexagon socket button head cap screws: MISUMI 2019 US catalog, one row per size, the printed length list per size.
fn is_code(kind, rest) {                // rest: <size>-<length>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 2 { return false; }
    let lengths = table("screws", kind + parts[0], "lengths");
    if lengths == () { return false; }
    let listed = lengths.to_string().split("|");
    listed.contains(parts[1])
}
fn suggest(kind, rest) {                // the code lacks a hyphen: names every real code with one more; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(kind, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = kind + code;
    }
    if last == "" { refuse("invalid", "`" + kind + rest + "` is not a MISUMI BCB hexagon socket button head cap screws ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", kind + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    if fields.joined != () { suggest("BCB", fields.joined.to_upper()); }
    let typ = "BCB";
    let tkey = "BCB";
    let size = fields.size_code.to_string();
    let key = tkey + size;
    let page = table("types", typ, "page").to_string();
    let lengths = table("screws", key, "lengths");
    if lengths == () {
        let text = typ + size + ": not offered here; this generator models " + typ + " in ";
        text += table("types", typ, "sizes_text");
        text += " (2019 US catalog p." + page + ")";
        refuse("invalid", text);
    }
    let requested = fields.length.to_string();
    let listed = "";
    let found = false;
    for item in lengths.to_string().split("|") {
        if item == requested { found = true; }
        if listed != "" { listed += ", "; }
        listed += item;
    }
    if !found {
        let text = typ + size + "-" + requested + ": " + requested + " mm is not a listed length";
        text += " (2019 US catalog p." + page + "); listed: " + listed;
        refuse("invalid", text);
    }
    let desc = "MISUMI " + typ + " hexagon socket cap screw, 2019 US catalog p." + page;
    desc += ". Printed head diameter A, head height E, hex socket B, minimum socket depth C and length L; plain cylinder at the major thread diameter, no helix. Head shape details and chamfers are appearance, approximate. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ size_code: size, length: fields.length };
    let props = #{ part_number: typ + size + "-" + requested, material: table("types", typ, "material"), surface: table("types", typ, "surface"), strength_class: table("types", typ, "strength_class").to_string(), package_quantity: table("types", typ, "package_qty"), description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ size_code: parameters.size_code, length: parameters.length }
}
