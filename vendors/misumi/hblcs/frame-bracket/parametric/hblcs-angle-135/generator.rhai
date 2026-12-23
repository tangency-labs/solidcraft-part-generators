// MISUMI corner blind brackets and 45 / 135 degree angled brackets, 2019 US catalog p.2702, p.2703 and p.2750. The three designs share this
// reader; the code template picks the design. The checker gives the same words (src/catalogue.py).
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
    return text + "; the page writes one alteration after the part number, from: " + spelled(alts, ", ");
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
fn refuse_near(code) {                  // a short spelling such as HBLBCA or HBL45TS-SET; returns when `code` is none
    for key in table("lists", "near", "items").to_string().split("|") {
        let meant = table("near", key, "meant").to_string();
        if code == key {
            refuse("invalid", code + ": did you mean " + spelled(meant, " or ") + "?");
        }
        let head = key + "-";
        if !code.starts_with(head) { continue; }
        if meant.contains("|") { continue; }
        if table("types", meant, "alts") == () { continue; }
        let alt = code.sub_string(head.len());
        if alt_problem(meant, alt) != "" { continue; }
        let full = meant + "-" + alt;
        refuse("invalid", code + ": did you mean " + full + "?");
    }
}
fn refuse_other(code) {                 // a printed type with a size or an ending that is not printed
    for key in table("lists", "near", "items").to_string().split("|") {
        if !code.starts_with(key) { continue; }
        let text = code + " is not in the tables of these catalog pages; ";
        text += key + " is printed as " + spelled(table("near", key, "meant"), " and ");
        refuse("invalid", text);
    }
}
fn refuse_not_made(code) {
    for key in table("lists", "not_made", "items").to_string().split("|") {
        let head = key + "-";
        if code != key && !code.starts_with(head) { continue; }
        let text = code + ": the corner bracket set " + table("not_made", key, "full");
        text += " (2019 US catalog p." + table("not_made", key, "page").to_string() + ") is not made: ";
        refuse("not_modelled", text + table("not_made", key, "why"));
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
    refuse_other(code);
    refuse_not_made(code);
    refuse("invalid", "`" + code + "` is not an ordering code of these MISUMI corner blind and angled brackets");
}
fn described(code, base, alt) {
    let desc = "MISUMI " + code + ", 2019 US catalog p." + table("types", base, "page").to_string() + ".";
    if alt != "" { desc += " " + table("alterations", alt, "what").to_string() + "."; }
    if base.contains("BLBC") {
        desc += " The set screws are not part of the solid; the recess in the end plate has no printed size and is left out.";
    } else {
        desc += " Walls, webs, the screw boss and the round corner are not printed: scaled from the drawing.";
    }
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let code = fields.stem.to_string().to_upper();
    if fields.tail != () { code += "-" + fields.tail.to_string().to_upper(); }
    if fields.joined != () { code += fields.joined.to_string().to_upper(); }
    let found = found_alt(code);
    let base = found[0];
    let alt = found[1];
    let row = table("types", base, "config").to_string();
    if alt == "C" { row += "-C"; }
    let shown = alt;
    if shown == "" { shown = "NONE"; }
    let params = #{ part_type: base, alt_code: shown };
    let desc = described(code, base, alt);
    let props = #{ part_number: code, material: table("types", base, "material"), surface: table("types", base, "surface"), description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let base = parameters.part_type.to_string();
    let stem = table("types", base, "stem").to_string();
    let rest = base.sub_string(stem.len());
    if parameters.alt_code != "NONE" { rest += "-" + parameters.alt_code; }
    #{ stem: stem, joined: rest }
}
