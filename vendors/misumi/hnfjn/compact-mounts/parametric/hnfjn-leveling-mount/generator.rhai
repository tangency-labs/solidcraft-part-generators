// MISUMI compact mounts: MISUMI 2019 US catalog pp.2930-2931. The checker gives the same words (src/catalogue.py).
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
fn digits(text, most) {
    if text == "" || text.len() > most { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn letters(text) {
    if text.len() < 2 || text.len() > 4 { return false; }
    for c in text.split("") { if c != "" && !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(c)) { return false; } }
    true
}
fn split_dash(rest) {                   // D, M, A as far as they are written, or [] when the text is not of that form
    let parts = [];
    for piece in rest.split("-") { parts.push(piece); }
    let count = parts.len();
    if count > 3 { return []; }
    let most = [3, 3, 4];
    for i in 0..count {
        if !digits(parts[i], most[i]) { return []; }
    }
    parts
}
fn with_m(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += "M" + item;
    }
    text
}
fn example(typ, key) {
    let first = table("mounts", key, "A").to_string().split("|")[0];
    let text = typ + key;
    text + "-" + first
}
fn size_problem(typ, parts, name) {     // D or M not as printed, or M and A missing; "" otherwise
    let d = parts[0];
    if !listed(table("lists", "sizes", "items"), d) {
        let text = name + ": D " + d;
        text += " is not listed for " + typ;
        text += " (2019 US catalog p.2930); listed: ";
        return text + spelled(table("lists", "sizes", "items"));
    }
    let threads = table("lists", d, "items").to_string();
    let key = d + "-";
    key += threads.split("|")[0];
    if parts.len() == 1 { return missing_thread(typ, d, threads, key, name); }
    if listed(threads, parts[1]) { return ""; }
    other_thread(typ, parts, threads, key, name)
}
fn missing_thread(typ, d, threads, key, name) {
    let text = name + ": M and A are missing; printed for " + typ;
    text += d + ": M ";
    text += spelled(threads);
    text += ", such as " + example(typ, key);
    text + " (2019 US catalog p.2930)"
}
fn other_thread(typ, parts, threads, key, name) {
    let text = name + ": M" + parts[1];
    text += " is not listed for " + typ;
    text += parts[0] + " (2019 US catalog p.2930); printed: ";
    text += with_m(threads);
    if threads.contains("|") || parts.len() < 3 { return text; }
    if !listed(table("mounts", key, "A"), parts[2]) { return text; }
    text += "; did you mean " + typ + key;
    text + "-" + parts[2] + "?"
}
fn length_problem(typ, parts, name) {
    let key = parts[0] + "-";
    key += parts[1];
    let printed = table("mounts", key, "A").to_string();
    if parts.len() == 2 {
        let text = name + ": A is missing (2019 US catalog p.2930); listed: ";
        text += spelled(printed);
        return text + ", such as " + example(typ, key);
    }
    if listed(printed, parts[2]) { return ""; }
    let text = name + ": A " + parts[2];
    text += " is not listed for " + typ + key;
    text += " (2019 US catalog p.2930); listed: " + spelled(printed);
    text + near_thread(typ, parts)
}
fn near_thread(typ, parts) {            // the other M of the same D that has this A
    for mm in table("lists", parts[0], "items").to_string().split("|") {
        if mm == parts[1] { continue; }
        let key = parts[0] + "-";
        key += mm;
        if !listed(table("mounts", key, "A"), parts[2]) { continue; }
        let code = typ + key;
        return "; did you mean " + code + "-" + parts[2] + "?";
    }
    ""
}
fn malformed(typ, name) {
    let text = "`" + name + "` is not a MISUMI " + typ;
    text += " ordering code, written like " + typ;
    text + "28-8-50 (2019 US catalog p.2930)"
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.rest.to_string().to_upper();
    let name = typ + rest;
    let parts = split_dash(rest);
    if parts.len() == 0 { refuse("invalid", malformed(typ, name)); }
    let wrong = size_problem(typ, parts, name);
    if wrong != "" { refuse("invalid", wrong); }
    wrong = length_problem(typ, parts, name);
    if wrong != "" { refuse("invalid", wrong); }
    answer(typ, parts, name)
}
fn answer(typ, parts, name) {
    let key = parts[0] + "-";
    key += parts[1];
    let length = 1.0 * parse_int(parts[2]);
    let params = #{ part_type: typ, size_code: key, a_code: parts[2], stud_a: length };
    #{ configuration: typ + key, parameters: params, properties: props(typ, key, name) }
}
fn mass_of(typ, key) {
    if typ == "HNFJR" { return table("mounts", key, "mass_r").to_string() + " g (printed)"; }
    table("mounts", key, "mass_n").to_string() + " g (printed)"
}
fn words(typ, name) {
    let text = "MISUMI " + name + " " + table("types", typ, "name").to_string();
    text += ", 2019 US catalog p.2930. Drawn upright. D, H, A, M, l1, l2 and B are printed values; the pad outline, the joint and the place of the loose nut are appearance, approximate. The thread is cosmetic.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn props(typ, key, name) {
    let out = #{ part_number: name, material: table("types", typ, "material"), surface: table("types", typ, "surface") };
    out.thread_callout = "M" + table("mounts", key, "M").to_string() + " x " + table("mounts", key, "pitch").to_string();
    out.extrusion = table("mounts", key, "extrusion");
    out.allowable_load = table("mounts", key, "load_kn").to_string() + " kN (printed)";
    out.mass = mass_of(typ, key);
    out.description = words(typ, name);
    out
}
fn fields(configuration, parameters) {
    let rest = parameters.size_code + "-";
    rest += parameters.a_code;
    #{ part_type: parameters.part_type, rest: rest }
}
