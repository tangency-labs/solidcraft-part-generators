// HTJXL Torx bits, and the refusal of the HTJ tapping joints: MISUMI 2019 US catalog p.2844.
fn page() { " (2019 US catalog p.2844)" }
fn unhyphen(text) {
    let plain = "";
    for part in text.split("-") { plain += part; }
    plain
}
fn htj_problem(size) {
    let plain = size;
    while plain.starts_with("-") { plain = plain.sub_string(1); }
    if ["5", "6", "8"].contains(plain) {
        let text = "HTJ" + plain + ": not built: the catalog prints no shank or thread diameter for HTJ, only the pilot hole, ";
        text += "and the diameter scaled from the drawing comes out smaller than that hole";
        return text + page();
    }
    "HTJ" + size + ": HTJ is listed as No.5, 6 and 8, and none of them is built" + page()
}
fn bit_for(number) {                    // the bit the catalog names for an HTJ No.
    if number == "5" { return "25"; }
    if number == "6" || number == "8" { return "40"; }
    ""
}
fn bit_problem(size) {
    let code = "HTJXL" + size;
    let plain = unhyphen(size);
    if plain.starts_with("T") { plain = plain.sub_string(1); }
    let listed = table("lists", "sizes", "items").to_string().split("|");
    if listed.contains(plain) { return code + ": did you mean HTJXL" + plain + "?" + page(); }
    let bit = bit_for(plain);
    if bit != "" {
        let text = code + ": HTJXL is numbered by its Torx drive; the bit for HTJ" + plain;
        return text + " is HTJXL" + bit + page();
    }
    let text = code + ": No." + size + " is not listed for HTJXL; listed: ";
    let shown = "";
    for item in listed {
        if shown != "" { shown += ", "; }
        shown += item;
    }
    text + shown + page()
}
fn resolve(fields) {
    let kind = fields.part_type.to_string().to_upper();
    let size = fields.size_code.to_string().to_upper();
    if kind == "HTJ" { refuse("invalid", htj_problem(size)); }
    let drive = table("bits", size, "drive");
    if drive == () { refuse("invalid", bit_problem(size)); }
    let code = kind + size;
    let desc = "MISUMI " + code + " Torx bit " + drive.to_string() + " for tapping joints, 2019 US catalog p.2844. ";
    desc += "The lobe form, tip length and groove size are appearance, approximate. ";
    desc += "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: kind, size_code: size };
    let props = #{ part_number: code, material: table("types", kind, "material"), surface: table("types", kind, "surface"), package_quantity: 1, description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
