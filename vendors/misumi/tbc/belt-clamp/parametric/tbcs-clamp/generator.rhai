// TBCS timing belt fittings: MISUMI 2019 US catalog, one row per belt type and width.
// The words of every refusal are the checker's (src/catalogue.py).
fn listed(belt) {
    let text = table("lists", "TBCS" + belt, "items");
    if text == () { return ""; }
    text.to_string()
}
fn is_code(kind, rest) {                // rest: <belt><width>, as printed
    table("sizes", kind + rest) != ()
}
fn suggest(kind, rest) {                // the code lacks the hyphen; always refuses
    if is_code(kind, rest) { refuse("invalid", kind + rest + ": did you mean " + kind + "-" + rest + "?"); }
    refuse("invalid", "`" + kind + rest + "` is not a MISUMI timing belt fitting ordering code");
}
fn other_form(name, gt, page) {         // another tooth form; always refuses
    let like = "S2M";
    if gt == "3GT" { like = "S3M"; }
    let text = name + ": no " + gt + " fitting is listed" + page;
    text += "; " + like + " has the same pitch, another tooth form, and is not interchangeable";
    refuse("invalid", text);
}
fn s_for_p(typ, rest, name, page) {     // refuses when the S_M code of a P_M one is listed
    let other = "S" + rest.sub_string(1);
    if !is_code(typ, other) { return; }
    let text = name + ": the page lists no P_M fitting; an S_M fitting can be used with a P_M belt" + page;
    refuse("invalid", text + "; did you mean " + typ + "-" + other + "?");
}
fn longest_belt(rest) {
    let belt = "";
    for item in table("lists", "belts", "items").split("|") {
        if rest.starts_with(item) && item.len() > belt.len() { belt = item; }
    }
    belt
}
fn joined_list(items) {
    let text = "";
    for item in items.split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn not_offered(name, belt, page) {      // the belt type has no TBCS; always refuses
    let types = joined_list(table("lists", "TBCS", "items").to_string());
    let text = name + ": " + belt + " is not offered as TBCS" + page;
    refuse("invalid", text + "; TBCS belt types: " + types);
}
fn unlisted(typ, rest, name, page) {    // no such row: say why; always refuses
    for gt in ["2GT", "3GT"] {
        if rest.starts_with(gt) { other_form(name, gt, page); }
    }
    for p in ["P2M", "P3M", "P5M", "P8M"] {
        if rest.starts_with(p) { s_for_p(typ, rest, name, page); }
    }
    let belt = longest_belt(rest);
    if belt == "" { refuse("invalid", "`" + name + "` is not a MISUMI timing belt fitting ordering code"); }
    let widths = listed(belt);
    if widths == "" { not_offered(name, belt, page); }
    let text = name + ": not a listed width" + page;
    text += "; " + typ + "-" + belt + " widths: ";
    refuse("invalid", text + joined_list(widths));
}
fn described(typ, name) {
    let page = table("types", typ, "page").to_string();
    "MISUMI " + name + " timing belt fitting, 2019 US catalog p." + page
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let rest = fields.rest.to_upper();
    let name = typ + "-" + rest;
    let key = typ + rest;
    let page = " (2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    if !is_code(typ, rest) { unlisted(typ, rest, name, page); }
    let desc = described(typ, name);
    desc += ". Toothed rack and flat support plate with printed A, B, T1, T2, L, P, d and hole count. Teeth are not modeled: the tooth face is flat at the tooth tips. The stacked position of the plate is appearance, approximate. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let belt = table("sizes", key, "belt");
    let params = #{ part_type: typ, rest: rest };
    let material = table("types", typ, "material");
    let surface = table("types", typ, "surface");
    let width = table("sizes", key, "W").to_string() + " mm";
    let tooth = table("sizes", key, "h").to_string() + " mm";
    let props = #{ part_number: name, material: material, surface: surface, belt_type: belt, belt_width: width, tooth_depth: tooth, description: desc };
    props.included_screws = table("sizes", key, "screw") + ", with nuts";
    if belt == "MXL" && table("sizes", key, "width_code").to_string() == "025" { props.applicable_belt = "MXL019"; }
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
