// Draft only. Root registration is withheld until all printed features exist.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    if typ.ends_with("GT") {
        refuse("invalid", "valid type, not modeled: three-hole counterbored collar");
    }
    let key = fields.bore.to_string() + "-" + fields.width_code.to_string();
    let types = table("sizes", key, "types");
    if types == () {
        refuse("invalid", "D and B must be listed in 2019 US p.337");
    }
    if typ == "SSCSG" && key == "12-15" {
        refuse("invalid", "CONFLICT: 2019 US p.337 availability cell is a percent sign, not a dot");
    }
    let allowed = types.to_string().split("|");
    if !allowed.contains(typ) {
        refuse("invalid", "type unavailable for this D and B in 2019 US p.337");
    }
    let params = #{ part_type: typ, bore: fields.bore.to_string(), width_code: fields.width_code.to_string() };
    let props = #{ part_number: typ + key, description: "Draft two-hole counterbored collar: clamp thread, chamfers not modeled. Bore uses the midpoint of printed positive deviations. Not verified by MISUMI." };
    #{ configuration: key.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, bore: parameters.bore, width_code: parameters.width_code }
}
