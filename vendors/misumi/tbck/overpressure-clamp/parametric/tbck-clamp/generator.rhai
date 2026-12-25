// MISUMI belt fittings, overpressure prevention type: 2019 US catalog p.1448. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.1448)" }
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
    if !good { refuse("invalid", "`" + number + "` is not a MISUMI overpressure prevention belt fitting ordering code"); }
}
// Belt type and belt width: one to four letters or digits, then three digits; () when it is not written like that.
fn split_size(size) {
    let all = chars(size);
    let count = all.len();
    if count < 4 || count > 7 { return (); }
    if !all_digits(all, count - 3, count) { return (); }
    let belt = size.sub_string(0, count - 3);
    for c in chars(belt) { if !"ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789".contains(c) { return (); } }
    #{ belt: belt, width: size.sub_string(count - 3) }
}
fn not_offered(number, what, items) {
    let text = number + ": " + what;
    text += "; offered: " + joined(items);
    refuse("invalid", text + " " + page());
}
fn describe(number, size) {
    let desc = "MISUMI " + number + " timing belt fitting, overpressure prevention type, 2019 US catalog p.1448.";
    desc += " Rack and support plate, " + table("screws", size, "holes").to_string() + " holes each.";
    desc += " The teeth are not modeled: a smooth strip lies at the tooth tips.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let size = fields.code.to_string().to_upper();
    if size.starts_with("-") { size = size.sub_string(1); }
    let number = typ + "-" + size;
    check_shape(size, number);
    let got = split_size(size);
    if got == () {
        let text = "`" + number + "` is not a MISUMI overpressure prevention belt fitting ordering code; ";
        refuse("invalid", text + "write TBCK-<belt type><belt nominal width>, such as TBCK-XL025");
    }
    let belts = parts_of(table("lists", "belts", "items"));
    if !belts.contains(got.belt) { not_offered(number, "belt type " + got.belt + " is not offered", belts); }
    let reason = table("withheld", size, "reason");
    if reason != () { refuse("not_modelled", number + ": " + reason + " " + page()); }
    let widths = parts_of(table("belts", got.belt, "widths"));
    if !widths.contains(got.width) { not_offered(number, "belt width " + got.width + " is not offered for " + got.belt, widths); }
    let props = #{ part_number: number, material: "aluminum A6N01-T5, clear anodize", belt_type: got.belt, description: describe(number, size) };
    props.included_screws = table("screws", size, "screw").to_string() + ", not modeled";
    #{ configuration: size, parameters: #{ part_type: typ, size_code: size }, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, code: "-" + parameters.size_code }
}
