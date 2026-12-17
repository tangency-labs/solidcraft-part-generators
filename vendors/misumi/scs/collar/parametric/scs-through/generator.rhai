// Registered ; omitted features are declared in the root manifest.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    if ["SCSW", "PSCSW", "SSCSW"].contains(typ) {
        refuse("not_modelled", "M1 tapped mounting threads are not modeled (2019 US p.338)");
    }
    let key = fields.bore.to_string() + "-" + fields.width_code.to_string();
    let types = table("sizes", key, "types");
    if types == () {
        refuse("invalid", "D and B must be listed in 2019 US p.338");
    }
    let allowed = types.to_string().split("|");
    if !allowed.contains(typ) {
        refuse("invalid", "type unavailable for this D and B in 2019 US p.338");
    }
    let params = #{ part_type: typ, bore: fields.bore.to_string(), width_code: fields.width_code.to_string() };
    let props = #{ part_number: typ + key, description: "two-hole through mounting collar: clamp thread, printed edge chamfers modeled. Bore uses the midpoint of printed positive deviations. Not verified by MISUMI." };
    #{ configuration: key.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, bore: parameters.bore, width_code: parameters.width_code }
}
