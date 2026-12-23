// MISUMI post-assembly insertion blind bracket for HFS5: MISUMI 2019 US catalog p.2704. src/brackets.py gives the same words.
fn problem(typ, alt) {
    if alt == "" { return ""; }
    let page = "(2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    typ + "-" + alt + ": no alteration is printed for " + typ + " " + page
}
fn unknown(code) { refuse("invalid", "`" + code + "` is not a MISUMI post-assembly insertion blind bracket for HFS5 ordering code"); }
fn missing_hyphen(typ, tail) {      // always refuses
    unknown(typ + tail);
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    if table("types", typ, "page") == () {
        unknown(typ);
    }
    if fields.tail != () { missing_hyphen(typ, fields.tail.to_string().to_upper()); }
    let alt = "";
    if fields.alt != () { alt = fields.alt.to_string().to_upper(); }
    let wrong = problem(typ, alt);
    if wrong != "" { refuse("invalid", wrong); }
    let number = typ;
    if alt != "" { number += "-" + alt; }
    let desc = "MISUMI " + number + " post-assembly insertion blind bracket set for HFS5 slots, 2019 US catalog p.2704: the body and two nuts, laid out loose beside it. Set screws are not modeled.";
    desc += " Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc };
    #{ configuration: table("types", typ, "config").to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type }
}
