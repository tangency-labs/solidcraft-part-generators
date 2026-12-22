fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let shape = "compact_single";
    if typ == "LMKW" { shape = "compact_double"; }
    let size = fields.size.to_string();
    let key = shape + size;
    if table("compact_sizes", key, "shaft_d") == () {
        refuse("invalid", "ordering rule: compact shaft sizes are 6, 8, 10, 12 and 16 mm");
    }
    let grease = "NONE";
    if fields.grease_code != () { grease = fields.grease_code.to_upper(); }
    let pn = typ + size;
    if grease != "NONE" { pn += grease; }
    #{configuration: key.to_string(), parameters: #{part_type: typ, size: size, grease: grease}, properties: #{part_number: pn, material: "52100 Bearing Steel", description: "MISUMI US 2019 catalog p.376; compact sleeve with retaining grooves and end chamfers. Balls, retainer and seals not modeled. Not made, endorsed or checked by MISUMI."}}
}
fn fields(configuration, parameters) {
    let read = #{part_type: parameters.part_type, size: parameters.size};
    if parameters.grease != "NONE" { read.grease_code = parameters.grease; }
    read
}
