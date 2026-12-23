// Post-assembly spring nuts and their bulk packages. No default thread is printed, so a bare type is refused.
fn threads(typ, size) { table("types", typ, "threads").to_string().split("|") }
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
fn missing_hyphen(typ, tail) {          // HNTP66: names HNTP6-6 when that is sold; always refuses
    if is_sold(typ, tail) { refuse("invalid", `${typ}${tail}: did you mean ${typ}-${tail}?`); }
    if table("types", typ, "size") != () && is_digits(tail) { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
    refuse("invalid", "not an HNTP ordering code");
}
fn missing_pack_hyphen(bulk, m) {     // PACKHNTP6-6: names PACK-HNTP6-6 when that is sold; always refuses
    let typ = "PACK-" + bulk.sub_string(4);
    if is_sold(typ, m) { refuse("invalid", `${bulk}-${m}: did you mean ${typ}-${m}?`); }
    refuse("invalid", "not an HNTP ordering code");
}
fn resolve(fields) {
    if fields.bulk != () { missing_pack_hyphen(fields.bulk.to_upper(), fields.m); }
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
    let desc = "MISUMI post-assembly spring nut, 2019 US catalog p.";
    desc += table("types", typ, "page").to_string();
    desc += ". https://us.misumi-ec.com/ Flanks scaled from the drawing; small detents, ball, spring and their recess not modeled. Nominal cylindrical thread hole; no helix or lead-in. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, thread_d: m };
    let props = #{ part_number: typ + "-" + m, material: table("types", typ, "material"), surface: table("types", typ, "surface"), package_quantity: table("types", typ, "package_qty"), description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, m: parameters.thread_d }
}
