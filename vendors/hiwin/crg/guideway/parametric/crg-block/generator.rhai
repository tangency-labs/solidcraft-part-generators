fn resolve(fields) {
    let model_code = fields.model_code.to_upper();
    let found = table("blocks", model_code, "size");
    if found == () { refuse("invalid", "pp.183–185: block not tabulated"); }
    #{ configuration: model_code + "|" + fields.preload_code + "|" + fields.accuracy_code, parameters: #{}, properties: #{ part_number: model_code + fields.preload_code + fields.accuracy_code + "+CS", description: "Incomplete CRG envelope; nominal mounting bores; flange profile and rail seating not modeled. Not made or endorsed by HIWIN." } }
}
fn fields(configuration, parameters) {
    let identity = configuration.to_string().split("|");
    #{ model_code: identity[0], preload_code: identity[1], accuracy_code: identity[2] }
}
