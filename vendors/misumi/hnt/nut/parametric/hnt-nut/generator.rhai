// Only HNTT and its bulk package; sibling types are outside this package.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    if typ.contains("HNTTV") || typ.contains("HNTTSN") {       // printed types whose nut is not drawn here
        let page = "2756";
        if typ.ends_with("5") { page = "2710"; }
        if typ.ends_with("8") { page = "2796"; }
        refuse("not_modelled", typ + ": valid type, not modeled (2019 US p." + page + ")");
    }
    let size = table("types", typ, "size");
    if size == () { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
    size = size.to_string();  // numeric-looking cells come back as numbers
    let m = fields.m;
    if m == () {
        let fallback = table("types", typ, "default_m");
        if fallback == "NONE" { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
        m = fallback;
    }
    m = m.to_string();
    let sold = table("sizes", size, "threads").split("|");
    if typ == "HNTTSS6" || typ == "HNTTZ6" { sold = ["6"]; }
    if typ == "HNTTSS8" || typ == "HNTTZ8" { sold = ["8"]; }
    if typ == "HNTTSS5" || typ == "HNTTZ5" { sold = ["5"]; }
    let found = false;
    for value in sold { if value == m { found = true; } }
    if !found { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
    let pn = typ;
    if fields.m != () { pn += "-" + m; }
    let desc = "MISUMI HNTT pre-assembly insertion nut, 2019 US catalog p.";
    desc += table("sizes", size, "page");
    desc += ". https://us.misumi-ec.com/ Drawn-only flanks and rounds; printed labels win over schematic artwork. Nominal cylindrical thread hole; no helix or lead-in. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, thread_d: m };
    let qty = table("types", typ, "package_qty");
    let props = #{ part_number: pn, material: table("types", typ, "material"), surface: table("types", typ, "surface"), package_quantity: qty, description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, m: parameters.thread_d }
}
