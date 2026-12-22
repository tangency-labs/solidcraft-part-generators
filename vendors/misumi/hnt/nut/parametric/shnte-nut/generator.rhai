// HNTE6/8 and SHNTE6/8 share the stopper-integrated drawing. The page prints no default thread, so a bare code is refused.
fn threads(typ, size) {
    let sold = [];
    for value in table("sizes", size, "threads").split("|") { if typ != "HNTE8" || value != "3" { sold.push(value); } }
    sold
}
fn is_sold(typ, m) {
    let size = table("types", typ, "size");
    if size == () { return false; }
    let sold = threads(typ, size.to_string());
    sold.contains(m)
}
fn is_digits(text) {
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn missing_hyphen(typ, tail) {          // HNTT66: names HNTT6-6 when that is sold; always refuses
    if is_sold(typ, tail) { refuse("invalid", `${typ}${tail}: did you mean ${typ}-${tail}?`); }
    if table("types", typ, "size") != () && is_digits(tail) { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
    refuse("invalid", "not an SHNTE ordering code");
}
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    if fields.tail != () { missing_hyphen(typ, fields.tail.to_upper()); }
    let size = table("types", typ, "size");
    if size == () { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
    size = size.to_string();  // numeric-looking cells come back as numbers
    let m = fields.m;
    if m == () { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
    m = m.to_string();
    let found = false;
    for value in threads(typ, size) { if value == m { found = true; } }
    if !found { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
    let desc = "MISUMI HNTE/SHNTE stopper-integrated insertion nut, 2019 US catalog p.";
    desc += table("sizes", size, "page").to_string();
    desc += ". https://us.misumi-ec.com/ Stopper thickness, flank and rounds are drawn-only; printed labels win. Nominal cylindrical thread hole; no helix or lead-in. Not made, endorsed or checked by MISUMI.";
    let material = table("types", typ, "material") + " (main body); " + table("types", typ, "stopper_material") + " (stopper)";
    // shape_revision: the newest shape (docs/designs.md "Shape revisions"); a part saved before it has none and keeps the recipe's 1
    let params = #{ part_type: typ, thread_d: m, shape_revision: "2" };
    let props = #{ part_number: typ + "-" + m, material: material, surface: table("types", typ, "surface"), package_quantity: "1", description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, m: parameters.thread_d }
}
