fn resolve(fields) {
    let code = fields.code.to_upper();
    let reason = table("refusals", code, "reason");
    if reason != () { refuse("invalid", reason.to_string()); }
    let kind = table("configurations", code, "kind");
    if kind == () { refuse("not_modelled", "Outside the enumerated EG configurations; see p.44-46 ordering rules and codes.txt refusals"); }
    let props = #{ part_number: code, description: "HIWIN EG catalogue envelope, p.57-59. Nominal mounting bores; thread helix, flange profile and raceways not modelled. Not made, endorsed or checked by HIWIN." };
    #{ configuration: code.to_string(), properties: props }
}
fn fields(configuration, parameters) {
    #{ code: configuration.to_string() }
}
