// US standard envelope draft. Numeric table cells are converted explicitly.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let shape = table("types", typ, "shape");
    if shape == () { refuse("invalid", "valid type, not modelled"); }
    let size = fields.size.to_string();
    let key = shape.to_string() + size;
    let diameter = table("sizes", key, "shaft_d");
    if diameter == () { refuse("invalid", "size not in US table"); }
    let limit = table("types", typ, "max_size");
    if fields.size > limit { refuse("invalid", "size not sold for this type"); }
    let grease = "NONE";
    if fields.grease != () { grease = fields.grease.to_upper(); }
    let desc = "MISUMI US 2019 catalogue p.375. Envelope draft; retaining grooves, end rounds, balls and retainer not modelled. Not made, endorsed or checked by MISUMI.";
    #{ configuration: key.to_string(), parameters: #{part_type: typ, size: size, grease: grease}, properties: #{part_number: typ+size, material: table("types", typ, "material"), surface: "NONE", grease: grease, description: desc} }
}
fn fields(configuration, parameters) { #{part_type: parameters.part_type, size: parameters.size, grease: parameters.grease} }
