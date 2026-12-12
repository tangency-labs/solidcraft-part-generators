fn resolve(fields) {
    let code = fields.code.to_upper();
    if code.starts_with("E-") || code.starts_with("C-") {
        let hint = table("refused", code, "standard");
        let message = "not sold on MISUMI US (2019 US catalogue)";
        if hint != () { message += "; US standard code: " + hint.to_string(); }
        refuse("invalid", message);
    }
    let pos = 0;
    for ch in code.chars() {
        if ch >= '0' && ch <= '9' { break; }
        pos += 1;
    }
    let typ = code.sub_string(0, pos);
    let size = code.sub_string(pos);
    let long_sleeve = table("types", typ, "long_sleeve");
    if long_sleeve == () {
        let known = table("known-types", typ, "source");
        if known != () { refuse("unmodelled", "valid type, not modelled"); }
        refuse("invalid", "unknown shaft-support type");
    }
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
    let available = table("availability", typ, "sizes").to_string().split("|");
    if !available.contains(size) {
        refuse("invalid", "type/size not available in 2019 US p.294 Available Types table");
    }
    let material = table("types", typ, "material");
    let surface = table("types", typ, "surface");
    let desc = "MISUMI 2019 US p.294; H7 bore. Set-screw taps not modelled. Not made, endorsed or checked by MISUMI.";
    #{ configuration: row.to_string(), parameters: #{ code: code }, properties: #{ part_number: code, material: material, surface: surface, description: desc } }
}
fn fields(configuration, parameters) { #{ code: parameters.code } }
