// 6 series post-assembly leaf spring and short nuts. No default thread is printed, so a bare type is refused.
fn threads(typ) { table("types", typ, "threads").to_string().split("|") }
fn is_sold(typ, m) {
    if table("types", typ, "size") == () { return false; }
    let sold = threads(typ);
    sold.contains(m)
}
fn missing_hyphen(typ, tail) {          // HNTR66: names HNTR6-6 when that is sold; always refuses
    if is_sold(typ, tail) { refuse("invalid", `${typ}${tail}: did you mean ${typ}-${tail}?`); }
    refuse("invalid", "not sold on MISUMI US (2019 US catalog)");
}
fn missing_pack_hyphen(bulk, m) {     // PACKHNTAJ6-6: names PACK-HNTAJ6-6 when that is sold; always refuses
    let typ = "PACK-" + bulk.sub_string(4);
    if is_sold(typ, m) { refuse("invalid", `${bulk}-${m}: did you mean ${typ}-${m}?`); }
    refuse("invalid", "not sold on MISUMI US (2019 US catalog)");
}
fn resolve(fields) {
    if fields.bulk != () { missing_pack_hyphen(fields.bulk.to_upper(), fields.m); }
    let typ = fields.part_type.to_upper();
    if fields.tail != () { missing_hyphen(typ, fields.tail.to_string()); }
    let m = fields.m;
    if m == () { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
    m = m.to_string();
    if !is_sold(typ, m) { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
    let desc = "MISUMI post-assembly leaf spring and short nut, 2019 US catalog p.2760-2761. https://us.misumi-ec.com/ Flanks scaled from the drawing; leaf spring not modeled. Nominal cylindrical holes; no helix or lead-in. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, thread_d: m };
    let props = #{ part_number: typ + "-" + m, material: table("types", typ, "material"), surface: table("types", typ, "surface"), package_quantity: table("types", typ, "package_qty"), description: desc };
    let size = table("types", typ, "size");
    #{ configuration: size.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, m: parameters.thread_d }
}
