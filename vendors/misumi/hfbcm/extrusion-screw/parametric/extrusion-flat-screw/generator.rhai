// HFBCM, SHFBS and HFBMB hexagon socket flat head screws: MISUMI 2019 US catalog, one row per type and size, the printed length lists per row.
fn is_code(kind, rest) {                // rest: <size>-<length>, exactly as printed, and -SET1 for a pack
    let parts = rest.split("-");
    let column = "lengths";
    if parts.len() == 3 {
        if parts[2] != "SET1" { return false; }
        column = "set_lengths";
    } else if parts.len() != 2 { return false; }
    let lengths = table("screws", kind + parts[0], column);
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
    if last == "" { refuse("invalid", "`" + kind + rest + "` is not a MISUMI extrusion screw ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", kind + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let pack = fields.pack != ();
    let tail = "";
    if pack { tail = "-SET1"; }
    if fields.joined != () { suggest(typ, fields.joined.to_upper() + tail); }
    let size = fields.size_code.to_string();
    let requested = fields.length.to_string();
    if fields.nohyphen != () && fields.nohyphen { suggest(typ, size + "-" + requested + "SET1"); }
    let key = typ + size;
    let page = table("types", typ, "page").to_string();
    let lengths = table("screws", key, "lengths");
    if lengths == () {
        let text = typ + size + ": not offered here; the catalog lists " + typ + " in ";
        text += table("types", typ, "sizes_text");
        text += " (2019 US catalog p." + page + ")";
        refuse("invalid", text);
    }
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
    let number = typ + size + "-" + requested;
    let count = 1;
    let option = "single";
    if pack {
        let packs = table("screws", key, "set_lengths");
        if packs == () || !packs.to_string().split("|").contains(requested) {
            let text = number + "-SET1: no 500-piece pack is printed for this screw (2019 US catalog p.2861); order " + number;
            refuse("invalid", text);
        }
        number += "-SET1";
        count = 500;
        option = "SET1";
    }
    let desc = "MISUMI " + number + " screw for aluminum extrusions, 2019 US catalog p." + page;
    desc += ". Printed head diameter A, head height E, hex socket B and overall length L. The socket depth and the rim above the countersink are appearance, approximate. The thread is a plain cylinder at the major diameter, no helix. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size, length: fields.length, pack: option };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), package_quantity: count, description: desc };
    let hardness = table("types", typ, "hardness");
    if hardness != () { props.hardness = hardness; }
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length: parameters.length, pack: if parameters.pack == "SET1" { "SET1" } else { () } }
}
