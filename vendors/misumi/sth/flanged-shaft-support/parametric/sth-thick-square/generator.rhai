fn resolve(fields) {
    let code = fields.part_type + fields.code.to_upper();
    let ordering = code.split("-");
    if ordering.len() > 2 || (ordering.len() == 2 && ordering[1] != "MB") {
        refuse("invalid", "ordering rule: only one MB accessory alteration is available (US p.297)");
    }
    let base_code = ordering[0];
    let pos = 0;
    for ch in base_code.chars() {
        if ch >= '0' && ch <= '9' { break; }
        pos += 1;
    }
    let typ = base_code.sub_string(0, pos);
    let size = base_code.sub_string(pos);
    let long_sleeve = table("thick_square_types", typ, "long_sleeve");
    if long_sleeve == () {
        refuse("invalid", "unknown shaft-support type");
    }
    let length = table("thick_square_sizes", size, "length");
    if length == () { refuse("invalid", "size not listed in 2019 US p.296"); }
    if (typ == "ATHR" || typ == "BTHR") && (size == "8M" || size == "10M") {
        refuse("invalid", "6061 aluminum not available for 8M or 10M (US p.296)");
    }
    let row = size;
    if long_sleeve.to_string() == "true" {
        length = table("thick_square_sizes", size, "long_length");
        if length == 0 { refuse("invalid", "long sleeve only for starred sizes 12, 16, 20, 25, 30, 35, 40, 50 (US p.296)"); }
        row += "L";
    }
    let available = table("thick_square_availability", typ, "sizes").to_string().split("|");
    if !available.contains(size) {
        refuse("invalid", "type/size not available in 2019 US p.296 Available Types table");
    }
    if size == "10" || size == "12" || size == "13" {
        refuse("not_modelled", "d1-gap: p.296 prints a blank merged d1 cell for thick sizes 10, 12, and 13; mounting hole geometry cannot be modeled (S296; data/conflicts.csv)");
    }
    let material = table("thick_square_types", typ, "material");
    let surface = table("thick_square_types", typ, "surface");
    let desc = "MISUMI 2019 US p.296; H7 bore. Set-screw taps are nominal M cylinders through the sleeve wall; thread helices not modeled. Not made, endorsed or checked by MISUMI.";
    if typ.ends_with("T") { desc += " Mounting threads are nominal cylinders; helices not modeled (M1, US p.296)."; }
    if ordering.len() == 2 {
        let screw_d = table("thick_square_sizes", size, "thread_d").to_string();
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
    let pos = 0;
    for ch in code.chars() {
        if ch >= '0' && ch <= '9' { break; }
        pos += 1;
    }
    #{ part_type: code.sub_string(0, pos), code: code.sub_string(pos) }
}
