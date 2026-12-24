// MISUMI idler shafts: 2019 US catalog p.1429. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.1429)" }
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
    if !good { refuse("invalid", "`" + number + "` is not a MISUMI idler shaft ordering code"); }
}
// Three digits and a letter: 222S.
fn size_like(text) {
    let all = chars(text);
    if all.len() != 4 { return false; }
    if !all_digits(all, 0, 3) { return false; }
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(all[3])
}
fn describe(size) {
    let desc = "MISUMI WS" + size + " idler shaft, threads " + table("threads", size, "left");
    desc += " and " + table("threads", size, "right") + ", 2019 US catalog p.1429.";
    desc += " The nuts and spring washers that come with it are not modeled.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let size = fields.code.to_string().to_upper();
    let number = typ + size;
    check_shape(size, number);
    if !size_like(size) { refuse("invalid", "`" + number + "` is not a MISUMI idler shaft ordering code; write WS<No.>, such as WS222S"); }
    let listed = parts_of(table("lists", "sizes", "items"));
    if !listed.contains(size) {
        let text = number + ": " + size;
        text += " is not listed; listed: " + joined(listed);
        refuse("invalid", text + " " + page());
    }
    let props = #{ part_number: number, material: "1045 carbon steel or equivalent, black oxide", description: describe(size) };
    #{ configuration: size, parameters: #{ part_type: typ, size_code: size }, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, code: parameters.size_code.to_string() }
}
