// Registered ; omitted features are declared in the root manifest.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let key = fields.bore.to_string() + "-" + fields.width_code.to_string();
    let length = "short";
    if typ.ends_with("LS") { length = "long"; }
    let ordering_code = typ + key;
    key += "-" + length;
    let types = table("sizes", key, "types");
    if types == () {
        refuse("invalid", "D and Ds must be listed in 2019 US p.347");
    }
    let allowed = types.to_string().split("|");
    if !allowed.contains(typ) {
        refuse("invalid", "type unavailable for this D and Ds in 2019 US p.347");
    }
    let params = #{ part_type: typ, bore: fields.bore.to_string(), width_code: fields.width_code.to_string() };
    let props = #{ part_number: ordering_code, description: "bearing fixing slit collar: clamp thread, printed edge chamfers modeled. Bore and shoulder use midpoints of printed deviations. Not verified by MISUMI." };
    #{ configuration: key.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, bore: parameters.bore, width_code: parameters.width_code }
}
