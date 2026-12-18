// Only HNTA and its bulk package; sibling types are outside this package.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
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
    if typ == "HNTASS6" || typ == "HNTAZ6" || typ == "HNTAV6" { sold = ["6"]; }
    if typ == "HNTASS8" || typ == "HNTAZ8" || typ == "HNTAV8" { sold = ["8"]; }
    if typ == "HNTASS5" || typ == "HNTAZ5" || typ == "HNTAV5" { sold = ["5"]; }
    let found = false;
    for value in sold { if value == m { found = true; } }
    if !found { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
    let pn = typ;
    if fields.m != () { pn += "-" + m; }
    let desc = "MISUMI HNTA post-assembly insertion nut, 2019 US catalog p.";
    desc += table("sizes", size, "page").to_string();
    desc += ". https://us.misumi-ec.com/ Drawn-only flanks and rounds; printed labels win over schematic artwork. Nominal cylindrical thread hole; no helix or lead-in. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, thread_d: m };
    let qty = table("types", typ, "package_qty");
    let props = #{ part_number: pn, material: table("types", typ, "material"), surface: table("types", typ, "surface"), package_quantity: qty, description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, m: parameters.thread_d }
}
