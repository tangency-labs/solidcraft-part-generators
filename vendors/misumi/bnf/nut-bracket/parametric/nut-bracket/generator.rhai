// MISUMI ball screw nut brackets, block type: 2019 US catalog p.810. The checker gives the same words (src/catalogue.py).
fn digit(c) { "0123456789".contains(c) && c != "" }
fn separator(c) { c != "" && " -_/.".contains(c) }
fn chars(text) {
    let out = [];
    for c in text.split("") { if c != "" { out.push(c); } }
    out
}
fn listed(items, wanted) {
    for item in items.to_string().split("|") {
        if item != "" && item == wanted { return true; }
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
// The size number at the start of the text (3 or 4 digits and C, R, S or X), or "".
fn size_of(text) {
    let all = chars(text);
    let n = 0;
    while n < all.len() && digit(all[n]) { n += 1; }
    if n < 3 || n > 4 || n >= all.len() || !("CRSX".contains(all[n])) { return ""; }
    text.sub_string(0, n + 1)
}
// What follows the size as written on the page: nothing, or one separator and digits. "?" when it is something else.
fn height_of(tail) {
    let all = chars(tail);
    if all.len() == 0 { return ""; }
    let start = 0;
    if separator(all[0]) { start = 1; }
    let count = all.len() - start;
    if count < 1 || count > 3 { return "?"; }
    for i in start..all.len() { if !digit(all[i]) { return "?"; } }
    tail.sub_string(start)
}
// H spelled another way (H20, --20, 020, 20.0) as plain digits, or "".
fn near_height(tail) {
    let all = chars(tail);
    let i = 0;
    while i < all.len() && separator(all[i]) { i += 1; }
    if i < all.len() && all[i] == "H" { i += 1; }
    while i < all.len() && separator(all[i]) { i += 1; }
    while i < all.len() && all[i] == "0" { i += 1; }
    let out = "";
    while i < all.len() && digit(all[i]) { out += all[i]; i += 1; }
    if out == "" { return ""; }
    if i < all.len() {
        if !(i + 2 == all.len() && all[i] == "." && all[i + 1] == "0") { return ""; }
    }
    out
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.code.to_string().to_upper();
    let number = typ + rest;
    let wrong = "`" + number + "` is not a MISUMI ball screw nut brackets ordering code";
    let page = "(2019 US catalog p.810)";
    let size = size_of(rest);
    let tail = "";
    let height = "?";
    if size != "" {
        tail = rest.sub_string(size.len());
        height = height_of(tail);
    }
    // the size is read on its own only when what follows it is nothing or a number
    let plain = size != "" && height != "?";
    if plain {
        if table("sizes", size, "modeled") == () { refuse("invalid", number + ": size " + size + " is not listed " + page); }
        if table("sizes", size, "modeled").to_string() != "yes" {
            refuse("not_modelled", number + ": size " + size + " is not modeled, the page prints no L and no l3 for it " + page);
        }
    }
    if !plain || height == "" || height.starts_with("0") || !listed(table("sizes", size, "H"), height) {
        if plain && height == "" {
            let text = number + ": H is missing; " + size + " is listed with H " + spelled(table("sizes", size, "H"));
            refuse("invalid", text + ", for example " + typ + size + "-" + table("sizes", size, "first").to_string() + " " + page);
        }
        if size != "" && table("sizes", size, "modeled") != () && table("sizes", size, "modeled").to_string() == "yes" {
            let other = near_height(tail);
            if other != "" {
                if listed(table("sizes", size, "H"), other) && !(plain && height == other) {
                    refuse("invalid", number + ": did you mean " + typ + size + "-" + other + "?");
                }
                let text = number + ": H " + other + " is not listed for " + size + "; listed: ";
                refuse("invalid", text + spelled(table("sizes", size, "H")) + " " + page);
            }
        }
        refuse("invalid", wrong);
    }
    let code = typ + size + "-" + height;
    let desc = "MISUMI " + code + " ball screw nut bracket, block type, H " + height + " from the mounting face to the bore axis, 2019 US catalog p.810.";
    desc += " The nut flange screws to datum face A, the end with the four or two M1 holes. Threads are cosmetic.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_no: size, H: parse_int(height) };
    let props = #{ part_number: code, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, code: parameters.size_no.to_string() + "-" + parameters.H.to_int().to_string() }
}
