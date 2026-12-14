// HNTE6/8 and SHNTE6/8 share the stopper-integrated drawing. The page prints no default thread, so a bare code is refused.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = table("types", typ, "size");
    if size == () { refuse("invalid", "not sold on MISUMI US (2019 US catalogue)"); }
    size = size.to_string();  // numeric-looking cells come back as numbers
    let m = fields.m;
    if m == () { refuse("invalid", "not sold on MISUMI US (2019 US catalogue)"); }
    m = m.to_string();
    let found = false;
    for value in table("sizes", size, "threads").split("|") { if value == m { found = true; } }
    if typ == "HNTE8" && m == "3" { found = false; }
    if !found { refuse("invalid", "not sold on MISUMI US (2019 US catalogue)"); }
    let desc = "MISUMI HNTE/SHNTE stopper-integrated insertion nut, 2019 US catalogue p.";
    desc += table("sizes", size, "page").to_string();
    desc += ". https://us.misumi-ec.com/ Stopper thickness, flank and rounds are drawn-only; printed labels win. Nominal cylindrical thread hole; no helix or lead-in. Not made, endorsed or checked by MISUMI.";
    let material = table("types", typ, "material") + " (main body); " + table("types", typ, "stopper_material") + " (stopper)";
    let params = #{ part_type: typ, thread_d: m };
    let props = #{ part_number: typ + "-" + m, material: material, surface: table("types", typ, "surface"), package_quantity: "1", description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, m: parameters.thread_d }
}
