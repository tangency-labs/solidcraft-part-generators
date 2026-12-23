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
// The number of digits at `from`.
fn digits(all, from) {
    let i = from;
    while i < all.len() && digit(all[i]) { i += 1; }
    i - from
}
fn all_digits(all, from) { from + digits(all, from) == all.len() }
// The size number at the start of the text (3 or 4 digits and C, R, S or X), or "".
fn size_of(text) {
    let all = chars(text);
    let n = digits(all, 0);
    if n < 3 || n > 4 { return ""; }
    if n >= all.len() { return ""; }
    let letter = all[n];
    if !("CRSX".contains(letter)) { return ""; }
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
    if !all_digits(all, start) { return "?"; }
    tail.sub_string(start)
}
fn skip_separators(all, from) {
    let i = from;
    while i < all.len() && separator(all[i]) { i += 1; }
    i
}
fn skip_zeros(all, from) {
    let i = from;
    while i < all.len() && all[i] == "0" { i += 1; }
    i
}
// True when `at` ends the text, or starts a final ".0".
fn whole_end(all, at) {
    if at >= all.len() { return true; }
    if at + 2 != all.len() { return false; }
    if all[at] != "." { return false; }
    all[at + 1] == "0"
}
// H spelled another way (H20, --20, 020, 20.0) as plain digits, or "".
fn near_height(tail) {
    let all = chars(tail);
    let i = skip_separators(all, 0);
    if i < all.len() && all[i] == "H" { i += 1; }
    i = skip_zeros(all, skip_separators(all, i));
    let count = digits(all, i);
    if count == 0 { return ""; }
    if !whole_end(all, i + count) { return ""; }
    let out = "";
    for k in i..i + count { out += all[k]; }
    out
}
fn known(size) { table("sizes", size, "modeled") != () }
fn modeled(size) { known(size) && table("sizes", size, "modeled").to_string() == "yes" }
fn page() { "(2019 US catalog p.810)" }
fn wrong(number) { "`" + number + "` is not a MISUMI ball screw nut brackets ordering code" }
fn check_size(number, size) {
    if !known(size) {
        let text = number + ": size " + size + " is not listed ";
        refuse("invalid", text + page());
    }
    if !modeled(size) {
        let text = number + ": size " + size + " is not modeled, the page prints no L and no l3 for it ";
        refuse("not_modelled", text + page());
    }
}
fn offered(size, height) {
    if height == "" || height.starts_with("0") { return false; }
    listed(table("sizes", size, "H"), height)
}
fn refuse_missing(typ, number, size) {
    let heights = spelled(table("sizes", size, "H"));
    let text = number + ": H is missing; " + size + " is listed with H " + heights;
    let example = typ + size + "-" + table("sizes", size, "first").to_string();
    text += ", for example " + example;
    refuse("invalid", text + " " + page());
}
// Another spelling of an H for a modeled size: suggest the code, or say that H is not listed.
fn refuse_near(typ, number, size, other, written) {
    if listed(table("sizes", size, "H"), other) && written != other {
        let code = typ + size + "-" + other;
        refuse("invalid", number + ": did you mean " + code + "?");
    }
    let heights = spelled(table("sizes", size, "H"));
    let text = number + ": H " + other + " is not listed for " + size + "; listed: ";
    text += heights;
    refuse("invalid", text + " " + page());
}
fn refuse_height(typ, number, size, tail, height, plain) {
    if plain && height == "" { refuse_missing(typ, number, size); }
    if size != "" && modeled(size) {
        let other = near_height(tail);
        let written = "";
        if plain { written = height; }
        if other != "" { refuse_near(typ, number, size, other, written); }
    }
    refuse("invalid", wrong(number));
}
fn describe(code, height) {
    let desc = "MISUMI " + code + " ball screw nut bracket, block type, H " + height;
    desc += " from the mounting face to the bore axis, 2019 US catalog p.810.";
    desc += " The nut flange screws to datum face A, the end with the four or two M1 holes. Threads are cosmetic.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    desc
}
fn answer(typ, size, height) {
    let code = typ + size + "-" + height;
    let material = table("types", typ, "material");
    let surface = table("types", typ, "surface");
    let params = #{ part_type: typ, size_no: size, H: parse_int(height) };
    let props = #{ part_number: code, material: material, surface: surface, description: describe(code, height) };
    #{ configuration: size, parameters: params, properties: props }
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.code.to_string().to_upper();
    let number = typ + rest;
    let size = size_of(rest);
    let tail = "";
    let height = "?";
    if size != "" {
        tail = rest.sub_string(size.len());
        height = height_of(tail);
    }
    // the size is read on its own only when what follows it is nothing or a number
    let plain = size != "" && height != "?";
    if plain { check_size(number, size); }
    if !plain || !offered(size, height) {
        refuse_height(typ, number, size, tail, height, plain);
    }
    answer(typ, size, height)
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, code: parameters.size_no.to_string() + "-" + parameters.H.to_int().to_string() }
}
