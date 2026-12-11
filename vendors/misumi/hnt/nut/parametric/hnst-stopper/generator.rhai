// Only the HNST polyamide stoppers (HNST6, HNST8). The page prints no thread for a stopper, so any "-M" is refused.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = table("types", typ, "size");
    if size == () { refuse("invalid", "not sold on MISUMI US (2019 US catalogue)"); }
    size = size.to_string();  // numeric-looking cells come back as numbers
    if fields.m != () { refuse("invalid", "not sold on MISUMI US (2019 US catalogue)"); }
    let desc = "MISUMI HNST stopper for pre-assembly insertion nuts, 2019 US catalogue p.";
    desc += table("sizes", size, "page").to_string();
    desc += ". https://us.misumi-ec.com/ Colour black. Flat frame with drawn-only outer corner rounds; clip tabs, notches and the bow of the side view are not modelled. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ };
    let props = #{ part_number: typ, material: table("types", typ, "material"), surface: "NONE", package_quantity: "1", description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type }
}
