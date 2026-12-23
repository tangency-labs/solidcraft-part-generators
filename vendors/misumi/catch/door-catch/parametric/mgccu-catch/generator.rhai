// MISUMI MGCCU, 2019 US catalog p.3270. The messages are the checker's (src/catalogue.py).
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let no = fields.no_code.to_string().to_upper();
    let code = typ + no;
    if typ == "MGCC" && no.starts_with("U") {                          // MGCCU is the thin catch's own type
        refuse("invalid", "`" + code + "` is not a MISUMI MGCC, MGCCU and JMCG door catches ordering code");
    }
    let answer = table("near", code, "answer");
    if answer != () { refuse("invalid", code + ": " + answer + " (2019 US catalog p.3270)"); }
    if table("sizes", code, "mass_g") == () {
        let text = code + ": No. " + no + " is not offered for " + typ + " (2019 US catalog p.3270); offered: ";
        refuse("invalid", text + table("lists", "offered", "items"));
    }
    let props = #{ part_number: code, mass_grams: table("sizes", code, "mass_g"), retention_kgf: table("sizes", code, "retention_kgf"), color: table("sizes", code, "color"), description: "MISUMI " + code + " door catch, 2019 US catalog p.3270, shown closed. Unprinted contours are approximate. Screws are not included. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI." };
    #{ configuration: code, parameters: #{ part_number: code }, properties: props }
}

fn fields(configuration, parameters) {
    let code = parameters.part_number.to_string();
    #{ part_type: "MGCCU", no_code: code.sub_string(5) }
}
