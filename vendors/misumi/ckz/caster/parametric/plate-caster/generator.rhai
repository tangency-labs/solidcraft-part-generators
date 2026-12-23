// MISUMI casters: MISUMI 2019 US catalog pp.3140-3141. The checker gives the same words (src/catalogue.py).
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn either(codes) {                      // "A", "A or B", "A, B or C"
    let text = "";
    let count = codes.len();
    for i in 0..count {
        if i > 0 && i == count - 1 { text += " or "; }
        if i > 0 && i < count - 1 { text += ", "; }
        text += codes[i];
    }
    text
}
fn page_of(typ) {
    "(2019 US catalog p." + table("types", typ, "page").to_string() + ")"
}
fn bare_d(d) {                          // D without leading zeros and without its A or B
    let text = d;
    while text.starts_with("0") { text = text.sub_string(1); }
    if text.ends_with("A") || text.ends_with("B") { text = text.sub_string(0, text.len() - 1); }
    text
}
fn near(typ, d, wheel) {
    let bare = bare_d(d);
    let codes = [];
    for s in table("lists", typ, "items").to_string().split("|") {
        if s != bare && s != bare + "A" && s != bare + "B" { continue; }
        if !listed(table("sizes", typ + s, "wheels"), wheel) { continue; }
        let code = typ + s;
        code += "-" + wheel;
        codes.push(code);
    }
    codes
}
fn unlisted(typ, d, name) {
    let text = name + ": " + typ + " has no D " + d;
    text += " " + page_of(typ) + "; listed: ";
    text + spelled(table("lists", typ, "items"))
}
fn problem(typ, d, wheel) {             // why the catalog does not offer the code, or ""
    let name = typ + d;
    name += "-" + wheel;
    if !listed(table("lists", typ, "items"), d) {
        let text = unlisted(typ, d, name);
        let codes = near(typ, d, wheel);
        if codes.len() > 0 { text += "; did you mean " + either(codes) + "?"; }
        return text;
    }
    let offered = table("sizes", typ + d, "wheels").to_string();
    if listed(offered, wheel) { return ""; }
    let text = name + ": wheel material " + wheel;
    text += " is not printed for " + typ + d;
    text += " " + page_of(typ) + "; printed: ";
    text += spelled(offered);
    if offered.len() == 1 { text += "; did you mean " + typ + d + "-" + offered + "?"; }
    text
}
fn suggest(typ, rest) {                 // not written as printed: always refuses
    let codes = [];
    if !rest.contains("-") {
        for i in 1..rest.len() {
            let d = rest.sub_string(0, i);
            let wheel = rest.sub_string(i);
            if problem(typ, d, wheel) != "" { continue; }
            let code = typ + d;
            code += "-" + wheel;
            codes.push(code);
        }
    }
    let name = typ + rest;
    if codes.len() > 0 { refuse("invalid", name + ": did you mean " + either(codes) + "?"); }
    if listed(table("lists", typ, "items"), rest) {
        let text = name + ": the wheel material is missing; printed for " + name;
        text += ": " + spelled(table("sizes", name, "wheels"));
        refuse("invalid", text + " " + page_of(typ));
    }
    refuse("invalid", "`" + name + "` is not a MISUMI casters ordering code");
}
fn resolve(fields) {
    let typ = fields.caster_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let d = fields.d_code.to_upper();
    let wheel = fields.wheel.to_upper();
    let wrong = problem(typ, d, wheel);
    if wrong != "" { refuse("invalid", wrong); }
    let key = typ + d;
    let number = key + "-" + wheel;
    let params = #{ part_type: typ, d_code: d, wheel_code: wheel };
    #{ configuration: key, parameters: params, properties: props(typ, key, number, wheel) }
}
fn color_of(key, wheel) {
    if wheel == "N" { return table("sizes", key, "n_color").to_string(); }
    table("wheels", wheel, "color").to_string()
}
fn words(typ, number, wheel, color) {
    let desc = "MISUMI " + number + " " + table("types", typ, "name").to_string();
    desc += ", 2019 US catalog p." + table("types", typ, "page").to_string();
    desc += ". Wheel " + table("wheels", wheel, "name").to_string() + " (" + color + ").";
    desc += " The plate size, holes, thickness, overall height, offset, wheel diameter and width are printed values.";
    desc += " Plate outline, fork, swivel race, axle and wheel edge chamfers are appearance, approximate.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn props(typ, key, number, wheel) {
    let color = color_of(key, wheel);
    let radius = table("sizes", key, "r").to_string();
    if radius == "" { radius = "none (fixed)"; } else { radius += " mm"; }
    let out = #{ part_number: number, material: table("types", typ, "body"), surface: table("types", typ, "surface") };
    out.wheel_material = table("wheels", wheel, "name").to_string();
    out.wheel_color = color;
    out.seal = table("types", typ, "seal");
    out.bearings = table("types", typ, "bearings");
    out.wheel_bearing = table("sizes", key, "wheel_bearing");
    out.swivel_radius = radius;
    out.allowable_load = table("sizes", key, "load").to_string() + " N";
    out.description = words(typ, number, wheel, color);
    out
}

fn fields(configuration, parameters) {
    #{ caster_type: parameters.part_type, d_code: parameters.d_code, wheel: parameters.wheel_code }
}
