// MISUMI brass lead screw nuts: MISUMI 2019 US catalog pp.836 and 837, one row per printed d.
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn written(typ, size) {                  // the template also takes letters in a text field, so d is checked here
    for c in size.split("") {
        if c != "" && !("0123456789".contains(c)) {
            refuse("invalid", "`" + typ + size + "` is not a MISUMI brass lead screw nuts ordering code");
        }
    }
}
fn offered(typ, size) {
    table("lists", typ, "items").to_string().split("|").contains(size)
}
// The checker gives the same words (src/catalogue.py).
fn not_listed(code, typ, size, page) {
    let text = code + ": d " + size;
    text += " is not listed " + page;
    refuse("invalid", text + "; listed: " + spelled(table("lists", typ, "items")));
}
fn other(code, typ, size) {
    let page = "(2019 US catalog p." + table("others", typ, "page").to_string() + ")";
    let reason = table("others", typ, "reason").to_string();
    if reason == "tapped" {
        refuse("not_modelled", code + ": MTSER is not modeled: the page labels S, where the flange sits on the pilot, and prints no value " + page);
    }
    if reason == "anti_backlash" {
        let text = code + ": the anti-backlash nut MTBLR is not modeled: ";
        refuse("not_modelled", text + "the page sizes neither the joint between its two nuts nor the set screw positions " + page);
    }
    let near = table("others", typ, "near").to_string();
    if !offered(near, size) { not_listed(code, near, size, page); }
    if reason == "renamed" {
        let text = code + " is not listed " + page;
        text += "; the page lists " + near + ", its RoHS compliant version: ";
        refuse("invalid", text + "did you mean " + near + size + "?");
    }
    let text = code + " is not listed: " + near;
    text += " comes with right-hand thread only " + page;
    refuse("invalid", text + "; did you mean " + near + size + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string().to_upper();
    written(typ, size);
    let code = typ + size;
    if table("types", typ, "page") == () { other(code, typ, size); }
    let page = "(2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    if !offered(typ, size) {
        if table("types", typ, "table_sizes").to_string().split("|").contains(size) {
            let text = code + ": d 10 and 12 come as MTSPFR only " + page;
            refuse("invalid", text + "; did you mean MTSPFR" + size + "?");
        }
        not_listed(code, typ, size, page);
    }
    let row = table("parts", code, "row");
    let thread_size = table("parts", code, "thread");
    let desc = "MISUMI " + code + " brass lead screw nut, " + table("parts", code, "hand").to_string() + "-hand thread, 2019 US catalog p.";
    desc += table("types", typ, "page").to_string();
    desc += ". Thread: " + thread_size + ". Printed mass " + table("parts", code, "mass").to_string() + " (not checked)";
    desc += ". The threaded hole is a plain bore at the drawn minor diameter d - pitch (appearance, approximate): the model is the same for either hand.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size };
    let props = #{ part_number: code, material: table("parts", code, "material"), thread_size: thread_size, reference_weight: table("parts", code, "mass"), description: desc };
    // SolidCraft stores the top-level description on the part; it does not read `properties`.
    #{ configuration: row, parameters: params, properties: props, description: desc }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
