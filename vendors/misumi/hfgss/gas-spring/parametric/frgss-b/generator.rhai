// MISUMI FRGSS tip B, 2019 US catalog p.2560. The messages are the checker's (src/catalogue.py).
fn resolve(fields) {
    let stroke = fields.stroke;
    let force = fields.force;
    let mark = "";
    if fields.has_n { mark = "N"; }
    let code = "FRGSS-B-" + stroke + "-" + mark + force;
    let lmax = table("sizes", stroke.to_string(), "lmax");
    if lmax == () {
        let text = code + ": stroke " + stroke + " is not offered for FRGSS (2019 US catalog p.2560); offered: ";
        refuse("invalid", text + table("lists", "strokes", "items"));
    }
    if fields.has_n { refuse("invalid", code + ": the FRGSS force is written without N; write FRGSS-B-" + stroke + "-" + force + " (2019 US catalog p.2560)"); }
    if table("forces", stroke.to_string() + "-" + force, "offered") == () {
        let text = code + ": " + force + " N is not offered for FRGSS stroke " + stroke + " (2019 US catalog p.2560); offered: ";
        refuse("invalid", text + table("sizes", stroke.to_string(), "forces"));
    }
    let rate = 34;
    let props = #{ part_number: code, mass_grams: table("sizes", stroke.to_string(), "mass_g"), stroke_mm: stroke, gas_force_newtons: force, force_change_rate: rate.to_string() + " %", description: "MISUMI " + code + " gas spring, 2019 US catalog p.2560, shown fully extended: " + lmax + " mm between the base faces of the two tips, travel " + stroke + " mm. Unprinted contours are approximate. Brackets are separate codes. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI." };
    #{ configuration: stroke.to_string(), parameters: #{ part_number: code, force_n: force }, properties: props }
}

fn fields(configuration, parameters) {
    #{ stroke: parse_int(configuration), has_n: false, force: parse_int(parameters.force_n.to_string()) }
}
