// MISUMI electroconductive rubber feet: 2019 US catalog p.1537. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.1537)" }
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
    if !good { refuse("invalid", "`" + number + "` is not a MISUMI electroconductive rubber foot ordering code"); }
}
fn numbers(typ) { parts_of(table("types", typ, "numbers")) }
fn refuse_unread(typ, number) {
    let text = "`" + number + "` is not a MISUMI electroconductive rubber foot ordering code; write ";
    text += typ + "<No.>, such as ";
    refuse("invalid", text + typ + "3225");
}
fn refuse_number(typ, size) {
    let text = typ + size + ": No. ";
    text += size + " is not listed for " + typ;
    text += "; listed: " + joined(numbers(typ));
    text += " " + page();
    let other = "ECRK";
    if typ == "ECRK" { other = "ECRKC"; }
    if numbers(other).contains(size) { text += "; " + other + size + " is listed"; }
    refuse("invalid", text);
}
fn describe(typ, number) {
    let desc = "MISUMI " + number + " electroconductive rubber foot ";
    desc += table("types", typ, "meaning") + ", 2019 US catalog p.1537, allowable load ";
    desc += table("shapes", number, "load").to_string() + " N.";
    desc += " The rounded edge and the metal insert have no printed size and are left out.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let size = fields.code.to_string().to_upper();
    let number = typ + size;
    check_shape(size, number);
    if !whole_like(size) { refuse_unread(typ, number); }
    if !numbers(typ).contains(size) { refuse_number(typ, size); }
    if table("shapes", number, "shape") != "cone" {
        refuse("not_modelled", number + ": not modeled, its domed outside is drawn without a size " + page());
    }
    let props = #{ part_number: number, material: "conductive NBR; " + table("types", typ, "insert"), description: describe(typ, number) };
    #{ configuration: number, parameters: #{ part_type: typ, size_code: size }, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, code: parameters.size_code.to_string() }
}
