// MISUMI CBSSE, CBSKE and CBSTSE ultra low head hexalobular socket screws: 2019 US catalog p.2395.
// The checker gives the same words (src/catalogue.py).
fn lengths_of(typ, size) {
    let found = table("screws", typ + size, "lengths");
    if found == () { return []; }
    found.to_string().split("|")
}
fn joined_list(items) {
    let text = "";
    for item in items {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn is_code(typ, rest) {                 // rest: <M>-<L>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 2 { return false; }
    lengths_of(typ, parts[0]).contains(parts[1])
}
fn suggest(typ, rest) {                 // a hyphen is missing: names every real code with one; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI low head screw ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn near(size) {                         // the size another spelling or the other thread table means
    if size == "2.5" { return "2.6"; }
    if size == "2.6" { return "2.5"; }
    if size.ends_with(".0") { return size.sub_string(0, size.len() - 2); }
    ""
}
fn not_offered(typ, size, length) {
    let text = typ + size + ": not offered; " + typ + " is listed in M";
    text += table("types", typ, "sizes_text").to_string();
    text += " (2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    let other = near(size);
    if other != "" && lengths_of(typ, other).contains(length) {
        text += "; did you mean " + typ + other + "-" + length + "?";
    }
    refuse("invalid", text);
}
fn other_type(text) {                   // CBSSE3-4 read as CBSS with "E3": another design's code, so only the plain message
    text != "" && !("0123456789.".contains(text.sub_string(0, 1)))
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_string()); }
    let size = fields.size_code.to_string();
    let length = fields.length.to_string();
    if other_type(size) { refuse("invalid", "`" + typ + size + "-" + length + "` is not a MISUMI low head screw ordering code"); }
    let listed = lengths_of(typ, size);
    if listed.len() == 0 { not_offered(typ, size, length); }
    let page = table("types", typ, "page").to_string();
    if !listed.contains(length) {
        let text = typ + size + "-" + length + ": " + length + " mm is not a listed length";
        text += " (2019 US catalog p." + page + "); listed: " + joined_list(listed);
        refuse("invalid", text);
    }
    let number = typ + size + "-" + length;
    let desc = "MISUMI " + number + " " + table("types", typ, "name").to_string();
    desc += ", 2019 US catalog p." + page + ". Plain cylinder at the thread diameter, no helix. The recess depth is the printed minimum t, the underside fillet the printed maximum r; the recess outline and the top face shape are approximate.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size, length: fields.length };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), hardness: table("types", typ, "hardness"), strength_class: table("types", typ, "strength_class"), description: desc };
    #{ configuration: "M" + size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length: parameters.length }
}
