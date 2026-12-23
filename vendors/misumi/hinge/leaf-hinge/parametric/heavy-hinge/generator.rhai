// MISUMI hinges, 2019 US catalog pp.2940 and 2941. The same reader serves every hinge design; tables/ holds each design's own types and sizes.
fn listed(items, wanted) {
    for item in items.to_string().split("|") {
        if item == wanted { return true; }
    }
    false
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
// The checker gives the same words (src/catalogue.py).
fn refuse_set(typ, no, code) {
    let text = code;
    if table("types", typ, "sets") == "yes" {
        text += ": the set of screws and nuts is not modeled (2019 US catalog p.2941); the hinge alone is ";
        refuse("not_modelled", text + typ + no);
    }
    text += ": SET and SST are not printed for this type (2019 US catalog p.2941); the hinge is ";
    refuse("invalid", text + typ + no);
}
fn refuse_unlisted(typ, no, code) {
    let answer = table("near", typ + " " + no, "answer");      // the code it stands for, or the type that has this size
    if answer != () { refuse("invalid", code + ": " + answer); }
    let text = code + ": No. " + no;
    text += " is not listed for this type (2019 US catalog p.";
    text += table("types", typ, "page").to_string() + "); listed: ";
    refuse("invalid", text + spelled(table("types", typ, "sizes")));
}
fn described(typ, code) {
    let text = "MISUMI " + code + " hinge, 2019 US catalog p.";
    text += table("types", typ, "page").to_string() + ". ";
    text += table("types", typ, "shown");
    text += " Screws and nuts are not included.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let written = fields.size_code.to_string().to_upper();
    let code = typ + written;
    if (typ == "HHPNL" || typ == "HHPNR") && written.starts_with("K") {       // HHPNLK and HHPNRK are types of the cast hinges
        refuse("invalid", "`" + code + "` is not a MISUMI SHPSNA, SHHPSZ and HHPN hinges ordering code");
    }
    let no = written;
    let altered = written.ends_with("-SET") || written.ends_with("-SST");
    if altered { no = written.sub_string(0, written.len() - 4); }
    if !listed(table("types", typ, "sizes"), no) { refuse_unlisted(typ, no, code); }
    if altered { refuse_set(typ, no, code); }

    let params = #{ part_type: typ, size_code: no };
    let props = #{ part_number: code, hand: table("types", typ, "hand"), material: table("types", typ, "material"), finish: table("types", typ, "finish"), bushings: table("types", typ, "bushings"), mass_grams: table("sizes", no, "mass_grams"), allowable_load_n_two_hinges: table("sizes", no, "load_n"), description: described(typ, code) };
    #{ configuration: no, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
