// Only spring nuts and its bulk package (T = 6.0). HNTASN6 is in hnta-nut; no default thread is printed.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = table("types", typ, "size");
    if size == () { refuse("invalid", "not sold on MISUMI US (2019 US catalogue)"); }
    size = size.to_string();  // numeric-looking cells come back as numbers
    let m = fields.m;
    if m == () { refuse("invalid", "not sold on MISUMI US (2019 US catalogue)"); }
    m = m.to_string();
    let found = false;
    for value in table("types", typ, "threads").to_string().split("|") { if value == m { found = true; } }
    if !found { refuse("invalid", "not sold on MISUMI US (2019 US catalogue)"); }
    let desc = "MISUMI pre-assembly spring nut, 2019 US catalogue p.";
    desc += table("sizes", size, "page").to_string();
    desc += ". https://us.misumi-ec.com/ Drawn-only flanks; small detents, ball and spring mechanism not modelled. SHNTU8 material conflicts: ordering table 316 versus material table 304. Nominal cylindrical thread hole; no helix or lead-in. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, thread_d: m };
    let props = #{ part_number: typ + "-" + m, material: table("types", typ, "material"), surface: table("types", typ, "surface"), package_quantity: table("types", typ, "package_qty"), description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, m: parameters.thread_d }
}
