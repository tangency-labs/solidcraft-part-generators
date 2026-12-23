// MISUMI offset, stepped, spring and torque hinges, 2019 US catalog pp.3260 and 3261. The same reader serves every design;
// tables/ holds each design's own types and sizes.
fn listed(items, wanted) {
    for item in items.to_string().split("|") {
        if item == wanted { return true; }
    }
    false
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn page_of(typ) {
    "(2019 US catalog p." + table("types", typ, "page").to_string() + ")"
}
// The checker gives the same words (src/catalogue.py).
fn refuse_set(typ, no, written, code) {
    let alteration = written.sub_string(written.len() - 3, 3);
    let page = page_of(typ);
    let text = code + ": ";
    if table("types", typ, "sets").to_string().split(" ").contains(alteration) {
        text += "the set of screws and nuts is not modeled " + page;
        text += "; the hinge alone is " + typ + no;
        refuse("not_modelled", text);
    }
    text += alteration + " is not printed for this type " + page;
    text += "; the hinge is " + typ + no;
    refuse("invalid", text);
}
fn refuse_unlisted(typ, no, code) {
    let answer = table("near", typ + " " + no, "answer");
    if answer != () { refuse("invalid", code + ": " + answer); }
    let page = page_of(typ);
    let text = code + ": " + no;
    text += " is not a listed size of " + typ;
    text += " " + page;
    text += "; listed: " + spelled(table("types", typ, "sizes"));
    refuse("invalid", text);
}
fn not_a_code(code) {
    refuse("invalid", "`" + code + "` is not a MISUMI HHSOY, HHPSSD, HHSD, HHSP and HHPT hinges ordering code");
}
fn described(typ, code) {
    let page = table("types", typ, "page").to_string();
    let text = "MISUMI " + code + " hinge, 2019 US catalog p." + page;
    text += ". " + table("types", typ, "shown");
    text += " Screws and nuts are not included.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn found(typ, no, code) {
    let key = typ + " " + no;
    let params = #{ part_type: typ, size_code: no };
    let material = table("types", typ, "material");
    let finish = table("types", typ, "finish");
    let mass = table("sizes", key, "mass_grams");
    let rating = table("sizes", key, "rating");
    let text = described(typ, code);
    let props = #{ part_number: code, material: material, finish: finish, mass_grams: mass, rating: rating, description: text };
    #{ configuration: no, parameters: params, properties: props }
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let written = fields.size_code.to_string().to_upper();
    let code = typ + written;
    if (typ == "HHPT" || typ == "HHPTF") && (written.starts_with("F") || written.starts_with("B")) {
        not_a_code(code);                                        // HHPTF and HHPTFB are types of their own
    }
    let no = written;
    let altered = written.ends_with("-SET") || written.ends_with("-SST");
    if altered { no = written.sub_string(0, written.len() - 4); }
    if !listed(table("types", typ, "sizes"), no) { refuse_unlisted(typ, no, code); }
    if altered { refuse_set(typ, no, written, code); }
    if table("sizes", typ + " " + no) == () { not_a_code(code); }      // another design of this type has it
    found(typ, no, code)
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
