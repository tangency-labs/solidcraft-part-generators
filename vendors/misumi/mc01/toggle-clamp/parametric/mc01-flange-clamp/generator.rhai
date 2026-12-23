// MISUMI toggle clamps, 2019 US catalog p.1780-1781 and p.1790-1791. The messages are the checker's (src/catalogue.py).
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let no = fields.no_code.to_string().to_upper();
    let code = typ + "-" + no;
    if table("sizes", code, "mass_g") == () { refused(typ, no, code) }
    let props = #{ part_number: code, mass_grams: table("sizes", code, "mass_g"), tightening_force_n: table("sizes", code, "force_n"), material: table("sizes", code, "material"), description: "MISUMI " + code + " toggle clamp, " + table("sizes", code, "style") + " handle, 2019 US catalog p." + table("sizes", code, "page") + ", shown clamped. Linkage, handle and unprinted contours are approximate. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI." };
    #{ configuration: code, parameters: #{ part_number: code }, properties: props }
}

fn refused(typ, no, code) {
    if typ == "MC04" && no.ends_with("LS") && table("near", code, "answer") == () {   // the long arm design answers these
        refuse("invalid", "`" + code + "` is not a MISUMI MC01, MC01H and MC04 toggle clamps ordering code");
    }
    let answer = table("near", code, "answer");
    if answer != () { refuse("invalid", code + ": " + answer + " (2019 US catalog p.1780-1781 and p.1790-1791)"); }
    let text = code + ": not offered (2019 US catalog p.1780-1781 and p.1790-1791); offered for " + typ + ": ";
    refuse("invalid", text + table("lists", typ, "items"));
}

fn fields(configuration, parameters) {
    let code = parameters.part_number.to_string();
    let at = if code.starts_with("MC01H") { 5 } else { 4 };
    #{ part_type: code.sub_string(0, at), no_code: code.sub_string(at + 1) }
}
