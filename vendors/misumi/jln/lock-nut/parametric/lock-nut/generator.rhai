// JLN and JLNS lock nuts for bearings: MISUMI 2019 US catalog p.1060, one row per printed No.
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn written(typ, size) {                  // the template also takes letters in a text field, so the No. is checked here
    for c in size.split("") {
        if c != "" && !("0123456789".contains(c)) {
            refuse("invalid", "`" + typ + size + "` is not a MISUMI JLN and JLNS lock nuts for bearings ordering code");
        }
    }
}
// The checker gives the same words (src/catalogue.py).
fn not_listed(typ, size, page) {
    let text = typ + size + ": No. " + size;
    text += " is not listed " + page;
    refuse("invalid", text + "; listed: " + spelled(table("lists", "sizes", "items")));
}
fn resolve(fields) {
    if fields.set_type != () {              // nut and washer together: names the nut alone
        let kit = fields.set_type.to_string();
        let number = fields.set_size.to_string().to_upper();
        written(kit, number);
        let page = "(2019 US catalog p." + table("set_types", kit, "page").to_string() + ")";
        if table("sizes", number, "thread") == () { not_listed(kit, number, page); }
        let text = kit + number + ": the set with the tooth lock washer is not modeled ";
        text += page + "; the nut alone is ";
        refuse("not_modelled", text + table("set_types", kit, "nut") + number);
    }
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string().to_upper();
    written(typ, size);
    let page = "(2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    let thread_size = table("sizes", size, "thread");
    if thread_size == () { not_listed(typ, size, page); }

    let number = typ + size;
    let desc = "MISUMI " + number + " lock nut for bearings, 2019 US catalog p.";
    desc += table("types", typ, "page").to_string();
    desc += ". One end face has the 30 degree outer chamfer. The thread is a plain bore at the nominal diameter (appearance, approximate); the bore chamfers, drawn without a size, are left out.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size };
    let props = #{ part_number: number, material: table("parts", number, "material"), thread_size: thread_size, reference_weight: table("parts", number, "weight"), description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
