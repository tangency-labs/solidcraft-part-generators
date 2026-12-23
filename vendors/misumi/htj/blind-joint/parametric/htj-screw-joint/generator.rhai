// HCJ and SHCJ screw joints (screw bolt and joint plate): MISUMI 2019 US catalog p.2844, one row per No.
fn page() { " (2019 US catalog p.2844)" }
fn unhyphen(text) {
    let plain = "";
    for part in text.split("-") { plain += part; }
    plain
}
fn sizes() { table("lists", "sizes", "items").to_string().split("|") }
fn near_size(size) {                    // the listed No. that differs from `size` by hyphens only, or ""
    let plain = unhyphen(size);
    for item in sizes() {
        if table("sets", item, "plain").to_string() == plain { return item; }
    }
    ""
}
fn option_size(size) {                  // the longest listed No. that `size` continues after a hyphen, or ""
    let found = "";
    for item in sizes() {
        if size.starts_with(item + "-") && item.len() > found.len() { found = item; }
    }
    found
}
fn unlisted(kind, size) {
    let code = kind + size;
    let same = near_size(size);
    if same != "" { return code + ": did you mean " + kind + same + "?" + page(); }
    let base = option_size(size);
    if base != "" { return code + ": no option is printed for screw joints; order " + kind + base + page(); }
    let listed = "";
    for item in sizes() {
        if listed != "" { listed += ", "; }
        listed += item;
    }
    let text = code + ": No." + size + " is not listed for " + kind;
    text + "; listed: " + listed + page()
}
fn resolve(fields) {
    let kind = fields.part_type.to_string().to_upper();
    let size = fields.size_code.to_string().to_upper();
    let code = kind + size;
    if !sizes().contains(size) { refuse("invalid", unlisted(kind, size)); }
    let types = table("sets", size, "types").to_string().split("|");
    if !types.contains(kind) {
        let text = code + ": SHCJ is listed for No.6 only; No." + size + " is made in steel, HCJ" + size;
        refuse("invalid", text + page());
    }
    let screw = table("sets", size, "screw").to_string();
    let desc = "MISUMI " + code + " screw joint, 2019 US catalog p.2844: " + screw + " screw bolt and joint plate. ";
    desc += "Head forms, the plate's place on the bolt and the parts marked not guaranteed are appearance, approximate. ";
    desc += "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: kind, size_code: size };
    let props = #{ part_number: code, material: table("types", kind, "material"), plate_material: table("types", kind, "plate_material"), surface: table("types", kind, "surface"), package_quantity: 1, description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
