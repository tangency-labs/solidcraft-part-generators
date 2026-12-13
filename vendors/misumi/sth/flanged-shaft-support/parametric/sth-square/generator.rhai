fn resolve(fields) {
    let code = fields.code.to_upper();
    if code.starts_with("E-") || code.starts_with("C-") {
        let hint = table("refused", code, "standard");
        let message = "not sold on MISUMI US (2019 US catalogue)";
        if hint != () { message += "; US standard code: " + hint.to_string(); }
        refuse("invalid", message);
    }
    let ordering = code.split("-");
    if ordering.len() > 2 || (ordering.len() == 2 && ordering[1] != "MB") {
        refuse("invalid", "ordering rule: only one MB accessory alteration is available (US p.295)");
    }
    let base_code = ordering[0];
    let pos = 0;
    for ch in base_code.chars() {
        if ch >= '0' && ch <= '9' { break; }
        pos += 1;
    }
    let typ = base_code.sub_string(0, pos);
    let size = base_code.sub_string(pos);
    let long_sleeve = table("square-types", typ, "long_sleeve");
    if long_sleeve == () {
        let known = table("known-types", typ, "source");
        if known != () { refuse("unmodelled", "valid type, not modelled"); }
        refuse("invalid", "unknown shaft-support type");
    }
    let length = table("square-sizes", size, "length");
    if length == () { refuse("invalid", "size not listed in 2019 US p.294"); }
    if (typ == "ATHS") && (size == "8M" || size == "10M") {
        refuse("invalid", "6061 aluminum not available for 8M or 10M (US p.294)");
    }
    let row = size;
    if long_sleeve.to_string() == "true" {
        length = table("square-sizes", size, "long_length");
        if length == 0 { refuse("invalid", "long sleeve only for starred sizes 12, 16, 20, 25, 30 (US p.294)"); }
        row += "L";
    }
    if typ.ends_with("T") {
        let mounting_d = table("mounting-taps", size, "thread_d");
        if mounting_d == () { refuse("invalid", "tapped mounting holes only for starred sizes 8M, 10M, 12, 15, 16, 20, 25, 30 (US p.294)"); }
        row += "T";
    }
    let available = table("square-availability", typ, "sizes").to_string().split("|");
    if !available.contains(size) {
        refuse("invalid", "type/size not available in 2019 US p.294 Available Types table");
    }
    let material = table("square-types", typ, "material");
    let surface = table("square-types", typ, "surface");
    let desc = "MISUMI 2019 US p.294; H7 bore. Set-screw taps not modeled. Not made, endorsed or checked by MISUMI.";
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
fn fields(configuration, parameters) { #{ code: parameters.code } }
