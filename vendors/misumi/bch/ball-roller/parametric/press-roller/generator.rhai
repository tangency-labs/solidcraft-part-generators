// MISUMI press formed ball rollers, press-fit and flange (BCHW, BCHY): 2019 US catalog pp.1200-1201. The checker gives the same words (src/catalogue.py).
fn digits(text) {
    if text == "" || text.len() > 4 { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn joined(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if item == "" { continue; }
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn has(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn refuse_number(typ, number, no) {
    let offered = table("types", typ, "offered");
    let bare = no;
    while bare.len() > 1 && bare.starts_with("0") { bare = bare.sub_string(1); }
    if has(offered, bare) { refuse("invalid", number + ": did you mean " + typ + bare + "?"); }
    let page = table("types", typ, "page").to_string();
    let text = number + ": " + table("types", typ, "what").to_string() + " " + no + " is not listed for " + typ;
    text += "; listed: " + joined(offered);
    refuse("invalid", text + " (2019 US catalog p." + page + ")");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.code.to_string().to_upper();
    if rest != "" && " -_/.".contains(rest.sub_string(0, 1)) { rest = rest.sub_string(1); }
    let number = typ + rest;
    if !digits(rest) { refuse("invalid", "`" + number + "` is not a MISUMI ball rollers ordering code"); }
    if !has(table("types", typ, "offered"), rest) { refuse_number(typ, number, rest); }
    let desc = "MISUMI " + number + " " + table("types", typ, "shape").to_string() + ", 2019 US catalog p.";
    desc += table("types", typ, "page").to_string() + ". The ball and the outer envelope; the sub balls and inner parts are not modeled.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let load = table("loads", number, "load").to_string() + " N";
    let per = table("types", typ, "per").to_string();
    if per != "" { load += " " + per; }
    let props = #{ part_number: number, material: table("types", typ, "material"), allowable_load: load, description: desc };
    #{ configuration: number, parameters: #{ part_type: typ, size_no: rest }, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, code: parameters.size_no.to_string() }
}
