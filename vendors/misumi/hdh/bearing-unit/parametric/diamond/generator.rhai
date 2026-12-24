// MISUMI HDH and HDHCP diamond flanged cast bearing units: MISUMI 2019 US catalog p.1052, one row per printed type and D.
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn leading(text) {                      // the digits the text starts with
    let found = "";
    for c in text.split("") {
        if c == "" { continue; }
        if !("0123456789".contains(c)) { break; }
        found += c;
    }
    found
}
fn number_like(text) {                  // 22, 022 or 22.5
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) { return false; }
    parts.len() == 1 || digits(parts[1])
}
fn listed(items, wanted) {
    for item in items.to_string().split("|") { if item == wanted { return true; } }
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
fn near(typ, items, value) {            // the listed code or codes next to a size that is not listed
    let low = "";
    let high = "";
    for item in items.to_string().split("|") {
        let size = parse_float(item);
        if size <= value { low = item; }
        if size >= value && high == "" { high = item; }
    }
    if low == "" { return typ + high; }
    if high == "" || high == low { return typ + low; }
    typ + low + " or " + typ + high
}
// Refuses what the catalog does not offer. The checker gives the same words (src/catalogue.py).
fn refuse_size(typ, d) {
    let items = table("types", typ, "d_list");
    if listed(items, d) { return; }
    let page = "(2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    let name = typ + d;
    if number_like(d) {
        let text = name + ": D " + d + " is not a listed size of " + typ;
        text += " " + page + "; listed: " + spelled(items);
        let size = parse_float(d);
        let hint = near(typ, items, size);
        text += "; did you mean " + hint;
        refuse("invalid", text + "?");
    }
    let start = leading(d);
    if listed(items, start) {
        let text = name + ": no alteration or suffix is printed for ";
        text += typ + " " + page;
        refuse("invalid", text + "; did you mean " + typ + start + "?");
    }
    refuse("invalid", "`" + name + "` is not a MISUMI cast bearing unit ordering code");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let d = fields.d_code.to_string().to_upper();
    refuse_size(typ, d);
    let key = typ + d;
    let number = key;
    let jis = table("parts", key, "jis");
    let desc = "MISUMI " + number + " cast bearing unit, 2019 US catalog p." + table("types", typ, "page").to_string();
    if jis != "-" { desc += ", JIS " + jis; }
    desc += ". The cast contour, the bearing sections and the set screw placement are approximate.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, d_code: d, shape_revision: "2" };       // the newest shape (docs/designs.md "Shape revisions")
    let props = #{ part_number: number, jis_number: jis, set_screw: table("parts", key, "m1"), material: "Cast iron housing, 52100 bearing steel, NBR seals", description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, d_code: parameters.d_code }
}
