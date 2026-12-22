// FB, SFB and PACK-SFB hexagon socket flat head cap screws: MISUMI 2019 US catalog, one row per size, the printed length list per size.
fn is_code(kind, rest) {                // rest: <size>-<length>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 2 { return false; }
    let family = kind;
    if kind == "PACK-SFB" { family = "PACKSFB"; }
    let lengths = table("screws", family + parts[0], "lengths");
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
    if last == "" { refuse("invalid", "`" + kind + rest + "` is not a MISUMI FB, SFB and PACK-SFB hexagon socket flat head cap screws ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", kind + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    if fields.part_type == () {          // PACKSFB2-6: the hyphen after PACK is missing
        let rest = fields.size_code.to_string() + "-" + fields.length.to_string();
        if is_code("PACK-SFB", rest) { refuse("invalid", "PACKSFB" + rest + ": did you mean PACK-SFB" + rest + "?"); }
        refuse("invalid", "`PACKSFB" + rest + "` is not a MISUMI FB, SFB and PACK-SFB hexagon socket flat head cap screws ordering code");
    }
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let tkey = typ;
    if typ == "PACK-SFB" { tkey = "PACKSFB"; }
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
    desc += ". Printed head diameter A, head height E, hex socket B and length L; plain cylinder at the major thread diameter, no helix. Socket depth, head shape details and chamfers are appearance, approximate. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size, length: fields.length };
    let props = #{ part_number: typ + size + "-" + requested, material: table("types", typ, "material"), surface: table("types", typ, "surface"), strength_class: table("types", typ, "strength_class").to_string(), package_quantity: table("types", typ, "package_qty"), description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length: parameters.length }
}
