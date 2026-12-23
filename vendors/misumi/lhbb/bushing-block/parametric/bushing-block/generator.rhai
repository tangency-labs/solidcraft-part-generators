// MISUMI wide linear bushing blocks: 2019 US catalog p.400. The checker gives the same words (src/catalogue.py).
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn listed(items, wanted) {
    for item in items.to_string().split("|") {
        if item != "" && item == wanted { return true; }
    }
    false
}
fn not_code(number) {
    refuse("invalid", "`" + number + "` is not a MISUMI wide linear bushing blocks ordering code");
}
fn whole(text) {                        // digits without a leading zero
    if text == "" || text.starts_with("0") { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn lettered(text) { text.ends_with("L") || text.ends_with("G") || text.ends_with("H") }
fn number_of(text) {                    // the text without its grease letter
    if lettered(text) { return text.sub_string(0, text.len() - 1); }
    text
}
// The code a slightly different spelling stands for, or "".
fn near(typ, rest, offered) {
    let tail = rest;
    if tail.starts_with("M") { tail = tail.sub_string(1); }
    for i in 0..tail.len() {
        if tail.starts_with("0") { tail = tail.sub_string(1); }
    }
    let grease = "";
    if lettered(tail) {
        grease = tail.sub_string(tail.len() - 1);
        tail = tail.sub_string(0, tail.len() - 1);
    }
    if tail.ends_with("-") || tail.ends_with(".") {
        if grease == "" { return ""; }
        tail = tail.sub_string(0, tail.len() - 1);
    }
    if !listed(offered, tail) { return ""; }
    typ + tail + grease
}
fn resolve(fields) {
    if fields.clamp_type != () {
        let text = fields.clamp_type.to_string() + fields.joined.to_string().to_upper();
        text += ": the clamp-lever blocks are not modeled, the page prints no size for their shaft clamp collar ";
        refuse("not_modelled", text + "(2019 US catalog p." + table("clamp", fields.clamp_type.to_string(), "page").to_string() + ")");
    }
    let typ = fields.part_type.to_string();
    let rest = "";
    if fields.joined != () {
        rest = fields.joined.to_string().to_upper();
    } else {
        rest = fields.size_code.to_string().to_upper();
        if fields.grease != () { rest += fields.grease.to_string().to_upper(); }
    }
    let number = typ + rest;
    let style = table("types", typ, "style").to_string();
    let offered = table("lists", typ, "items");
    let dr = number_of(rest);
    let page = "(2019 US catalog p.400)";
    if !whole(dr) || !listed(offered, dr) {
        let meant = near(typ, rest, offered);
        if meant != "" { refuse("invalid", number + ": did you mean " + meant + "?"); }
        if !whole(dr) { not_code(number); }
        let text = number + ": dr " + dr;
        if listed(table("lists", style, "items"), dr) {
            text += " is not offered as " + typ + ", p.375 lists no " + table("types", typ, "bushing").to_string();
            text += " bushing above dr " + table("lists", typ, "last").to_string() + " (2019 US catalog p.375); LHBBW" + rest;
            refuse("invalid", text + " is offered");
        }
        if table("sizes", dr, "thread") != () {
            if table("sizes", dr, style) != () {
                text += " is not modeled, the page prints no thread depth for it ";
                refuse("not_modelled", text + page);
            }
            text += " is not offered as " + typ;
        } else {
            text += " is not listed";
        }
        refuse("invalid", text + " " + page + "; listed: " + spelled(offered));
    }
    let grease = "none";
    if lettered(rest) { grease = rest.sub_string(rest.len() - 1); }
    let bushing = table("types", typ, "bushing").to_string() + dr;
    let tapped = table("sizes", dr, "thread").to_string();
    let holes = table("types", typ, "holes").to_string();
    let desc = "MISUMI " + number + " linear bushing block, " + style + " type, with two " + bushing + " bushings, 2019 US catalog p.400.";
    desc += " The top face is the mounting face, h from the bore axis; the datum side face is opposite the grease fitting.";
    desc += " The bushings are plain sleeves at both ends and the grease fitting a plain cylinder (appearance, approximate).";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: dr, grease: grease };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), bushing: bushing, mounting_holes: holes + " x " + tapped, operating_temperature: table("types", typ, "temperature").to_string() + " deg C", description: desc };
    #{ configuration: style + "-" + dr, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let out = #{ part_type: parameters.part_type, size_code: parameters.size_code };
    if parameters.grease.to_string() != "none" { out.grease = parameters.grease; }
    out
}
