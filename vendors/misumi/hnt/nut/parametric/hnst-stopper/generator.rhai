// Only the HNST polyamide stoppers (HNST6, HNST8). The page prints no thread for a stopper, so any "-M" is refused.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    if typ.starts_with("SHNST") { refuse("not_modelled", "SHNST is not modeled: the 2019 US pages give no sectional drawing of the sheet clip"); }
    if typ == "HNST5" && fields.m == () { refuse("not_modelled", "HNST5: valid type, not modeled (2019 US p.2711)"); }
    let size = table("types", typ, "size");
    if size == () { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
    size = size.to_string();  // numeric-looking cells come back as numbers
    if fields.m != () { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
    let desc = "MISUMI HNST stopper for pre-assembly insertion nuts, 2019 US catalog p.";
    desc += table("sizes", size, "page").to_string();
    desc += ". https://us.misumi-ec.com/ Color black. Flat frame with drawn-only outer corner rounds; clip tabs, notches and the bow of the side view are not modeled. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ };
    let props = #{ part_number: typ, material: table("types", typ, "material"), surface: "NONE", package_quantity: "1", description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type }
}
