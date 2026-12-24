// MISUMI return guides: 2019 US catalog p.1522. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.1522)" }
fn is_digit(c) { c != "" && "0123456789".contains(c) }
fn chars(text) {
    let all = [];
    for c in text.split("") { if c != "" { all.push(c); } }
    all
}
fn all_digits(all, from, to) {
    if to <= from { return false; }
    for i in from..to { if !is_digit(all[i]) { return false; } }
    true
}
// One to four digits without a leading zero.
fn whole_like(text) {
    let all = chars(text);
    let count = all.len();
    if count < 1 || count > 4 { return false; }
    if all[0] == "0" { return false; }
    all_digits(all, 0, count)
}
fn parts_of(items) {
    let all = [];
    if items == () { return all; }
    for item in items.to_string().split("|") { if item != "" { all.push(item); } }
    all
}
fn joined(items) {
    let text = "";
    for item in items {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn check_shape(rest, number) {
    let allowed = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ._/-";
    let all = chars(rest);
    let good = all.len() >= 1 && all.len() <= 40;
    for c in all { if !allowed.contains(c) { good = false; } }
    if !good { refuse("invalid", "`" + number + "` is not a MISUMI return guide ordering code"); }
}
fn describe(size) {
    let desc = "MISUMI RNG" + size + " return guide for double speed chain extrusions, two threads ";
    desc += table("threads", size, "thread") + ", 2019 US catalog p.1522.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.code.to_string().to_upper();
    let number = typ + rest;
    check_shape(rest, number);
    let parts = rest.split("-");
    let size = parts[0];
    let written = whole_like(size);
    if parts.len() > 2 { written = false; }
    if parts.len() == 2 { if parts[1] != "SET" { written = false; } }
    if !written { refuse("invalid", "`" + number + "` is not a MISUMI return guide ordering code; write RNG<No.>, such as RNG3"); }
    let listed = parts_of(table("lists", "sizes", "items"));
    if !listed.contains(size) {
        let text = number + ": No. " + size;
        text += " is not listed; listed: " + joined(listed);
        refuse("invalid", text + " " + page());
    }
    if parts.len() == 2 {
        let text = number + ": the bracket set is not modeled; the guide alone is RNG";
        refuse("not_modelled", text + size + " " + page());
    }
    let props = #{ part_number: number, material: "ultra high molecular weight polyethylene", description: describe(size) };
    #{ configuration: size, parameters: #{ part_type: typ, size_code: size }, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, code: parameters.size_code.to_string() }
}
