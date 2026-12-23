// MISUMI flanged lead screw nuts: MISUMI 2019 US catalog pp.834 and 835, one row per printed d.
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
            refuse("invalid", "`" + typ + size + "` is not a MISUMI flanged lead screw nuts ordering code");
        }
    }
}
fn within(items, size) {
    items.to_string().split("|").contains(size)
}
fn offered(typ, size) {
    within(table("lists", typ, "items"), size)
}
// The checker gives the same words (src/catalogue.py).
fn not_listed(code, typ, size, page) {
    let text = code + ": d " + size;
    text += " is not listed " + page;
    refuse("invalid", text + "; listed: " + spelled(table("lists", typ, "items")));
}
fn right_only(code, size, page) {
    let text = code + " is not listed: d " + size;
    text + " comes with right-hand thread only " + page
}
fn no_pilot(code, typ, size, page) {     // the round flange: its table prints no pilot diameter
    if !offered(typ, size) {
        if within(table("others", typ, "table_sizes"), size) { refuse("invalid", right_only(code, size, page)); }
        not_listed(code, typ, size, page);
    }
    let text = code + " is not modeled: the round flange table prints no pilot diameter D " + page;
    let near = table("near", code, "near");
    if near == () { refuse("not_modelled", text); }
    text += "; did you mean " + near + ", its RoHS compliant version (p.";
    refuse("not_modelled", text + table("near", code, "page").to_string() + ")?");
}
fn other(code, typ, size) {
    let page = "(2019 US catalog p." + table("others", typ, "page").to_string() + ")";
    if table("others", typ, "reason").to_string() == "no_pilot" { no_pilot(code, typ, size, page); }
    let near = table("others", typ, "near").to_string();
    if !offered(near, size) { not_listed(code, near, size, page); }
    let text = code + " is not listed: " + near;
    text += " comes with right-hand thread only " + page;
    refuse("invalid", text + "; did you mean " + near + size + "?");
}
fn check_size(code, typ, size, page) {
    if offered(typ, size) { return; }
    if within(table("types", typ, "table_sizes"), size) {
        let right = typ.sub_string(0, 4) + "R" + size;
        refuse("invalid", right_only(code, size, page) + "; did you mean " + right + "?");
    }
    not_listed(code, typ, size, page);
}
fn described(code, typ) {
    let desc = "MISUMI " + code + " flanged lead screw nut, " + table("parts", code, "hand").to_string() + "-hand thread, 2019 US catalog p.";
    desc += table("types", typ, "page").to_string();
    desc += ". Thread: " + table("parts", code, "thread") + ". Material " + table("parts", code, "material").to_string();
    desc += ". Printed mass " + table("parts", code, "mass").to_string() + " (not checked)";
    desc += ". The threaded hole is a plain bore at d - pitch (appearance, approximate): the model is the same for either hand.";
    if typ == "MTSCR" { desc += " The flange corners are arcs of the D1 circle (appearance, approximate)."; }
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string().to_upper();
    written(typ, size);
    let code = typ + size;
    if table("types", typ, "page") == () { other(code, typ, size); }
    let page = "(2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    check_size(code, typ, size, page);
    let desc = described(code, typ);
    let params = #{ part_type: typ, size_code: size };
    let props = #{ part_number: code, material: table("parts", code, "material"), thread_size: table("parts", code, "thread"), reference_weight: table("parts", code, "mass"), description: desc };
    // SolidCraft stores the top-level description on the part; it does not read `properties`.
    #{ configuration: table("parts", code, "row"), parameters: params, properties: props, description: desc }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
