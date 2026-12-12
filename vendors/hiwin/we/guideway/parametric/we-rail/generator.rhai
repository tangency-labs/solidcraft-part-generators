// Development subset only: first standard length per size, top mounting.
fn resolve(fields) {
    let code = fields.ordering_code.to_upper();
    let size = table("rail_codes", code, "size");
    if size == () {
        refuse("unsupported", "Development rail design: only the first p.72 standard length, top mounting R, accuracy C/H/P; blocks, other lengths and options await modelling");
    }
    let params = #{ ordering_code: code };
    let props = #{ part_number: code, description: "HIWIN WE rail development envelope. S1 pp.72-73. Raceway geometry, rounds and chamfers not modelled. Nominal mounting holes. Not made or checked by HIWIN." };
    #{ configuration: size.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ ordering_code: parameters.ordering_code }
}
