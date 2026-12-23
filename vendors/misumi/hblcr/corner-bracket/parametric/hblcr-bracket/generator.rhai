// MISUMI HBLCR5-B and HBLCR5-S: the same bracket; the code only names the cap color.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let color = table("types", typ, "cap_color");
    if color == () {
        refuse("invalid", "not an HBLCR5 ordering code: use HBLCR5-B (black cap) or HBLCR5-S (gray cap)");
    }
    let desc = "MISUMI 2019 US three-way corner bracket HBLCR5, printed p.2703. Printed outline and hole sizes; hole depth is the wall scaled from the drawing (2.3 mm); hole positions and the solid inside are appearance, approximate. Cap and screws are not modeled. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ };
    let props = #{ part_number: typ, material: table("types", typ, "bracket_material"), surface: "Cap: " + color, description: desc };
    #{ configuration: "HBLCR5", parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type }
}
