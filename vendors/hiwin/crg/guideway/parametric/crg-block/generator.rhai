fn resolve(fields) {
    let model_code = fields.model_code.to_upper();
    let preload_code = fields.preload_code.to_string().to_upper();
    let accuracy_code = fields.accuracy_code.to_string().to_upper();
    if preload_code == "ZB" {
        refuse("invalid", "p.173: ZB preload requires a non-interchangeable matched assembly");
    }
    if preload_code != "Z0" && preload_code != "ZA" {
        refuse("invalid", "p.173: interchangeable block preload must be Z0 or ZA");
    }
    if accuracy_code == "SP" || accuracy_code == "UP" {
        refuse("invalid", "p.173: SP/UP accuracy requires a non-interchangeable matched assembly");
    }
    if accuracy_code != "H" && accuracy_code != "P" {
        refuse("invalid", "p.173: interchangeable block accuracy must be H or P");
    }
    let found = table("blocks", model_code, "size");
    if found == () { refuse("invalid", "pp.183–185: block not tabulated"); }
    #{ configuration: model_code + "|" + preload_code + "|" + accuracy_code, parameters: #{}, properties: #{ part_number: model_code + preload_code + accuracy_code + "+CS", description: "Incomplete CRG envelope; nominal mounting bores; flange profile and rail seating not modeled. Not made or endorsed by HIWIN." } }
}
fn fields(configuration, parameters) {
    let identity = configuration.to_string().split("|");
    #{ model_code: identity[0], preload_code: identity[1], accuracy_code: identity[2] }
}
