// MISUMI tabbed brackets for 5 series extrusions, 2019 US catalog pp.2692 to 2695. The checker gives the same words (src/catalogue.py).
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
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
fn refuse_not_made(code) {              // a printed type that is not made, with the reason
    for key in table("lists", "not_made", "items").to_string().split("|") {
        let head = key + "-";
        if code != key && !code.starts_with(head) { continue; }
        let text = code + ": " + key + " is printed (2019 US catalog p.";
        text += table("not_made", key, "page").to_string() + ") but not made: ";
        refuse("not_modelled", text + table("not_made", key, "why").to_string());
    }
}
fn found_alt(code) {                    // [base, alteration]; refuses every other code
    let near = table("near", code, "meant");
    if near != () { refuse("invalid", code + ": did you mean " + near + "?"); }
    let meant = joined_to(code);
    if meant != () && meant != code { refuse("invalid", code + ": did you mean " + meant + "?"); }
    for base in table("lists", "bases", "items").to_string().split("|") {
        if code == base { return [base, ""]; }
        let head = base + "-";
        if !code.starts_with(head) { continue; }
        let alt = code.sub_string(head.len());
        let wrong = alt_problem(base, alt);
        if wrong != "" { refuse("invalid", wrong); }
        return [base, alt];
    }
    refuse_not_made(code);
    refuse("invalid", "`" + code + "` is not an ordering code of these MISUMI 5 series tabbed brackets");
}
fn cover_text(base) {                   // what alteration C adds to this bracket
    if table("types", base, "taps") == "drawn" { return " One M5 thread through each side wall."; }
    " They are not drawn: no depth is printed."
}
fn described(code, base, alt) {
    let desc = "MISUMI " + code + " tabbed bracket, 2019 US catalog p.";
    desc += table("types", base, "page").to_string() + ".";
    if alt != "" { desc += " " + table("alterations", alt, "what").to_string() + "."; }
    if alt == "C" { desc += cover_text(base); }
    desc += " Walls, outline and tab places that are not printed are scaled from the figure; tab width and casting reliefs are approximate.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let code = fields.stem.to_string().to_upper();
    if fields.tail != () { code += "-" + fields.tail.to_string().to_upper(); }
    if fields.joined != () { code += fields.joined.to_string().to_upper(); }
    let found = found_alt(code);
    let base = found[0];
    let alt = found[1];
    let shown = alt;
    if shown == "" { shown = "NONE"; }
    let cover = "0";
    if alt == "C" { cover = "1"; }
    let row = table("types", base, "size_row").to_string();
    let material = table("types", base, "material");
    let surface = table("types", base, "surface");
    let desc = described(code, base, alt);
    let params = #{ part_type: base, alt_code: shown, cover: cover };
    let props = #{ part_number: code, material: material, surface: surface, description: desc };
    #{ configuration: row, parameters: params, properties: props }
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
