// MISUMI toggle clamps, 2019 US catalog p.1780-1781 and p.1790-1791. The messages are the checker's (src/catalogue.py).
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let no = fields.no_code.to_string().to_upper();
    let code = typ + "-" + no + "LS";
    if table("sizes", code, "mass_g") == () { refused(typ, no + "LS", code) }
    let props = #{ part_number: code, mass_grams: table("sizes", code, "mass_g"), tightening_force_n: table("sizes", code, "force_n"), material: table("sizes", code, "material"), description: "MISUMI " + code + " toggle clamp, " + table("sizes", code, "style") + " handle, 2019 US catalog p." + table("sizes", code, "page") + ", shown clamped. Linkage, handle and unprinted contours are approximate. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI." };
    #{ configuration: code, parameters: #{ part_number: code }, properties: props }
}

fn refused(typ, no, code) {
    let answer = table("near", code, "answer");
    if answer != () { refuse("invalid", code + ": " + answer + " (2019 US catalog p.1780-1781 and p.1790-1791)"); }
    let text = code + ": not offered (2019 US catalog p.1780-1781 and p.1790-1791); offered for " + typ + ": ";
    refuse("invalid", text + table("lists", typ, "items"));
}

fn fields(configuration, parameters) {
    let code = parameters.part_number.to_string();
    #{ part_type: "MC04", no_code: code.sub_string(5, code.len() - 7) }
}
