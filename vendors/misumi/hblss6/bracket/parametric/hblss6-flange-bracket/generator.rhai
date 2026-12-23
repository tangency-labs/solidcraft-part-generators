// MISUMI 6 series brackets, 2019 US catalog pp.2742, 2743, 2746 and 2747. The checker gives the same words (src/catalogue.py).
fn listed(items, wanted) {
    if items == () { return false; }
    for item in items.to_string().split("|") {
        if item == wanted { return true; }
    }
    false
}
fn spelled(items, joint) {
    let out = "";
    for item in items.to_string().split("|") {
        if out != "" { out += joint; }
        out += item;
    }
    out
}
fn squash(code) {
    let out = "";
    for part in code.split("-") { out += part; }
    out
}
fn page_of(base) { "(2019 US catalog p." + table("types", base, "page").to_string() + ")" }
fn alt_problem(base, alt) {             // why the alteration is not offered for the bracket, or "" when it is
    let code = base + "-" + alt;
    let why = table("refused", code, "why");
    if why != () { return code + ": " + why.to_string(); }
    let alts = table("types", base, "alts");
    if alts == () {
        let text = code + ": no alteration is printed for " + base;
        return text + " " + page_of(base);
    }
    if listed(alts, alt) { return ""; }
    let text = code + ": " + alt + " is not one printed alteration code of ";
    text += base + " " + page_of(base);
    return text + "; printed, one per part number: " + spelled(alts, ", ");
}
fn joined_to(code) {                    // the real code that `code` is with its hyphens moved; () when there is none
    let found = ();
    let wanted = squash(code);
    for base in table("lists", "bases", "items").to_string().split("|") {
        if squash(base) == wanted { found = base; }
        let alts = table("types", base, "alts");
        if alts == () { continue; }
        for alt in alts.to_string().split("|") {
            let full = base + "-" + alt;
            if squash(full) == wanted { found = full; }
        }
    }
    found
}
fn refuse_not_offered(code) {
    for key in table("lists", "not_offered", "items").to_string().split("|") {
        let head = key + "-";
        if code != key && !code.starts_with(head) { continue; }
        refuse("invalid", code + ": " + table("not_offered", key, "why").to_string());
    }
}
fn found_alt(code) {                    // [type, alteration]; refuses every other code
    for base in table("lists", "bases", "items").to_string().split("|") {
        if code == base { return [base, ""]; }
        let head = base + "-";
        if !code.starts_with(head) { continue; }
        let alt = code.sub_string(head.len());
        let wrong = alt_problem(base, alt);
        if wrong != "" { refuse("invalid", wrong); }
        return [base, alt];
    }
    let meant = joined_to(code);
    if meant != () { refuse("invalid", code + ": did you mean " + meant + "?"); }
    refuse_not_offered(code);
    refuse("invalid", "`" + code + "` is not an ordering code of these MISUMI 6 series brackets");
}
fn alt_text(base, alt) {                // what the alteration does; "" without one
    if alt == "" { return ""; }
    let key = alt;
    if listed(table("types", base, "shapes"), alt) { key += "-drawn"; }
    " " + table("alterations", key, "what").to_string() + "."
}
fn surface_of(base) {                   // the stainless steel bracket has no surface treatment
    let surface = table("types", base, "surface");
    if surface == () { return "none printed"; }
    surface
}
fn resolve(fields) {
    let code = fields.stem.to_string().to_upper();
    if fields.tail != () { code += "-" + fields.tail.to_string().to_upper(); }
    if fields.joined != () { code += fields.joined.to_string().to_upper(); }
    let found = found_alt(code);
    let base = found[0];
    let alt = found[1];
    let shape = base;
    if listed(table("types", base, "shapes"), alt) { shape = base + "-" + alt; }
    let desc = "MISUMI " + code + " bracket for 6 series extrusions, 2019 US catalog p.";
    desc += table("types", base, "page").to_string() + ".";
    desc += alt_text(base, alt);
    desc += " Sizes the page does not print are scaled from the figure.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let shown = alt;
    if shown == "" { shown = "NONE"; }
    let params = #{ part_type: base, alt_code: shown };
    let props = #{ part_number: code, material: table("types", base, "material"), surface: surface_of(base), description: desc };
    #{ configuration: shape, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let base = parameters.part_type.to_string();
    let stem = table("types", base, "stem").to_string();
    let tail = base.sub_string(stem.len());
    if parameters.alt_code != "NONE" { tail += "-" + parameters.alt_code; }
    if tail == "" { return #{ stem: stem }; }
    tail = tail.sub_string(1);
    #{ stem: stem, tail: tail }
}
