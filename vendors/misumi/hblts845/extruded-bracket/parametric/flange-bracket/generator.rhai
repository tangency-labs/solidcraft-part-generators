// MISUMI extruded brackets for HFS8-45 extrusions, 2019 US catalog p.2820 and p.2821. The checker gives the same words (src/catalogue.py).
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
fn refuse_near(code) {                  // a short spelling such as NBLTD8 or HBLTS845; returns when `code` is none
    for key in table("lists", "near", "items").to_string().split("|") {
        let meant = table("near", key, "meant");
        if meant == () { continue; }
        if code == key {
            refuse("invalid", code + ": did you mean " + spelled(meant, " or ") + "?");
        }
        let head = key + "-";
        if !code.starts_with(head) { continue; }
        let alt = code.sub_string(head.len());
        let full = meant.to_string() + "-" + alt;
        if table("types", meant.to_string(), "alts") == () { continue; }
        if alt_problem(meant.to_string(), alt) == "" {
            refuse("invalid", code + ": did you mean " + full + "?");
        }
    }
}
fn refuse_not_made(code) {
    for key in table("lists", "not_made", "items").to_string().split("|") {
        let head = key + "-";
        if code != key && !code.starts_with(head) { continue; }
        let page = table("not_made", key, "page");
        if page == () { continue; }
        let text = code + ": " + key + " is printed (2019 US catalog p.";
        text += page.to_string() + ") but this generator does not make it";
        refuse("not_modelled", text);
    }
}
fn found_alt(code) {                    // [base, alteration]; refuses every other code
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
    refuse_near(code);
    refuse_not_made(code);
    refuse("invalid", "`" + code + "` is not an ordering code of these MISUMI 8-45 extruded brackets");
}
fn resolve(fields) {
    let code = fields.stem.to_string().to_upper();
    if fields.tail != () { code += "-" + fields.tail.to_string().to_upper(); }
    if fields.joined != () { code += fields.joined.to_string().to_upper(); }
    let found = found_alt(code);
    let base = found[0];
    let alt = found[1];
    let desc = "MISUMI " + code + " extruded bracket, 2019 US catalog p.";
    desc += table("types", base, "page").to_string() + ".";
    if alt != "" { desc += " " + table("alterations", alt, "what").to_string() + "."; }
    desc += " Walls, webs and rounds that are not printed are scaled from the figure.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let shown = alt;
    if shown == "" { shown = "NONE"; }
    let params = #{ part_type: base, alt_code: shown };
    let props = #{ part_number: code, material: table("types", base, "material"), surface: table("types", base, "surface"), description: desc };
    #{ configuration: base, parameters: params, properties: props }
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
