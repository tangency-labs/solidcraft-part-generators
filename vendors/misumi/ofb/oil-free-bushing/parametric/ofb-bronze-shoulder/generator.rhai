// Mid-band bronze/copper-alloy geometry; end treatments are not modeled.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = fields.size_code.to_upper();
    let key = typ + size;
    let lengths = table("sizes", key, "lengths");
    if lengths == () { refuse("invalid", "size not listed on 2019 US pp.446/449"); }
    let requested = fields.length.to_string();
    let allowed = false;
    for item in lengths.to_string().split("|") {
        if item == requested { allowed = true; }
    }
    if !allowed { refuse("invalid", "L must be a listed discrete length on 2019 US pp.446/449; no alterations"); }
    let params = #{ part_type: typ, size_code: size, length: fields.length };
    let material = "Special Bronze Castings";
    if typ == "MPGZ" { material = "High Tensile Brass Alloy; embedded graphite"; }
    let props = #{ part_number: key + "-" + requested,
        material: material,
        description: "MISUMI US bronze/copper-alloy oil-free bushing; mid-band fits; end treatments omitted. Guide, end treatments, lubrication and surface texture not modeled. Not made, endorsed or checked by MISUMI." };
    #{ configuration: key.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length: parameters.length }
}
