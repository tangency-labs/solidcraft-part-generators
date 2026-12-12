// Development subset only: listed and maximum standard lengths per size, bottom mounting.
fn resolve(fields) {
    let code = fields.ordering_code.to_upper();
    let configuration = table("bottom_rail_codes", code, "configuration");
    if configuration == () {
        refuse("unsupported", "Development rail design: only p.72 listed and maximum standard lengths, bottom mounting T, accuracy C/H/P; blocks, other lengths and options await modelling");
    }
    let params = #{ ordering_code: code };
    let props = #{ part_number: code, description: "HIWIN WE rail development envelope. S1 pp.72,75. Raceway geometry, rounds and chamfers not modeled. Nominal blind thread envelopes; thread helices not modeled. Not made or checked by HIWIN." };
    #{ configuration: configuration.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ ordering_code: parameters.ordering_code }
}
