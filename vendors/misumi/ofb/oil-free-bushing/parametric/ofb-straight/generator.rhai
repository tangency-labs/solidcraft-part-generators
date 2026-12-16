// Mid-band straight geometry only; guide and printed end treatments use revolved profiles.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = fields.size_code.to_upper();
    let key = typ + size;
    let lengths = table("sizes", key, "lengths");
    if lengths == () { refuse("invalid", "size not listed on 2019 US pp.442-443"); }
    let requested = fields.length.to_string();
    let allowed = false;
    for item in lengths.to_string().split("|") {
        if item == requested { allowed = true; }
    }
    if !allowed { refuse("invalid", "L must be a listed discrete length on 2019 US pp.442-443; no alterations"); }
    let params = #{ part_type: typ, size_code: size, length: fields.length };
    let props = #{ part_number: key + "-" + requested,
        material: "High Tensile Brass Alloy with graphite",
        description: "MISUMI US straight oil-free bushing; mid-band fits; printed end treatments. MPBZU outside guide diameter modeled; guide depth is appearance, approximate. End rounds, chamfers, graphite pattern and surface texture not modeled. Not made, endorsed or checked by MISUMI." };
    #{ configuration: key.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length: parameters.length }
}
