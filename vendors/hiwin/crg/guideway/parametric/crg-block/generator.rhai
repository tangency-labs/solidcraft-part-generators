fn resolve(fields) {
    let model_code = fields.model_code.to_upper();
    let found = table("blocks", model_code, "size");
    if found == () { refuse("invalid", "pp.183–185: block not tabulated"); }
    #{ configuration: model_code.to_string(), parameters: #{}, properties: #{ part_number: model_code + fields.preload_code + fields.accuracy_code + "+CS", description: "Incomplete CRG envelope; square mounting bores only; flange mounting and rail seating not modelled. Not made or endorsed by HIWIN." } }
}
fn fields(configuration, parameters) {
    #{ model_code: configuration.to_string(), preload_code: "ZA", accuracy_code: "P" }
}
