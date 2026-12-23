// MISUMI HFGSS tip C, 2019 US catalog p.2560. The messages are the checker's (src/catalogue.py).
fn resolve(fields) {
    let stroke = fields.stroke;
    let force = fields.force;
    let mark = "";
    if fields.has_n { mark = "N"; }
    let code = "HFGSS-C-" + stroke + "-" + mark + force;
    let lmax = table("sizes", stroke.to_string(), "lmax");
    if lmax == () {
        let text = code + ": stroke " + stroke + " is not offered for HFGSS (2019 US catalog p.2560); offered: ";
        refuse("invalid", text + table("lists", "strokes", "items"));
    }
    if !fields.has_n { refuse("invalid", code + ": the HFGSS force is written with N; write HFGSS-C-" + stroke + "-N" + force + " (2019 US catalog p.2560)"); }
    if force < 20 || force > 400 || force % 10 != 0 {
        refuse("invalid", code + ": the HFGSS gas reaction force is 20 to 400 N in 10 N steps (2019 US catalog p.2560)");
    }
    let rate = table("sizes", stroke.to_string(), "rate_percent");
    let props = #{ part_number: code, mass_grams: table("sizes", stroke.to_string(), "mass_g"), stroke_mm: stroke, gas_force_newtons: force, force_change_rate: rate.to_string() + " %", description: "MISUMI " + code + " gas spring, 2019 US catalog p.2560, shown fully extended: " + lmax + " mm between the base faces of the two tips, travel " + stroke + " mm. Unprinted contours are approximate. Brackets are separate codes. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI." };
    #{ configuration: stroke.to_string(), parameters: #{ part_number: code, force_n: force }, properties: props }
}

fn fields(configuration, parameters) {
    #{ stroke: parse_int(configuration), has_n: true, force: parse_int(parameters.force_n.to_string()) }
}
