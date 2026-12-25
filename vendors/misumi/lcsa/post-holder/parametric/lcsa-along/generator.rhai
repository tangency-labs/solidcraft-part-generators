// MISUMI post holders for aluminum extrusions, 2019 US catalog p.2914. The checker gives the same words (src/catalogue.py).
fn has_post(typ, post) {
    for one in table("types", typ, "posts").to_string().split("|") { if one == post { return true; } }
    false
}
fn spelled(typ) {                       // 6, 8, 10
    let out = "";
    for one in table("types", typ, "posts").to_string().split("|") {
        if out != "" { out += ", "; }
        out += one;
    }
    out
}
fn refuse_joined(typ, rest) {           // something behind the part number, but no hyphen between them
    if has_post(typ, rest) { refuse("invalid", typ + rest + ": did you mean " + typ + "-" + rest + "?"); }
    refuse("invalid", "`" + typ + rest + "` is not an ordering code of these MISUMI post holders");
}
fn no_post(typ, last) {
    let text = typ + ": the post diameter D must follow, printed: ";
    text += spelled(typ);
    refuse("invalid", text + last);
}
fn other_post(typ, post, last) {
    let text = typ + "-" + post;
    text += ": D " + post;
    text += " is not printed for " + typ;
    text += "; printed: " + spelled(typ);
    refuse("invalid", text + last);
}
fn post_of(typ, tail) {                 // the printed post diameter behind the hyphen; refuses every other
    let last = " (2019 US catalog p.2914)";
    if tail == () { no_post(typ, last); }
    let post = tail.to_string().to_upper();
    if !has_post(typ, post) { other_post(typ, post, last); }
    post
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let why = table("refused", typ, "why");
    if why != () { refuse("invalid", typ + ": " + why.to_string()); }
    if fields.joined != () { refuse_joined(typ, fields.joined.to_string().to_upper()); }
    let post = post_of(typ, fields.tail);
    let number = typ + "-" + post;
    let desc = "MISUMI " + number + " " + table("types", typ, "shape").to_string() + ", post diameter " + post + " mm, 2019 US catalog p.2914.";
    desc += " The clamping screw is included and not modeled. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, post_code: post };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), applicable_extrusion: table("types", typ, "extrusion"), included_screw: table("screws", number, "screw"), description: desc };
    #{ configuration: number, parameters: params, properties: props }
}

fn fields(configuration, parameters) { #{ part_type: parameters.part_type, tail: parameters.post_code } }
