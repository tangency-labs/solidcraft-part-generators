// FUNT, FUNTC and FUNTS fine U nuts: MISUMI 2019 US catalog p.1061, one row per thread size M.
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn listed(items, wanted) {
    for item in items.to_string().split("|") {
        if item != "" && item == wanted { return true; }
    }
    false
}
fn is_size(text) { listed(table("lists", "sizes", "items"), text) }
fn whole(text) {                        // a number without a leading zero
    if text == "" || text.starts_with("0") { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn without_zeros(text) {
    let rest = text;
    for i in 0..text.len() {
        if rest.starts_with("0") { rest = rest.sub_string(1); }
    }
    rest
}
// The code a slightly different spelling stands for, or "". The checker has the same rules (src/catalogue.py).
fn near(kind, tail) {
    let typ = kind;
    let rest = tail;
    if kind == "FUNT" {
        for letter in ["C", "S"] {      // FUNT-C-10 reads as FUNT with the size "C-10": the letter belongs to the type
            if tail.starts_with(letter + "-") { typ = kind + letter; rest = tail.sub_string(2); }
        }
    }
    if rest.starts_with("M") { rest = rest.sub_string(1); }
    rest = without_zeros(rest);
    let parts = rest.split("X");
    if parts.len() > 2 || !is_size(parts[0]) { return ""; }
    if parts.len() == 2 && !listed(table("sizes", parts[0], "pitches"), parts[1]) { return ""; }
    typ + parts[0]
}
fn not_listed(number, size) {
    let text = number + ": M" + size;
    text += " is not listed (2019 US catalog p.1061); listed: ";
    text + spelled(table("lists", "sizes", "items"))
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string().to_upper();
    let number = typ + size;
    if !is_size(size) {
        let meant = near(typ, size);
        if meant != "" { refuse("invalid", number + ": did you mean " + meant + "?"); }
        if whole(size) { refuse("invalid", not_listed(number, size)); }
        refuse("invalid", "`" + number + "` is not a MISUMI FUNT, FUNTC and FUNTS fine U nuts ordering code");
    }
    let screw = table("sizes", size, "thread").to_string();
    let desc = "MISUMI " + number + " fine U nut " + screw;
    desc += ", 2019 US catalog p." + table("types", typ, "page").to_string();
    desc += ". Seat face at the start, friction ring at the far end. The thread is a plain hole at the nominal size; D, D1 and d are drawn at the nominal values, the upper ends of their printed limits.";
    desc += " The clamp's outside and opening, its side's chamfer and the friction ring are drawn without sizes on the page (appearance, approximate).";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, size_code: size };
    let props = #{ part_number: number, material: table("types", typ, "material"), hardness: table("types", typ, "hardness"), friction_ring_material: table("types", typ, "ring_material"), thread_size: screw + ", JIS 6H (class 2)", h_tolerance: table("sizes", size, "h_tolerance"), description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
