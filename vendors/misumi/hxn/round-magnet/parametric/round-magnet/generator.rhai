// MISUMI round magnets (HXNN, HXN, HXNH, HXMS, HXNJ, RHXN), 2019 US catalog p.2474.
// The words and the order of every refusal are the checker's (src/catalogue.py).
fn digits(text) {
    if text == "" || text.len() > 4 { return false; }
    for letter in text.chars() {
        let one = letter.to_string();
        if !"0123456789".contains(one) { return false; }
    }
    true
}
fn split_on(text, mark) {
    let parts = [];
    for part in text.split(mark) { parts.push(part); }
    parts
}
fn number(text) {
    let parts = split_on(text, ".");
    if parts.len() == 1 { return digits(parts[0]); }
    parts.len() == 2 && digits(parts[0]) && digits(parts[1])
}
fn whole_of(text) {
    let whole = text;
    while whole.len() > 1 && whole.starts_with("0") { whole = whole.sub_string(1); }
    whole
}
fn part_of(text) {
    let part = text;
    while part.ends_with("0") { part = part.sub_string(0, part.len() - 1); }
    part
}
fn plain(text) {
    let parts = split_on(text, ".");
    let whole = whole_of(parts[0]);
    if parts.len() == 1 { return whole; }
    let part = part_of(parts[1]);
    if part == "" { return whole; }
    whole + "." + part
}
fn listed(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn joined(names) {
    let text = names[0];
    for i in 1..names.len() {
        if i == names.len() - 1 { text += " or "; } else { text += ", "; }
        text += names[i];
    }
    text
}
fn refusal(message) { #{ message: message, unknown: false } }
fn unknown(message) { #{ message: message, unknown: true } }
fn page() { " (2019 US catalog p.2474)" }
fn bad_d(typ, rest) {
    let message = typ + rest + ": " + typ + " is offered with D " + listed(table("types", typ, "D_list"));
    refusal(message + page())
}
// HXNJ has one L for each D and is ordered without it.
fn short_form(parts) {
    if parts.len() > 2 { return false; }
    let last = parts.len() - 1;
    if !number(parts[0]) { return false; }
    number(parts[last])
}
fn epoxy(typ, rest) {
    let parts = split_on(rest, "-");
    if !short_form(parts) {
        let usage = typ + " is ordered as " + typ + "<D>";
        return unknown(usage + page());
    }
    let dia = plain(parts[0]);
    let only = table("lengths", typ + "-" + dia, "L_list");
    if only == () { return bad_d(typ, rest); }
    let long = only.to_string();
    if parts.len() == 2 && plain(parts[1]) != long { return wrong_length(typ, rest, dia, long); }
    if rest != dia { return written_without(typ, rest, dia); }
    ()
}
fn wrong_length(typ, rest, dia, long) {
    let message = typ + rest + ": " + typ + " with D " + dia + " comes only with L " + long;
    message += " and is ordered as " + typ + dia;
    refusal(message + page())
}
fn written_without(typ, rest, dia) {
    let message = typ + rest + ": the catalog writes this code without L and leading zeros";
    refusal(message + "; did you mean " + typ + dia + "?")
}
fn pair(typ, rest) {
    let parts = split_on(rest, "-");
    if parts.len() != 2 || !number(parts[0]) || !number(parts[1]) {
        let usage = typ + " is ordered as " + typ + "<D>-<L>";
        return unknown(usage + page());
    }
    let dia = plain(parts[0]);
    let long = plain(parts[1]);
    let lengths = table("lengths", typ + "-" + dia, "L_list");
    if lengths == () { return bad_d(typ, rest); }
    return pair_length(typ, rest, dia, long, lengths.to_string());
}
fn pair_length(typ, rest, dia, long, lengths) {
    let found = false;
    for item in lengths.split("|") {
        if item == long { found = true; }
    }
    let text = typ + rest;
    if !found {
        let message = text + ": " + typ + " with D " + dia + " is offered with L " + listed(lengths);
        return refusal(message + page());
    }
    let key = dia + "-" + long;
    if rest != key {
        let message = text + ": the catalog writes this size " + key;
        return refusal(message + "; did you mean " + typ + key + "?");
    }
    ()
}
// A size starts with a digit. A code template also takes letters in a text field, and can read HXNJ without a size as HXN and "J".
fn plain_text(rest) {
    if rest == "" || !"0123456789".contains(rest.sub_string(0, 1)) { return false; }
    for letter in rest.chars() {
        if !"0123456789.-".contains(letter.to_string()) { return false; }
    }
    rest.len() <= 20
}
// The first rule a whole code breaks; () when the generator makes it.
fn reading(typ, rest) {
    if !plain_text(rest) { return refusal("`" + typ + rest + "` is not a MISUMI round magnet ordering code"); }
    if typ == "HXNJ" { return epoxy(typ, rest); }
    pair(typ, rest)
}
fn suggest(typ, rest) {                    // one hyphen is missing: name the codes it stands for, when any
    let codes = [];
    for i in 1..rest.len() {
        let changed = rest.sub_string(0, i) + "-" + rest.sub_string(i);
        if reading(typ, changed) != () { continue; }
        codes.push(typ + changed);
    }
    if codes.len() == 0 { return false; }
    refuse("invalid", typ + rest + ": did you mean " + joined(codes) + "?");
}
fn size_of(typ, rest) {
    if typ != "HXNJ" { return rest; }
    rest + "-" + table("lengths", typ + "-" + rest, "L_list")
}
fn describe(typ, size) {
    let parts = split_on(size, "-");
    let way = table("types", typ, "magnetized").to_string();
    let desc = "MISUMI " + table("types", typ, "material") + ", diameter " + parts[0] + " mm, length " + parts[1] + " mm";
    desc += ", " + table("types", typ, "surface") + ", heat resistant to " + table("types", typ, "heat_c") + " C";
    desc += ", magnetized " + way + ", N pole side colored " + table("types", typ, "pole_color") + " (not marked in the model)";
    desc += ". 2019 US catalog p.2474. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    desc
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.rest.to_upper();
    let found = reading(typ, rest);
    if found != () {
        if found.unknown { suggest(typ, rest); }
        refuse("invalid", found.message);
    }
    let size = size_of(typ, rest);
    let code = typ + rest;
    let params = #{ part_type: typ, size: rest };
    let props = #{ part_number: code, material: table("types", typ, "material").to_string(), description: describe(typ, size) };
    #{ configuration: size, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.size }
}
