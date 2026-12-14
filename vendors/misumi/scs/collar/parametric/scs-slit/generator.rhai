// Registered draft; omitted features are declared in the root manifest.
fn resolve(fields) {
    if fields.market != () {
        let code = fields.market.to_string() + "-" + fields.economy_code.to_string().to_upper();
        let standard = table("migration", code, "standard_code");
        let message = "not sold on MISUMI US (2019 US catalogue)";
        if standard != () && standard.to_string() != "NONE" {
            message += "; US standard code: " + standard.to_string();
        }
        refuse("invalid", message);
    }
    let typ = fields.part_type.to_upper();
    let key = fields.bore.to_string() + "-" + fields.width_code.to_string();
    let excluded = table("excluded", typ + key, "reason");
    if excluded != () {
        refuse("invalid", excluded.to_string());
    }
    let types = table("sizes", key, "types");
    if types == () {
        refuse("invalid", "D and B must be listed in 2019 US p.332");
    }
    let allowed = types.to_string().split("|");
    if !allowed.contains(typ) {
        refuse("invalid", "type unavailable for this D and B in 2019 US p.332");
    }
    let params = #{ part_type: typ, bore: fields.bore.to_string(), width_code: fields.width_code.to_string() };
    let props = #{ part_number: typ + key, description: "Draft slit collar: clamp thread, chamfers not modeled. Bore uses the midpoint of printed positive deviations. Z uses the printed lower bound. Not verified by MISUMI." };
    #{ configuration: key.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, bore: parameters.bore, width_code: parameters.width_code }
}
