// Bearings with housings, thrust types: MISUMI 2019 US catalog p.970.
fn cited() { " (2019 US catalog p.970)" }
fn all_types() { ["BGCSB", "BGCS", "SBGCS", "BGCTB", "BGCT"] }
fn all_sizes() { table("types", "BGCSB", "sizes").to_string().split("|") }
fn digits(text) {                       // digits only, at least one
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn listed(cell, value) {                // is the value one of the cell's `a|b|c`
    for item in cell.to_string().split("|") { if item == value { return true; } }
    false
}
fn words(items, last) {                 // [a, b, c] as "a, b or c"
    let count = items.len();
    let text = "";
    for i in 0..count {
        if i > 0 && i == count - 1 { text += last; } else if i > 0 { text += ", "; }
        text += items[i];
    }
    text
}
fn sold(typ, key) { listed(table("types", typ, "sizes"), key) }
fn offered(typ, key, seal) {            // the types of the same shape that the page does offer at this size
    let out = [];
    for t in all_types() {
        if table("types", t, "shape") == table("types", typ, "shape") && sold(t, key) { out.push(t + key + seal); }
    }
    words(out, " or ")
}
fn form(typ, name) { name + ": expected a code like " + typ + "12: the type, then the shaft bore d in mm" + cited() }
fn zeros(typ, head, name) {             // written with a leading zero
    let cut = 0;
    while cut < head.len() && head.sub_string(cut, 1) == "0" { cut += 1; }
    let short = head.sub_string(cut);
    if short != "" && listed(table("types", "BGCSB", "sizes"), short) && sold(typ, short) { return name + ": did you mean " + typ + short + "?"; }
    form(typ, name)
}
fn bad_size(typ, head) {                // no such d, or a dash in the Available Types table
    let name = typ + head;
    if !listed(table("types", "BGCSB", "sizes"), head) { return name + ": d must be one of " + words(all_sizes(), " or ") + " mm" + cited(); }
    if !sold(typ, head) {
        let text = name + ": the Available Types table has a dash for " + typ + " at d " + head;
        return text + "; did you mean " + offered(typ, head, "") + "?" + cited();
    }
    ""
}
fn problem(typ, rest) {                 // why <typ><rest> is not a code of the page; "" when it is one
    let name = typ + rest;
    let parts = rest.split("-");
    let head = parts[0];
    if !digits(head) || head.len() > 2 { return form(typ, name); }
    if head.starts_with("0") { return zeros(typ, head, name); }
    let why = bad_size(typ, head);
    if why != "" { return why; }
    if parts.len() > 1 { return name + ": the page prints no alteration for the thrust types; did you mean " + typ + head + "?" + cited(); }
    ""
}
fn describe(typ, key, pilot) {
    let row = table("sizes", key);
    let text = "MISUMI " + typ + key + " thrust bearing with housing, 2019 US catalog p.970: d " + key + ", D " + row.D.to_string();
    text += ", B " + row.B.to_string() + ", H " + row.H.to_string() + ", W " + row.W.to_string() + ", T " + row.T.to_string() + " mm";
    if pilot == 1 { text += ", pilot D3 " + row.D3.to_string() + " x 2 mm"; }
    text += "; " + row.bearing.to_string() + " bearing, drawn as a plain body (appearance, approximate). Two M5 set screw holes; the set screws are";
    text += " not modeled. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    text
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let rest = fields.joined.to_string().to_upper();
    let why = problem(typ, rest);
    if why != "" { refuse("invalid", why); }
    let kind = table("types", typ);
    let pilot = 0;
    if kind.shape == "pilot" { pilot = 1; }
    let params = #{ part_type: typ, size: rest, pilot: pilot };
    let desc = describe(typ, rest, pilot);
    let props = #{ part_number: typ + rest, material: kind.housing_material, surface: kind.surface, screw_material: kind.screw_material, description: desc };
    #{ configuration: "d" + rest, parameters: params, properties: props }
}
fn fields(configuration, parameters) { #{ part_type: parameters.part_type, joined: parameters.size.to_string() } }
