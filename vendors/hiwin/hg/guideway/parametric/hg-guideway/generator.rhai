fn resolve(fields) {
    let code = fields.ordering_code.to_upper().replace(" ", "");
    let row = table("codes", code, "configuration");
    if row == () {
        let reason = table("refusals", code, "reason");
        if reason != () { refuse("invalid", reason.to_string()); }
        refuse("not_modelled", "Catalogue grammar p.22-23: this code has no modelled configuration; see sample codes");
    }
    #{ configuration: row.to_string(), parameters: #{ ordering_code: code }, properties: #{ part_number: code, description: "HIWIN HG draft catalogue envelopes, G99TE24-2410 p.38-43. Flange and raceways not modelled; end envelopes appearance, approximate. Not made, endorsed or checked by HIWIN." } }
}
fn fields(configuration, parameters) {
    #{ ordering_code: parameters.ordering_code }
}
