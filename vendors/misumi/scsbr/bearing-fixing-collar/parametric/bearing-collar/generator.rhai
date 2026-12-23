// MISUMI bearing fixing collars, set screw type: MISUMI 2019 US catalog p.344. One row per printed D, Ds and shoulder form.
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn listed(name, item) {
    for other in cell("lists", name, "items").split("|") { if other == item { return true; } }
    false
}
fn offered(d, ds) {
    let text = "";
    let key = d + "-" + ds;
    for typ in cell("lists", "types", "items").split("|") {
        if cell("sizes", key, typ) != "yes" { continue; }
        if text != "" { text += ", "; }
        text += typ + d;
        text += "-" + ds;
    }
    text
}
// The reason the size is a dash for this type.
fn dash(typ, d, ds) {
    let key = d + "-" + ds;
    if cell("types", typ, "shoulder") == "short" && table("sizes", key, "B") == () {
        let text = "D " + d;
        return text + " is printed in ( ), not available for the short shoulder types";
    }
    if cell("types", typ, "material").starts_with("2000") && cell("sizes", key, "star") == "yes" {
        let text = "Ds " + ds;
        return text + " is marked *, not available for SCSRAW or SCSSAW";
    }
    let text = typ + " is not offered for D " + d;
    text += " Ds " + ds;
    text + ", the table prints a dash"
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, d, ds, lock) {
    let page = "(2019 US catalog p.344)";
    let name = typ + d + "-" + ds;
    if lock != "" { name += "-" + lock; }
    if !listed("d", d) {
        let text = name + ": D " + d + " mm is not listed ";
        text += page + "; listed: ";
        return text + spelled(cell("lists", "d", "items"));
    }
    if !listed("ds" + d, ds) {
        let text = name + ": Ds " + ds + " mm is not listed for D ";
        text += d + " " + page;
        return text + "; listed: " + spelled(cell("lists", "ds" + d, "items"));
    }
    let key = d + "-" + ds;
    if cell("sizes", key, typ) != "yes" {
        let text = name + ": " + dash(typ, d, ds);
        text += " " + page;
        return text + "; offered for this size: " + offered(d, ds);
    }
    if lock != "" && cell("types", typ, "thread_lock") != "yes" {
        let text = name + ": the thread lock alteration YC is not offered for SCSRAW or SCSSAW ";
        text += page + "; order " + typ;
        return text + d + "-" + ds;
    }
    ""
}
fn short_number(text) { digits(text) && text.len() <= 2 }
fn is_code(typ, rest) {                 // rest: <D>-<Ds>[-YC], exactly as printed
    let parts = rest.split("-");
    if parts.len() < 2 || parts.len() > 3 { return false; }
    if !short_number(parts[0]) || !short_number(parts[1]) { return false; }
    let lock = "";
    if parts.len() == 3 { lock = parts[2]; }
    if lock != "" && lock != "YC" { return false; }
    problem(typ, parts[0], parts[1], lock) == ""
}
fn missing_ds(typ, d) {                 // only D is written: names the codes it can be
    let text = "";
    for ds in cell("lists", "ds" + d, "items").split("|") {
        if problem(typ, d, ds, "") != "" { continue; }
        if text != "" { text += ", "; }
        text += typ + d;
        text += "-" + ds;
    }
    if text != "" { refuse("invalid", typ + d + ": Ds is missing; offered: " + text); }
}
fn suggest(typ, rest) {                 // a hyphen is missing: names the real code; always refuses
    if listed("d", rest) { missing_ds(typ, rest); }
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI bearing fixing collar ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    if fields.joined != () { suggest(typ, fields.joined.to_string().to_upper()); }
    let d = fields.size_code.to_string();
    let ds = fields.ds_code.to_string();
    let lock = "";
    if fields.lock != () { lock = fields.lock.to_string().to_upper(); }
    if !digits(d) || !digits(ds) || (lock != "" && lock != "YC") {
        let rest = d + "-" + ds;
        if lock != "" { rest += "-" + lock; }
        suggest(typ, rest.to_upper());
    }
    let wrong = problem(typ, d, ds, lock);
    if wrong != "" { refuse("invalid", wrong); }
    built(typ, d, ds, lock)
}
fn built(typ, d, ds, lock) {
    let number = typ + d + "-" + ds;
    let form = "S";
    if cell("types", typ, "shoulder") == "long" { form = "L"; }
    let desc = "MISUMI " + number + " bearing fixing collar with shoulder, set screw type, 2019 US catalog p.344";
    desc += ". The bore is the middle of D +0.01 to +0.05; threads are cosmetic on a tap drill bore; the set screws are not included.";
    if lock != "" {
        number += "-" + lock;
        desc += " YC: the set screws come with a thread locking coating.";
    }
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let config = d + "-" + ds;
    let params = #{ part_type: typ };
    if lock != "" { params = #{ part_type: typ, lock: lock }; }
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), description: desc };
    #{ configuration: config + form, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let parts = configuration.sub_string(0, configuration.len() - 1).split("-");
    let out = #{ part_type: parameters.part_type, size_code: parts[0], ds_code: parts[1] };
    if "lock" in parameters && parameters.lock != "none" { out.lock = parameters.lock; }
    out
}
