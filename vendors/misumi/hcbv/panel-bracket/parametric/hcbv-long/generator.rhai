// MISUMI aluminum panel brackets cut to length, 2019 US catalog p.2900. The checker gives the same words (src/catalogue.py).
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
fn form_of(typ) { "the code is " + typ + "-<L>, with -CTW45 or -MH after it, for example " + typ + "-500-CTW45 " + page_of(typ) }
fn check_length(code, length) {
    if length >= 50 && length <= 2000 { return; }
    refuse("invalid", code + ": L " + length.to_string() + " is outside 50 to 2000 mm " + page_of(code.split("-")[0]));
}
fn check_extra(typ, first, extra) {     // refuses everything after the length but one printed alteration
    if extra == "CTW45" || extra == "MH" { return; }
    let base = typ + "-" + first;
    let code = base + "-" + extra;
    if extra == "MW" { refuse("invalid", code + ": did you mean " + base + "-MH?"); }
    if extra == "CTW45-MH" || extra == "MH-CTW45" { refuse("invalid", code + ": the page prints CTW45 or MH, not both " + page_of(typ)); }
    if extra == "SET" {
        let text = code + ": the screw and nut set is not listed for " + typ;
        text += " " + page_of(typ);
        text += "; order " + base;
        refuse("invalid", text + " and the screws and nuts on their own");
    }
    refuse("invalid", code + ": " + extra + " is not a printed alteration; printed: CTW45, MH " + page_of(typ));
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    not_made(typ);
    if fields.joined != () {
        let rest = fields.joined.to_string().to_upper();
        refuse("invalid", typ + rest + ": " + form_of(typ));
    }
    if fields.tail == () { refuse("invalid", typ + ": " + form_of(typ)); }
    let tail = fields.tail.to_string().to_upper();
    let first = tail.split("-")[0];
    let length = whole(first);
    if length < 0 || tail.ends_with("-") { refuse("invalid", typ + "-" + tail + ": " + form_of(typ)); }
    check_length(typ + "-" + tail, length);
    let extra = "";
    if tail != first {
        extra = tail.sub_string(first.len() + 1);
        check_extra(typ, first, extra);
    }
    let cut45 = 0;
    let middle = 0;
    if extra == "CTW45" { cut45 = 1; }
    if extra == "MH" { middle = 1; }
    let desc = "MISUMI " + typ + "-" + tail + " panel bracket, " + table("types", typ, "shape").to_string();
    desc += ", 2019 US catalog p." + table("types", typ, "page").to_string() + ".";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, tail: tail, length: parse_float(length.to_string()), cut45: cut45, middle: middle };
    let props = #{ part_number: typ + "-" + tail, material: table("types", typ, "material"), surface: table("types", typ, "surface"), applicable_screws: table("types", typ, "screws"), applicable_nuts: table("types", typ, "nuts"), description: desc };
    #{ configuration: typ, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, tail: parameters.tail }
}
