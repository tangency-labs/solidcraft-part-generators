// MISUMI block brackets for 6, 8 and 8-45 series extrusions, 2019 US catalog pp.2748, 2786, 2787 and 2824. The checker gives the same words
// (src/catalogue.py).
fn page_of(typ) { "(2019 US catalog p." + table("types", typ, "page").to_string() + ")" }
fn squash(code) {
    let out = "";
    for part in code.split("-") { out += part; }
    out
}
fn not_made(typ) {                      // refuses a part number that is read only to be refused; returns for the others
    let why = table("refused", typ, "why");
    if why != () { refuse("not_modelled", typ + ": " + why.to_string()); }
}
fn listed(typ, wanted) {
    for alt in table("types", typ, "alts").to_string().split("|") { if alt == wanted { return true; } }
    false
}
fn spelled(typ) {
    let out = "";
    for alt in table("types", typ, "alts").to_string().split("|") {
        if out != "" { out += ", "; }
        out += alt;
    }
    out
}
fn joined_with(base, wanted) {          // the code of `base` that `wanted` spells without hyphens, or ""
    let head = squash(base);
    if !wanted.starts_with(head) { return ""; }
    let rest = wanted.sub_string(head.len());
    if rest == "" { return base; }
    if listed(base, rest) { return base + "-" + rest; }
    ""
}
fn near(typ, rest) {                    // the listed code that differs from this one in its hyphens only, or ""
    for base in [typ, typ + "-45"] {
        if table("types", base, "page") == () { continue; }
        let full = joined_with(base, squash(typ + rest));
        if full != "" { return full; }
    }
    ""
}
fn suggest(code, typ, rest) {           // refuses when a listed code is one hyphen away; returns otherwise
    let other = near(typ, rest);
    if other != "" { refuse("invalid", code + ": did you mean " + other + "?"); }
}
fn check_tail(typ, tail) {              // refuses everything after the part number but one printed set
    if listed(typ, tail) { return; }
    let code = typ + "-" + tail;
    suggest(code, typ, tail);
    refuse("invalid", code + ": " + tail + " is not a printed alteration; printed, one per part number: " + spelled(typ) + " " + page_of(typ));
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    not_made(typ);
    if fields.joined != () {
        let rest = fields.joined.to_string().to_upper();
        suggest(typ + rest, typ, rest);
        refuse("invalid", "`" + typ + rest + "` is not an ordering code of these MISUMI thin, block and plate brackets");
    }
    let number = typ;
    let set_code = "NONE";
    if fields.tail != () {
        set_code = fields.tail.to_string().to_upper();
        check_tail(typ, set_code);
        number += "-" + set_code;
    }
    let desc = "MISUMI " + number + " " + table("types", typ, "shape").to_string();
    desc += ", 2019 US catalog p." + table("types", typ, "page").to_string() + ".";
    if set_code != "NONE" { desc += " Supplied with the " + set_code + " set of screws and nuts, which is not modeled."; }
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, set_code: set_code };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), applicable_screws: table("types", typ, "screws"), applicable_nuts: table("types", typ, "nuts"), description: desc };
    #{ configuration: typ, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    if parameters.set_code == "NONE" { return #{ part_type: parameters.part_type }; }
    #{ part_type: parameters.part_type, tail: parameters.set_code }
}
