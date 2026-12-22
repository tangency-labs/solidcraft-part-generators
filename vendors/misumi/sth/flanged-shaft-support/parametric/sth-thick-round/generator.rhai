fn separator(fields) {            // the character written between type and size; the catalog prints none (US pp.294, 296)
    if fields.hyphen == true { return "-"; }
    if fields.underscore == true { return "_"; }
    if fields.slash == true { return "/"; }
    if fields.dot == true { return "."; }
    if fields.space == true { return " "; }
    ""
}
fn digit_at(text) {               // position of the first digit, or the length
    let pos = 0;
    for ch in text.split("") {
        if "0123456789".contains(ch) && ch != "" { return pos; }
        if ch != "" { pos += 1; }
    }
    pos
}
fn is_size(text) {                // digits, then at most one M
    let digits = text;
    if text.ends_with("M") { digits = text.sub_string(0, text.len() - 1); }
    if digits.len() == 0 { return false; }
    for ch in digits.split("") {
        if ch != "" && !("0123456789".contains(ch)) { return false; }
    }
    true
}
fn resolve(fields) {
    let first = fields.part_type;
    let rest = fields.code.to_upper();
    let written = first + separator(fields) + rest;      // as typed
    let joined = first + rest;
    let pos = digit_at(joined);
    let typ = joined.sub_string(0, pos);
    let tail = joined.sub_string(pos);
    let stray = separator(fields) != "";
    if stray && digit_at(rest) != 0 { tail = ""; }       // a separator inside the type
    if !stray && typ.ends_with("-") {                    // the text field took the hyphen: STHRBK-12
        typ = typ.sub_string(0, typ.len() - 1);
        stray = true;
    }
    let ordering = tail.split("-");
    let size = ordering[0];
    if !is_size(size) || typ.contains("-") {
        refuse("invalid", "ordering rule: type followed by catalog size; alterations not modeled");
    }
    let long_sleeve = table("thick_types", typ, "long_sleeve");
    if long_sleeve == () {
        let kind = table("foreign", typ, "kind");
        if kind == "sibling" { refuse("invalid", "`" + written + "` is not a MISUMI US round thick-sleeve shaft supports ordering code"); }
        if kind == "not_modelled" { refuse("not_modelled", "valid type, not modeled"); }
        refuse("invalid", "unknown shaft-support type");
    }
    if ordering.len() > 2 || (ordering.len() == 2 && ordering[1] != "MB") {
        refuse("invalid", "ordering rule: only one MB accessory alteration is available (US p.297)");
    }
    let code = typ + tail;
    let length = table("thick_sizes", size, "length");
    if length == () { refuse("invalid", "size not listed in 2019 US p.296"); }
    let row = size;
    if long_sleeve.to_string() == "true" {
        length = table("thick_sizes", size, "long_length");
        if length == 0 { refuse("invalid", "long sleeve only for starred sizes 12, 16, 20, 25, 30, 35, 40, 50 (US p.296)"); }
        row += "L";
    }
    let available = table("thick_availability", typ, "sizes").to_string().split("|");
    if !available.contains(size) {
        refuse("invalid", "type/size not available in 2019 US p.296 Available Types table; aluminum only starred *2 sizes; long sleeve only *1 sizes");
    }
    if size == "10" || size == "12" || size == "13" {
        refuse("not_modelled", "d1-gap: p.296 prints a blank merged d1 cell for thick sizes 10, 12, and 13; mounting hole geometry cannot be modeled (S296; data/conflicts.csv)");
    }
    if stray { refuse("invalid", written + ": did you mean " + code + "?"); }
    let material = table("thick_types", typ, "material");
    let surface = table("thick_types", typ, "surface");
    let desc = "MISUMI 2019 US p.296; H7 bore. Set-screw taps are nominal M cylinders through the sleeve wall; thread helices not modeled. Not made, endorsed or checked by MISUMI.";
    if typ.ends_with("T") { desc += " Mounting threads are nominal cylinders; helices not modeled (M1, US p.296)."; }
    if ordering.len() == 2 {
        let screw_d = table("thick_sizes", size, "thread_d").to_string();
        let screw_length = "3";
        if size == "20" || size == "25" { screw_length = "4"; }
        if size == "30" || size == "35" { screw_length = "5"; }
        if size == "40" || size == "50" { screw_length = "6"; }
        let count = "2";
        if long_sleeve.to_string() == "true" { count = "4"; }
        let screw_material = "Stainless Steel";
        if surface == "Black oxide" || surface == "Black anodize" {
            screw_material = "4137 Alloy Steel (Black Oxide)";
        }
        desc += " MB accessory: " + count + " M" + screw_d + " x " + screw_length + " mm set screws, ";
        desc += screw_material + "; supplied screws not modeled (US p.297).";
    }
    #{ configuration: row.to_string(), parameters: #{ code: code }, properties: #{ part_number: code, material: material, surface: surface, description: desc } }
}
fn fields(configuration, parameters) {
    let code = parameters.code;
    let pos = digit_at(code);
    #{ part_type: code.sub_string(0, pos), code: code.sub_string(pos) }
}
