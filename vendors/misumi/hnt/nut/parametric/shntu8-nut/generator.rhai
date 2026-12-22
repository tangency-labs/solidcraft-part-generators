// Only spring nuts and its bulk package (T = 6.0). HNTASN6 is in hnta-nut; no default thread is printed.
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
fn missing_hyphen(typ, tail) {          // HNTT66: names HNTT6-6 when that is sold; always refuses
    if is_sold(typ, tail) { refuse("invalid", `${typ}${tail}: did you mean ${typ}-${tail}?`); }
    if table("types", typ, "size") != () && is_digits(tail) { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
    refuse("invalid", "not an HNTU ordering code");
}
fn missing_pack_hyphen(bulk, m) {     // PACKHNTT6-6: names PACK-HNTT6-6 when that is sold; always refuses
    let typ = "PACK-" + bulk.sub_string(4);
    if is_sold(typ, m) { refuse("invalid", `${bulk}-${m}: did you mean ${typ}-${m}?`); }
    refuse("invalid", "not an HNTT ordering code");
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
    let desc = "MISUMI pre-assembly spring nut, 2019 US catalog p.";
    desc += table("sizes", size, "page").to_string();
    desc += ". https://us.misumi-ec.com/ Drawn-only flanks; small detents, ball and spring mechanism not modeled. SHNTU8 material conflicts: ordering table 316 versus material table 304. Nominal cylindrical thread hole; no helix or lead-in. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, thread_d: m };
    let props = #{ part_number: typ + "-" + m, material: table("types", typ, "material"), surface: table("types", typ, "surface"), package_quantity: table("types", typ, "package_qty"), description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, m: parameters.thread_d }
}
