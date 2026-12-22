fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = fields.size.to_string();
    let key = "flange_single" + size;
    if table("flange_single_sizes", key, "shaft_d") == () {
        refuse("invalid", "ordering rule: shaft size must appear in the page 379 single flange table");
    }
    let grease = "NONE";
    if fields.grease_code != () { grease = fields.grease_code.to_upper(); }
    let pn = typ + size;
    if grease != "NONE" { pn += grease; }
    let material = "52100 Bearing Steel";
    if typ == "SLHFS" { material = "440C Stainless Steel Equivalent"; }
    let desc = "MISUMI US 2019 catalog p.379. Square flange with its corners cut by the diameter H and four counterbored mounting holes; internal components and undimensioned edge rounds omitted. Not made, endorsed or checked by MISUMI.";
    #{ configuration: key.to_string(), parameters: #{part_type: typ, size: size, grease: grease}, properties: #{part_number: pn, material: material, grease: grease, description: desc} }
}
fn fields(configuration, parameters) {
    let read = #{part_type: parameters.part_type, size: parameters.size};
    if parameters.grease != "NONE" { read.grease_code = parameters.grease; }
    read
}
