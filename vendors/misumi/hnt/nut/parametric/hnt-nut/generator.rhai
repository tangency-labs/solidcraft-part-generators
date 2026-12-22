// Only HNTT and its bulk package; sibling types are outside this package.
fn threads(typ, size) {
    let sold = table("sizes", size, "threads").split("|");
    if typ == "HNTTSS6" || typ == "HNTTZ6" { sold = ["6"]; }
    if typ == "HNTTSS8" || typ == "HNTTZ8" { sold = ["8"]; }
    if typ == "HNTTSS5" || typ == "HNTTZ5" { sold = ["5"]; }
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
    refuse("invalid", "not an HNTT ordering code");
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
    if typ.contains("HNTTV") || typ.contains("HNTTSN") {       // printed types whose nut is not drawn here
        let page = "2756";
        if typ.ends_with("5") { page = "2710"; }
        if typ.ends_with("8") { page = "2796"; }
        refuse("not_modelled", typ + ": valid type, not modeled (2019 US p." + page + ")");
    }
    let size = table("types", typ, "size");
    if size == () { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
    size = size.to_string();  // numeric-looking cells come back as numbers
    let m = fields.m;
    if m == () {
        let fallback = table("types", typ, "default_m");
        if fallback == "NONE" { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
        m = fallback;
    }
    m = m.to_string();
    let sold = threads(typ, size);
    let found = false;
    for value in sold { if value == m { found = true; } }
    if !found { refuse("invalid", "not sold on MISUMI US (2019 US catalog)"); }
    let pn = typ;
    if fields.m != () { pn += "-" + m; }
    let desc = "MISUMI HNTT pre-assembly insertion nut, 2019 US catalog p.";
    desc += table("sizes", size, "page");
    desc += ". https://us.misumi-ec.com/ Drawn-only flanks and rounds; printed labels win over schematic artwork. Nominal cylindrical thread hole; no helix or lead-in. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, thread_d: m };
    let qty = table("types", typ, "package_qty");
    let props = #{ part_number: pn, material: table("types", typ, "material"), surface: table("types", typ, "surface"), package_quantity: qty, description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, m: parameters.thread_d }
}
