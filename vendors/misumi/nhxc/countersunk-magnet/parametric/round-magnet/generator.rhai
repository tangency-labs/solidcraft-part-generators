// MISUMI countersunk neodymium magnets, round (NHXCC, NHXCCH), 2019 US catalog p.2477.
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
fn written(rest) {
    let parts = split_on(rest, "-");
    parts.len() == 2 && number(parts[0]) && number(parts[1])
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
// The first rule a whole code breaks; () when the generator makes it.
fn reading(typ, rest) {
    let text = typ + rest;
    let page = " (2019 US catalog p.2477)";
    if !written(rest) {
        let usage = typ + " is ordered as " + typ + "<A>-<T>";
        return #{ message: usage + page, unknown: true };
    }
    let parts = split_on(rest, "-");
    let side = plain(parts[0]);
    let key = side + "-" + plain(parts[1]);
    if table("thick", side, "T_list") == () {
        let message = text + ": " + typ + " is offered with A " + listed(table("lists", "A", "items"));
        return #{ message: message + page, unknown: false };
    }
    if table("sizes", key, "screw") == () {
        let message = text + ": A " + side + " is offered with T " + listed(table("thick", side, "T_list"));
        return #{ message: message + page, unknown: false };
    }
    if rest != key {
        let message = text + ": the catalog writes this size " + key;
        return #{ message: message + "; did you mean " + typ + key + "?", unknown: false };
    }
    ()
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
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.rest.to_upper();
    let found = reading(typ, rest);
    if found != () {
        if found.unknown { suggest(typ, rest); }
        refuse("invalid", found.message);
    }
    let code = typ + rest;
    let material = table("types", typ, "material").to_string();
    let heat = table("types", typ, "heat_c").to_string();
    let parts = split_on(rest, "-");
    let desc = "MISUMI " + code + " countersunk magnet, diameter " + parts[0] + " mm, thickness " + parts[1];
    desc += " mm, heat-resistant to " + heat + " C, nickel plated, 2019 US catalog p.2477. The countersunk face is N.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size: rest };
    let props = #{ part_number: code, material: material, description: desc };
    #{ configuration: rest, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.size }
}
