// MISUMI free angle brackets for HFS5: MISUMI 2019 US catalog p.2705. src/brackets.py gives the same words.
fn problem(typ, alt) {
    let name = typ;
    if alt != "" { name += "-" + alt; }
    let page = "(2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    let config = table("types", typ, "config");
    if config == () || config.to_string() == "" {
        let text = name + ": not made. The page's two views of " + typ;
        text += " put the anti-spin boss on opposite sides of the part, ";
        return text + "so its side is not known " + page;
    }
    if alt == "" { return ""; }
    let printed = table("types", typ, "sets");
    if printed == () || printed.to_string() == "" {
        return name + ": no alteration is printed for " + typ + " " + page;
    }
    if alt == "SET" || alt == "SET3" {
        let meant = typ + "-SET2";
        if alt == "SET" { meant = typ + "-SET1"; }
        let text = name + ": " + alt + " is printed for HBLTBBN20 only; ";
        return text + "did you mean " + meant + "? " + page;
    }
    let found = false;
    let listed = "";
    for item in printed.to_string().split("|") {
        if item == alt { found = true; }
        if listed != "" { listed += ", "; }
        listed += item;
    }
    if !found { return name + ": alteration " + alt + " is not printed; printed: " + listed + " " + page; }
    ""
}
fn unknown(code) { refuse("invalid", "`" + code + "` is not a MISUMI free angle brackets for HFS5 ordering code"); }
fn missing_hyphen(typ, tail) {      // always refuses
    if problem(typ, tail) != "" { unknown(typ + tail); }
    let text = typ + tail;
    text += ": did you mean ";
    text += typ + "-" + tail;
    refuse("invalid", text + "?");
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
    let desc = "MISUMI " + number + " free angle bracket for 20 mm extrusions, 2019 US catalog p.2705. The countersink, the pivot hole, the thread depth and the opening above the thread are scaled or chosen. Screws and nuts are not modeled.";
    desc += " Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc };
    #{ configuration: table("types", typ, "config").to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type }
}
