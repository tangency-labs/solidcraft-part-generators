// MISUMI plate brackets for 6 and 8 series extrusions, 2019 US catalog pp.2749 and 2788. The checker gives the same words (src/catalogue.py).
fn page_of(typ) { "(2019 US catalog p." + table("types", typ, "page").to_string() + ")" }
fn not_made(typ) {                      // refuses a part number that is read only to be refused; returns for the others
    let why = table("refused", typ, "why");
    if why != () { refuse("not_modelled", typ + ": " + why.to_string()); }
}
fn whole(text) {                        // a printed whole number of at most four digits; -1 when it is written in another way
    if text == "" || text.len() > 4 || text.starts_with("0") { return -1; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return -1; } }
    parse_int(text)
}
fn size_of(tail) {                      // 12 of DC12; -1 when it is written in another way
    if !tail.starts_with("DC") { return -1; }
    whole(tail.sub_string(2))
}
fn in_range(size) { size >= 10 && size <= 20 }
fn check_tail(typ, tail) {              // refuses everything after the part number but DC10 to DC20
    let size = size_of(tail);
    if in_range(size) { return; }
    let code = typ + "-" + tail;
    if size >= 0 { refuse("invalid", code + ": DC " + size.to_string() + " mm is outside DC10 to DC20 in 1 mm steps " + page_of(typ)); }
    refuse("invalid", code + ": " + tail + " is not a printed alteration; printed: DC10 to DC20 in 1 mm steps " + page_of(typ));
}
fn refuse_joined(typ, rest) {           // something behind the part number, but no hyphen between them
    if in_range(size_of(rest)) { refuse("invalid", typ + rest + ": did you mean " + typ + "-" + rest + "?"); }
    refuse("invalid", "`" + typ + rest + "` is not an ordering code of these MISUMI thin, block and plate brackets");
}
fn split_number(typ, tail) {            // HBLPL6-5050DC12 is read as HBLPL6 and 5050DC12: refuses it as HBLPL6-5050 and DC12
    if tail.len() < 5 { return; }
    let plate = typ + "-" + tail.sub_string(0, 4);
    if table("types", plate, "page") != () { refuse_joined(plate, tail.sub_string(4)); }
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    if fields.tail != () { split_number(typ, fields.tail.to_string().to_upper()); }
    not_made(typ);
    if fields.joined != () { refuse_joined(typ, fields.joined.to_string().to_upper()); }
    let number = typ;
    let row = typ;
    let center_d = 10;
    if fields.tail != () {
        let tail = fields.tail.to_string().to_upper();
        check_tail(typ, tail);
        number += "-" + tail;
        row += "-DC";
        center_d = size_of(tail);
    }
    let desc = "MISUMI " + number + " " + table("types", typ, "shape").to_string();
    desc += ", 2019 US catalog p." + table("types", typ, "page").to_string() + ".";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let alt_code = "NONE";
    if number != typ { alt_code = "DC"; }
    let params = #{ part_type: typ, alt_code: alt_code, center_d: parse_float(center_d.to_string()) };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), applicable_screws: table("types", typ, "screws"), description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    if parameters.alt_code == "NONE" { return #{ part_type: parameters.part_type }; }
    #{ part_type: parameters.part_type, tail: "DC" + parameters.center_d.to_int().to_string() }
}
