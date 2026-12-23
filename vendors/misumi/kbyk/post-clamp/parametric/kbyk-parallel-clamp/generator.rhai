// KBYK, KBYM and KBYS anti-rotation post clamps and their sets with a post: MISUMI 2019 US catalog p.2270.
fn cell(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let name = tbl + "/" + row;
        name += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value
}
fn listed(items, wanted) {
    for item in items.to_string().split("|") { if item == wanted { return true; } }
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
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn page_of(typ) { "(2019 US catalog p." + cell("types", typ, "page").to_string() + ")" }
fn alone(typ, d, length) {              // a clamp without a post, ordered with a length: names the set
    let sets = table("lengths", d, typ + "S").to_string();
    if listed(sets, length) { sets = length; }
    let names = "";
    let count = 0;
    for item in sets.split("|") {
        if names != "" { names += ", "; }
        names += typ + "S" + d + "-" + item;
        count += 1;
    }
    let text = typ + d + "-" + length + ": ";
    text += typ + " is the clamp alone " + page_of(typ);
    if count == 1 { text += "; the set with a post is "; } else { text += "; the sets with a post are "; }
    text + names
}
fn no_length(typ, d) {
    let text = typ + d + ": " + typ;
    text += " is a clamp with a post and needs its length L " + page_of(typ);
    text += "; offered with D " + d + " mm: ";
    text + spelled(table("lengths", d, typ))
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, d, length) {
    let name = typ + d;
    if length != "" { name += "-" + length; }
    let items = cell("lists", "d", "items");
    if !listed(items, d) {
        let text = name + ": D " + d + " mm is not listed ";
        text += page_of(typ) + "; listed: ";
        return text + spelled(items);
    }
    if table("types", typ, "post") == "no" {
        if length == "" { return ""; }
        return alone(typ, d, length);
    }
    if length == "" { return no_length(typ, d); }
    let lengths = table("lengths", d, typ);
    if listed(lengths, length) { return ""; }
    let text = name + ": L " + length + " mm is not offered with D ";
    text += d + " mm " + page_of(typ) + "; offered: ";
    text + spelled(lengths)
}
fn is_code(typ, rest) {                 // rest: <D> or <D>-<L>, exactly as printed
    let parts = rest.split("-");
    if parts.len() > 2 || !digits(parts[0]) { return false; }
    if parts.len() == 1 { return problem(typ, parts[0], "") == ""; }
    if !digits(parts[1]) { return false; }
    problem(typ, parts[0], parts[1]) == ""
}
fn inside_type(typ, rest) {             // KBYK-S15-250: the hyphen is inside the type
    if !rest.starts_with("S") || table("types", typ + "S", "post") == () { return; }
    let after = rest.sub_string(1);
    if is_code(typ + "S", after) { refuse("invalid", typ + " " + rest + ": did you mean " + typ + rest + "?"); }
}
fn suggest(typ, rest) {                 // not written as printed: names every real code with one more hyphen; always refuses
    inside_type(typ, rest);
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
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI KBYK, KBYM and KBYS anti-rotation post clamps ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn description(number, typ, post) {
    let desc = "MISUMI " + number + " anti-rotation post clamp";
    if post { desc += " with its post"; }
    desc += ", 2019 US catalog p." + cell("types", typ, "page").to_string() + ".";
    desc += " Scaled from the drawing, not printed: depth of the clamp piece bore, length of the clamp piece, neck under the knurled head.";
    desc += " Not modeled: knurl, screw inside the block, edge breaks. Tapped holes are cosmetic threads.";
    if post { desc += " The clamp is drawn halfway up the post."; }
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let d = fields.d_code.to_string().to_upper();
    let length = "";
    let rest = d;
    if fields.l_code != () {
        length = fields.l_code.to_string().to_upper();
        rest += "-" + length;
    }
    if !digits(d) || (length != "" && !digits(length)) { suggest(typ, rest); }
    let wrong = problem(typ, d, length);
    if wrong != "" { refuse("invalid", wrong); }

    let post = length != "";
    let number = typ + rest;
    let key = d;
    let steel = d + "-304";             // the stainless steel clamp of D 15 is higher (footnote of p.2270)
    if typ.starts_with("KBYS") && table("sizes", steel, "B") != () { key = steel; }
    let params = #{ part_type: typ, d_code: d, l_code: "NONE" };
    let row = "C" + key;
    if post {
        row = "P" + key;
        params.l_code = length;
        params.post_l = parse_float(length);
    }
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: table("types", typ, "surface") };
    props.clamp_piece = cell("components", "clamp_piece", "material");
    props.knurled_screw = cell("components", "knurled_screw", "material");
    if post {
        props.post_material = table("types", typ, "post_material");
        props.post_surface = table("types", typ, "post_surface");
    }
    props.description = description(number, typ, post);
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let length = ();
    if parameters.l_code != "NONE" { length = parameters.l_code; }
    #{ part_type: parameters.part_type, d_code: parameters.d_code, l_code: length }
}
