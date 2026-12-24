// MISUMI base plates, 2019 US catalog p.2921. This design: HAJPC 8: one large and four small threads, five holes.
// The seven readers differ in this function only; each takes the codes of its own hole layout.
fn design() { "hajp-foot-caster-8" }

fn listed(items, wanted) {
    for item in items.to_string().split("|") {
        if item != "" && item == wanted { return true; }
    }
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
fn offered(typ, no) { listed(table("types", typ, "sizes"), no) }
fn whole(text) {                        // a number without a leading zero
    if text == "" || text.starts_with("0") { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn joined(text) {                       // without hyphens and without leading zeros
    let rest = "";
    for part in text.split("-") { rest += part; }
    for i in 0..text.len() {
        if rest.starts_with("0") { rest = rest.sub_string(1); }
    }
    rest
}
fn letters(text) {                      // the letters the text starts with
    let head = "";
    for c in text.split("") {
        if c == "" { continue; }
        if !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(c)) { return head; }
        head += c;
    }
    head
}
fn meant_no(text) {                     // 8 is sold for the 8-45 extrusions too; a note on the page writes 5040 for 54040
    if text == "8-45" { return "8"; }
    let no = joined(text);
    if no == "5040" { return "54040"; }
    no
}
// The code a slightly different spelling stands for, or "". The checker has the same rules (src/catalogue.py).
fn near(typ, rest) {
    let head = letters(rest);
    let kind = typ + head;
    if table("types", kind, "family") == () { return ""; }
    let tail = rest;
    if head != "" { tail = rest.sub_string(head.len()); }
    let no = meant_no(tail);
    if offered(kind, no) { return kind + no; }
    ""
}
fn plate_of_unit(typ, rest) {           // HAJPS5 is the plate HAJP5 with its leveling mount, p.2920
    if !rest.starts_with("S") { return ""; }
    let plate = table("units", typ + "S" + joined(rest.sub_string(1)), "plate");
    if plate == () { return ""; }
    plate.to_string()
}
fn unit_text(number, plate) {
    let text = number + ": the complete leveling mount unit of 2019 US catalog p.2920 is not modeled; ";
    text + "its plate alone is " + plate
}
fn not_listed(typ, no) {
    let text = typ + no + ": No. " + no;
    text += " is not listed for " + typ;
    text += " (2019 US catalog p.2921); listed: ";
    text += spelled(table("types", typ, "sizes"));
    let wider = table("types", typ, "wider");
    if wider == () { return text; }
    if offered(wider, no) { text += "; No. " + no + " is " + wider + no; }
    text
}
fn problem(typ, no) {                   // why the page does not offer the code, or ""
    if offered(typ, no) { return ""; }
    let number = typ + no;
    let plate = plate_of_unit(typ, no);
    if plate != "" { return unit_text(number, plate); }
    let meant = near(typ, no);
    if meant == number { return number + ": the type is written without a separator between its letters"; }
    if meant != "" { return number + ": did you mean " + meant + "?"; }
    if whole(no) { return not_listed(typ, no); }
    unread(number)
}
fn unread(number) { "`" + number + "` is not a MISUMI HAJP, HAJPC and HAJPD base plate ordering code" }
fn threads(key) {
    let text = "M" + table("sizes", key, "M1").to_string();
    let second = table("sizes", key, "M2");
    if second != () { text += ", M" + second.to_string(); }
    if table("sizes", key, "family") == "HAJPD" { text += ", M12"; }
    text
}
fn describe(number, key) {
    let text = "MISUMI " + number + " base plate for leveling mounts and casters, 2019 US catalog p.2921.";
    text += " Drawn face at the top (+Z). The threads go through; tap drills and pitch are not printed there.";
    if table("sizes", key, "family") == "HAJPD" {
        text += " The angle of the slanted ends and the distance of the four plain holes from them follow from the printed lengths and may differ by about 1.5 mm.";
    }
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let no = fields.size_code.to_string().to_upper();
    let wrong = problem(typ, no);
    if wrong != "" { refuse("invalid", wrong); }
    let number = typ + no;
    let key = table("types", typ, "family") + "-" + no;
    if table("sizes", key, "design") != design() { refuse("invalid", unread(number)); }
    let params = #{ part_type: typ, size_code: no };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), threads: threads(key), printed_mass: table("sizes", key, "mass").to_string() + " kg", description: describe(number, key) };
    #{ configuration: no, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
