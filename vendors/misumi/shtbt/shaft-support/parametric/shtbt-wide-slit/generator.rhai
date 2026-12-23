// MISUMI T-shaped cast shaft supports, 2019 US catalog pp.304 and 305. The three designs share this reader; their tables differ.
// The checker gives the same words (src/catalogue.py).
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn page(typ) { "(2019 US catalog p." + table("types", typ, "page").to_string() + ")" }
fn unknown(code) {
    refuse("invalid", "`" + code + "` is not a MISUMI T-shaped cast shaft supports ordering code");
}
fn means(size, plain) {                 // does this text name the size row in another spelling
    let d = table("sizes", size, "D").to_string();
    if table("design", "form", "value") != "no" {
        return plain == size + table("sizes", size, "H").to_string();
    }
    if plain == d { return true; }
    if !size.starts_with(d) || !plain.starts_with(d) { return false; }
    plain.len() == d.len() + 2
}
fn matching(plain) {
    let found = "";
    for size in table("design", "sizes", "value").to_string().split("|") {
        if !means(size, plain) { continue; }
        if found != "" { found += "|"; }
        found += size;
    }
    found
}
fn near(typ, rest) {                    // the code that was meant, as the end of a refusal
    let plain = "";
    for c in rest.split("") {
        if c != "-" { plain += c; }
    }
    let found = "";
    if plain != rest && listed(table("design", "sizes", "value"), plain) { found = plain; }
    else { found = matching(plain); }
    if found == "" { return ""; }
    let text = "";
    for size in found.split("|") {
        if text != "" { text += " or "; }
        text += typ + size;
    }
    "; order " + text
}
fn not_made(typ, rest) {
    let text = typ + rest + ": " + table("types", typ, "reason").to_string();
    let nearest = table("types", typ, "nearest");
    if nearest != () && nearest != "" { text += "; nearest: " + nearest; }
    refuse("invalid", text + " " + page(typ));
}
fn not_listed(typ, rest) {
    let what = "D";
    if table("design", "form", "value") == "no" { what = "No."; }
    let text = typ + rest + ": " + what + " " + rest;
    text += " is not listed for " + typ + " " + page(typ);
    text += "; listed: " + spelled(table("design", "sizes", "value"));
    refuse("invalid", text + near(typ, rest));
}
fn description(number, typ) {
    let text = "MISUMI " + number + " T-shaped cast shaft support, 2019 US catalog p.";
    text += table("types", typ, "page").to_string() + ". ";
    text += "Threads are cosmetic on bores of tap drill size. The cast lettering, the cast draft and the screws are not modeled.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.rest.to_string().to_upper();
    if rest.starts_with("N") {
        typ += "N";
        rest = rest.sub_string(1);
    }
    if rest == "" || table("types", typ, "made") == () { unknown(typ + rest); }
    if table("types", typ, "made") != "yes" { not_made(typ, rest); }
    if !listed(table("design", "sizes", "value"), rest) { not_listed(typ, rest); }

    let number = typ + rest;
    let params = #{ part_type: typ, size_code: rest };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface") };
    props.accessories = table("types", typ, "accessories") + ", not modeled";
    props.bore_tolerance = table("types", typ, "fit");
    props.description = description(number, typ);
    #{ configuration: rest, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let typ = parameters.part_type.to_string();
    let rest = parameters.size_code.to_string();
    if typ.ends_with("N") {
        typ = typ.sub_string(0, typ.len() - 1);
        rest = "N" + rest;
    }
    #{ part_type: typ, rest: rest }
}
