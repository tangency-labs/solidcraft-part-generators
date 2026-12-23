// MISUMI cable carriers with slit, SE14F and SZ14F, 2019 US catalog pp.740-741.
// The words and the order of every refusal are the checker's (src/catalogue.py).
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () || value.to_string() == "" {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn digits(text) {
    if text == "" { return false; }
    for letter in text.chars() {
        let one = letter.to_string();
        if !"0123456789".contains(one) { return false; }
    }
    true
}
fn count_of(text) { parse_int(text) }
fn bad(message) { #{ message: message, unknown: false } }
fn unread(message) { #{ message: message, unknown: true } }
fn split_code(text) {
    let parts = [];
    for part in text.split("-") { parts.push(part); }
    parts
}
fn holes_unplaced(typ) { typ == "SE200F" || typ == "SZ200F" || typ == "SE300F" || typ == "SZ300F" }
// The first rule a whole code breaks; () when the generator makes it.
fn reading(text) {
    let parts = split_code(text);
    let typ = parts[0];
    if holes_unplaced(typ) {
        let message = text + ": " + typ + " is listed, but p.740 gives no dimension across the carrier for the two round countersunk ";
        return bad(message + "holes of its brackets, so it is not modeled");
    }
    if table("types", typ, "slit") == () { return bad("`" + text + "` is not a MISUMI cable carrier ordering code"); }
    let page = " (2019 US catalog pp.740-741)";
    if !written(parts) {
        let usage = typ + " is ordered as " + typ + "-<No.>-<bending radius>-<links>";
        return unread(usage + page);
    }
    let found = size_reading(text, typ, parts[1], page);
    if found != () { return found; }
    found = radius_reading(text, typ, parts, page);
    if found != () { return found; }
    links_reading(text, typ, parts[2], parts[3], page)
}
fn written(parts) {
    if parts.len() != 4 { return false; }
    digits(parts[1]) && digits(parts[2]) && digits(parts[3])
}
fn size_reading(text, typ, no, page) {
    if table("sizes", no, "A") != () { return (); }
    if no == "1" {
        let message = text + ": " + typ + "-1 is listed, but p.741 prints no F for No. 1, so the places of its bracket slots are ";
        return bad(message + "unknown and it is not modeled");
    }
    let message = text + ": " + typ + " is offered with No. 2, 3, 4";
    bad(message + page)
}
fn radius_reading(text, typ, parts, page) {
    let radius = parts[2];
    if table("radii", radius, "links_max") != () { return (); }
    let padded = radius;
    if radius.len() == 1 { padded = "00" + radius; }
    if radius.len() == 2 { padded = "0" + radius; }
    if radius.len() < 3 && table("radii", padded, "links_max") != () {
        let again = typ + "-" + parts[1] + "-" + padded;
        again += "-" + parts[3];
        let message = text + ": the bending radius is written with three digits";
        return bad(message + "; did you mean " + again + "?");
    }
    let message = text + ": " + typ + " is offered with bending radius 028, 038, 048, 075, 100";
    bad(message + page)
}
fn links_reading(text, typ, radius, links, page) {
    if links.len() > 1 && links.starts_with("0") {
        let message = text + ": the number of links is written without a leading zero";
        return bad(message + page);
    }
    let most = cell("radii", radius, "links_max");
    if !outside(links, most) { return (); }
    let message = text + ": " + typ + " with bending radius " + radius;
    message += " takes 1 to " + most + " links";
    bad(message + page)
}
fn outside(links, most) {
    if links.len() > 9 { return true; }
    let size = count_of(links);
    size < 1 || size > count_of(most)
}
fn zero_led(code) {                   // links or No. would begin with 0
    let parts = split_code(code);
    for i in [1, 3] {
        if parts.len() > i && parts[i].starts_with("0") { return true; }
    }
    false
}
fn suggest(text) {                    // one hyphen is missing: name the codes it stands for, when any
    let codes = [];
    for i in 1..text.len() {
        let before = text.sub_string(i - 1, 1);
        let after = text.sub_string(i, 1);
        if before == "-" || after == "-" { continue; }
        let code = text.sub_string(0, i) + "-" + text.sub_string(i);
        if zero_led(code) || reading(code) != () { continue; }
        codes.push(code);
    }
    if codes.len() == 0 { return false; }
    refuse("invalid", text + ": did you mean " + listed(codes) + "?");
}
fn listed(codes) {
    let names = codes[0];
    for i in 1..codes.len() {
        if i == codes.len() - 1 { names += " or "; } else { names += ", "; }
        names += codes[i];
    }
    names
}
fn slit_height(no, slit) {            // the bottom of the wall that carries the slit
    if slit != "inner" { return "0"; }
    let high = parse_float(cell("sizes", no, "B"));
    let inner = parse_float(cell("sizes", no, "A"));
    let middle = (high + inner) / 2.0;
    middle.to_string()
}
fn resolve(fields) {
    let text = fields.part_type.to_string().to_upper() + "-" + fields.rest.to_upper();
    let found = reading(text);
    if found != () {
        if found.unknown { suggest(text); }
        refuse("invalid", found.message);
    }
    let parts = split_code(text);
    let typ = parts[0];
    let no = parts[1];
    let radius = parts[2];
    let links = parts[3];
    let slit = cell("types", typ, "slit");
    let slit_z = slit_height(no, slit);
    let desc = "MISUMI " + text + " cable carrier with slit, 2019 US catalog pp.740-741, ";
    desc += links + " links, bending radius " + radius;
    desc += " (drawn straight). Slit on the " + slit + " circumference. Link and bracket shapes are appearance only.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let rest = no + "-" + radius + "-" + links;
    let params = #{ part_type: typ, rest: rest, links: links, slit_z: slit_z };
    let props = #{ part_number: text, material: "Special plastic", description: desc };
    #{ configuration: no, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
