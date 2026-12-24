// MISUMI belt fittings, hole position configurable type: 2019 US catalog p.1449. The checker gives the same words (src/catalogue.py).
fn page() { "(2019 US catalog p.1449)" }
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl + "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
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
    if !good { refuse("invalid", "`" + number + "` is not a MISUMI hole position configurable belt fitting ordering code"); }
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
// One digit from 1 to 9 in front of or behind a letter: 4H, M4.
fn one_digit(c) { is_digit(c) && c != "0" }
fn number_after(text, letters, most) {
    if !text.starts_with(letters) { return (); }
    let rest = text.sub_string(letters.len());
    if !whole_like(rest) || rest.len() > most { return (); }
    rest
}
// P: one or two digits, and a decimal place when there is one.
fn across_like(text) {
    let parts = text.split(".");
    if parts.len() > 2 { return false; }
    if !whole_like(parts[0]) || parts[0].len() > 2 { return false; }
    if parts.len() == 1 { return true; }
    parts[1].len() == 1 && is_digit(parts[1])
}
fn cuts_like(parts) {
    if parts.len() > 7 { return false; }
    for i in 5..parts.len() {
        if number_after(parts[i], "AC", 3) == () && number_after(parts[i], "BC", 3) == () { return false; }
    }
    true
}
// The parts of a code that is written as the catalog prints it, or ().
fn read_code(text) {
    let parts = text.split("-");
    if parts.len() < 5 { return (); }
    let size = split_size(parts[0]);
    let holes = chars(parts[1]);
    let spec = chars(parts[2]);
    if size == () || holes.len() != 2 || spec.len() != 2 { return (); }
    if !one_digit(holes[0]) || holes[1] != "H" { return (); }
    if !"NM".contains(spec[0]) || !one_digit(spec[1]) { return (); }
    let long = number_after(parts[3], "L", 3);
    if long == () || !parts[4].starts_with("P") || !cuts_like(parts) { return (); }
    let across = parts[4].sub_string(1);
    if !across_like(across) { return (); }
    #{ size: parts[0], belt: size.belt, width: size.width, holes: parts[1], columns: parse_int(holes[0]) / 2, kind: spec[0], screw: spec[1],
       long: long, across: across, cut: parts.len() > 5 }
}
fn stop(number, text) { refuse("invalid", number + ": " + text + " " + page()); }
fn not_offered(number, what, items) { stop(number, what + "; offered: " + joined(items)); }
fn screws_of(size) {
    let all = [];
    for s in table("ranges", size, "screws").to_string().split("/") { if s != "" { all.push(s); } }
    all
}
fn check_listed(number, got) {
    let belts = parts_of(table("lists", "belts", "items"));
    if !belts.contains(got.belt) { not_offered(number, "belt type " + got.belt + " is not offered", belts); }
    let reason = table("withheld", got.size, "reason");
    if reason != () { refuse("not_modelled", number + ": " + reason + " " + page()); }
    let widths = parts_of(table("belts", got.belt, "widths"));
    if !widths.contains(got.width) { not_offered(number, "belt width " + got.width + " is not offered for " + got.belt, widths); }
    let counts = parts_of(table("lists", "holes", "items"));
    if !counts.contains(got.holes) { not_offered(number, got.holes + " is not offered", counts); }
    let screws = screws_of(got.size);
    if !screws.contains(got.screw) { not_offered(number, "screw size " + got.screw + " is not offered for " + got.size, screws); }
    if got.cut { refuse("not_modelled", number + ": the cuts AC and BC are not modeled " + page()); }
}
fn plain(value) {
    let text = value.to_string();
    if text.ends_with(".0") { text = text.sub_string(0, text.len() - 2); }
    text
}
fn between(size, letter) { plain(tnum("ranges", size, letter + "_min")) + "-" + plain(tnum("ranges", size, letter + "_max")) + " mm" }
fn check_ranges(number, got) {
    let long = parse_float(got.long);
    let across = parse_float(got.across);
    let size = got.size;
    if long < tnum("ranges", size, "L_min") || long > tnum("ranges", size, "L_max") { stop(number, "L " + got.long + " is outside " + between(size, "L")); }
    let parts = got.across.split(".");
    if parts.len() == 2 {
        if parts[1] != "5" { stop(number, "P " + got.across + " is not offered; P goes in steps of 0.5 mm, a whole number without a decimal"); }
    }
    if across < tnum("ranges", size, "P_min") || across > tnum("ranges", size, "P_max") { stop(number, "P " + got.across + " is outside " + between(size, "P")); }
    if got.columns == 4 && parse_int(got.long) % 3 != 0 { stop(number, "with 8H L must be a multiple of 3 mm"); }
}
// The machining limits; `hole` is M or d.
fn check_walls(number, got, hole) {
    let long = parse_float(got.long);
    let across = parse_float(got.across);
    let high = tnum("ranges", got.size, "A");
    let wide = tnum("ranges", got.size, "B");
    let belt = tnum("ranges", got.size, "W");
    let own = plain(hole);
    if high < long + hole + 6.0 {
        let text = "L " + got.long + " is too long; A " + plain(high);
        stop(number, text + " must be at least L + " + own + " + 6 mm");
    }
    if long < (hole + 3.0) * (got.columns - 1).to_float() {
        stop(number, "L " + got.long + " is too short; hole to hole must be at least " + plain(hole + 3.0) + " mm");
    }
    if wide < across + hole + 4.0 {
        let text = "P " + got.across + " is too wide; B " + plain(wide);
        stop(number, text + " must be at least P + " + own + " + 4 mm");
    }
    if across + 0.000001 < belt + hole + 1.0 {
        let text = "P " + got.across + " is too narrow; it must be at least W " + plain(belt);
        stop(number, text + " + " + own + " + 1 mm");
    }
}
fn describe(number, got) {
    let desc = "MISUMI " + number + " timing belt fitting (rack only), 2019 US catalog p.1449.";
    desc += " The teeth are not modeled: a smooth strip lies at the tooth tips.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.code.to_string().to_upper();
    if rest.starts_with("-") { rest = rest.sub_string(1); }
    let number = typ + "-" + rest;
    check_shape(rest, number);
    let got = read_code(rest);
    if got == () {
        let text = "`" + number + "` is not a MISUMI hole position configurable belt fitting ordering code; ";
        text += "write TBCF-<belt type><belt nominal width>-<holes>-<N or M><screw>-L<L>-P<P>, ";
        refuse("invalid", text + "such as TBCF-S5M250-4H-M4-L48-P31.5");
    }
    check_listed(number, got);
    check_ranges(number, got);
    let drill = tnum("screws", "S" + got.screw, "d");
    let hole = drill;
    let tapped = 0;
    if got.kind == "M" { hole = parse_float(got.screw); tapped = 1; }
    check_walls(number, got, hole);
    if tapped == 1 { drill = tnum("screws", "S" + got.screw, "pilot"); }
    let values = #{ part_type: typ, rest_code: rest, hole_l: parse_float(got.long), hole_p: parse_float(got.across), columns: got.columns,
                    tapped: tapped, screw_m: parse_float(got.screw), hole_d: drill };
    let props = #{ part_number: number, material: "aluminum A6N01-T5, clear anodize", belt_type: got.belt, description: describe(number, got) };
    #{ configuration: got.size, parameters: values, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, code: "-" + parameters.rest_code }
}
