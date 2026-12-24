// MISUMI DSB: MISUMI 2019 US catalog p.2166. One row per ordering code.
// The checker's reader (src/catalogue.py) gives the same words.
fn cell(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let name = tbl;
        name += "/" + row;
        name += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn written(rest) {                      // one separator between the type and the size is accepted
    let text = rest.to_string().to_upper();
    if text.starts_with("-") || text.starts_with(".") { return text.sub_string(1); }
    text
}
fn description(code, typ) {
    let text = "MISUMI " + code + " sensor flag bracket, 2019 US catalog p.";
    text += cell("types", typ, "page");
    text += ". The thread is cosmetic on a tap drill bore; the round top and the outside of the bend follow from printed sizes.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let code = typ + written(fields.rest);
    if table("parts", code, "made") == () {
        let text = code + ": not in the table of " + typ;
        text += " (2019 US catalog p." + cell("types", typ, "page");
        refuse("invalid", text + "); offered: " + cell("types", typ, "offered"));
    }
    if cell("parts", code, "made") != "yes" { refuse("not_modelled", code + ": " + cell("parts", code, "reason")); }
    let props = #{ part_number: code, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"),
                   description: description(code, typ) };
    let extra = cell("types", typ, "accessory");
    if extra != "none" { props.accessory = extra + ", not modeled"; }
    #{ configuration: code, parameters: #{}, properties: props }
}

fn fields(configuration, parameters) {
    let typ = cell("parts", configuration, "part_type");
    #{ part_type: typ, rest: configuration.to_string().sub_string(typ.len()) }
}
