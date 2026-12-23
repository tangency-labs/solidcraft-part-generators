// MISUMI HFBRB, 2019 US catalog p.2560.
fn resolve(fields) {
    let code = fields.part_type.to_string().to_upper();
    let props = #{ part_number: code, mass_grams: table("sizes", code, "mass_g"), description: "MISUMI " + code + " bracket for HFGSS gas springs, 2019 US catalog p.2560. Unprinted contours are approximate. Mounting screws are not included. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI." };
    #{ configuration: code, parameters: #{ part_number: code }, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_number.to_string() }
}
