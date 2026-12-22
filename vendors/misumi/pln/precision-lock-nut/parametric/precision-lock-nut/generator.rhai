// PLN and PLNY precision lock nuts: MISUMI 2019 US catalog p.1062, one row per thread size M.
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
    if kind == "PLN" && tail.starts_with("Y") {     // PLN-Y8 reads as PLN with the size "Y8": the letter belongs to the type
        typ = "PLNY";
        rest = tail.sub_string(1);
        if rest.starts_with("-") { rest = rest.sub_string(1); }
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
    text += " is not listed (2019 US catalog p.1062); listed: ";
    text + spelled(table("lists", "sizes", "items"))
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string().to_upper();
    let number = typ + size;
    if !is_size(size) {
        let meant = near(typ, size);
        if meant != "" {
            let typed = number;
            if typ == "PLN" && size.starts_with("Y") { typed = typ + "-" + size; }
            refuse("invalid", typed + ": did you mean " + meant + "?");
        }
        if whole(size) { refuse("invalid", not_listed(number, size)); }
        refuse("invalid", "`" + number + "` is not a MISUMI PLN and PLNY precision lock nuts ordering code");
    }
    let screws = table("sizes", size, "set_screws").to_string();
    let desc = "MISUMI " + number + " precision lock nut, " + table("types", typ, "grade").to_string();
    desc += ", 2019 US catalog p." + table("types", typ, "page").to_string();
    desc += ". The raised end face (bearing side) is at the start. The thread is a plain bore at the nominal diameter (appearance, approximate).";
    desc += " The slot depth T is counted from the line between the two corners of a slot.";
    if size == "12" { desc += " The slot floors cut 0.11 mm into the raised end face."; }
    if size == "15" { desc += " The slot floors cut 0.09 mm into the raised end face."; }
    desc += " Set-screw holes: " + screws + ", plain, in the middle of the outside wall, measured from the drawing; not a printed dimension.";
    desc += " The angle between them is " + table("sizes", size, "screw_places").to_string();
    desc += ". The set screws and the chamfer on the outer edge of the far end, drawn without a size, are left out.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let perpendicular = table("types", typ, "perpendicularity").to_string() + " mm max";
    let params = #{ part_type: typ, size_code: size };
    let props = #{ part_number: number, material: table("types", typ, "material"), hardness: table("types", typ, "hardness"), surface: table("types", typ, "surface"), thread_size: table("sizes", size, "thread"), end_face_perpendicularity: perpendicular, set_screws: screws, set_screw_torque_max: table("sizes", size, "torque"), description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
