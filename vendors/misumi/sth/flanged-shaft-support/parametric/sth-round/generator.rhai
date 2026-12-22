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
fn economy_code(code) {           // E- and C- codes; always refuses
    let message = "not sold on MISUMI US (2019 US catalog)";
    let key = "";
    for part in code.split("-") {
        if key == "" { key = part + "-"; } else { key += part; }
    }
    let standard = table("refused", key, "standard");
    if standard != () { message += "; US standard code: " + standard; }
    refuse("invalid", message);
}
fn resolve(fields) {
    let rest = fields.code.to_upper();
    if fields.economy != () { economy_code("E-" + fields.economy + rest); }
    if fields.c_value != () { economy_code("C-" + fields.c_value + rest); }
    let first = fields.part_type;
    if first == () { first = fields.other_root; }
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
    let long_sleeve = table("types", typ, "long_sleeve");
    if long_sleeve == () {
        let kind = table("foreign", typ, "kind");
        if kind == "sibling" { refuse("invalid", "`" + written + "` is not a MISUMI US round flanged shaft supports ordering code"); }
        if kind == "not_modelled" { refuse("not_modelled", "valid type, not modeled"); }
        refuse("invalid", "unknown shaft-support type");
    }
    if ordering.len() > 2 || (ordering.len() == 2 && ordering[1] != "MB") {
        refuse("invalid", "ordering rule: only one MB accessory alteration is available (US p.295)");
    }
    let code = typ + tail;
    let length = table("sizes", size, "length");
    if length == () { refuse("invalid", "size not listed in 2019 US p.294"); }
    if (typ == "ATHR" || typ == "BTHR") && (size == "8M" || size == "10M") {
        refuse("invalid", "6061 aluminum not available for 8M or 10M (US p.294)");
    }
    let row = size;
    if long_sleeve.to_string() == "true" {
        length = table("sizes", size, "long_length");
        if length == 0 { refuse("invalid", "long sleeve only for starred sizes 12, 16, 20, 25, 30 (US p.294)"); }
        row += "L";
    }
    if typ.ends_with("T") {
        let mounting_d = table("mounting_taps", size, "thread_d");
        if mounting_d == () { refuse("invalid", "tapped mounting holes only for starred sizes 8M, 10M, 12, 15, 16, 20, 25, 30 (US p.294)"); }
        row += "T";
    }
    let available = table("availability", typ, "sizes").to_string().split("|");
    if !available.contains(size) {
        refuse("invalid", "type/size not available in 2019 US p.294 Available Types table");
    }
    if stray { refuse("invalid", written + ": did you mean " + code + "?"); }
    let material = table("types", typ, "material");
    let surface = table("types", typ, "surface");
    let desc = "MISUMI 2019 US p.294; H7 bore. Set-screw taps are nominal M cylinders through the sleeve wall; thread helices not modeled. Not made, endorsed or checked by MISUMI.";
    if typ.ends_with("T") { desc += " Mounting threads are nominal cylinders; helices not modeled (M1, US p.294)."; }
    if ordering.len() == 2 {
        let screw_d = table("accessories", size, "thread_d").to_string();
        let screw_length = table("accessories", size, "length").to_string();
        let count = "2";
        if long_sleeve.to_string() == "true" { count = "4"; }
        let screw_material = "Stainless Steel";
        if surface == "Black oxide" || surface == "Black anodize" {
            screw_material = "4137 Alloy Steel (Black Oxide)";
        }
        desc += " MB accessory: " + count + " M" + screw_d + " x " + screw_length + " mm set screws, ";
        desc += screw_material + "; supplied screws not modeled (US p.295).";
    }
    #{ configuration: row.to_string(), parameters: #{ code: code }, properties: #{ part_number: code, material: material, surface: surface, description: desc } }
}
fn fields(configuration, parameters) {
    let code = parameters.code;
    let pos = digit_at(code);
    #{ part_type: code.sub_string(0, pos), code: code.sub_string(pos) }
}
