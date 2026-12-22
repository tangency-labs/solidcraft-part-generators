// Short topology: one circular center groove, not two retaining grooves.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = fields.size.to_string();
    let key = "short" + size;
    if table("short_sizes", key, "shaft_d") == () {
        refuse("invalid", "ordering rule: short shaft sizes are 6, 8, 10, 12, 13, 16 and 20 mm");
    }
    let grease = "NONE";
    if fields.grease_code != () { grease = fields.grease_code.to_upper(); }
    let pn = typ + size;
    if grease != "NONE" { pn += grease; }
    let material = "52100 Bearing Steel";
    if typ == "SLMUT" { material = "440C Stainless Steel Equivalent"; }
    let desc = "MISUMI US 2019 catalog p.374. Short sleeve with R/f center groove and outer end rounds; internal components omitted. Not made, endorsed or checked by MISUMI.";
    #{ configuration: key.to_string(), parameters: #{part_type: typ, size: size, grease: grease}, properties: #{part_number: pn, material: material, grease: grease, description: desc} }
}
fn fields(configuration, parameters) {
    let read = #{part_type: parameters.part_type, size: parameters.size};
    if parameters.grease != "NONE" { read.grease_code = parameters.grease; }
    read
}
