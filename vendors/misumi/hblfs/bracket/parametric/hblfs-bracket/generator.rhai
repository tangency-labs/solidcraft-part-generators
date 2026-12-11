// US catalogue availability; all sold finishes use the same casting.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = table("types", typ, "size");
    if size == () {
        refuse("invalid", "not an HBLFS6 or HBLFS8 ordering code");
    }
    let alts = [];
    if fields.alts != () { alts = fields.alts.to_upper().split("-"); }
    if alts.len() > 0 && alts[0] == "C" { alts.remove(0); }
    if alts.len() > 0 {
        let key = size.to_string() + "-" + alts[0];
        let finishes = table("accessories", key, "finishes");
        if alts.len() != 1 || finishes == () {
            refuse("invalid", "not sold on MISUMI US (2019 US catalogue)");
        }
        if typ == "HBLFSB6" && finishes == "plain" {
            refuse("invalid", "not sold on MISUMI US (2019 US catalogue)");
        }
    }
    let alt_s = "";
    if fields.alts != () { alt_s = fields.alts.to_upper(); }
    let pn = typ;
    if alt_s != "" { pn += "-" + alt_s; }
    let surface = table("types", typ, "surface");
    let desc = "MISUMI 2019 US tabbed bracket. Drawn-only ribs, rounds and tabs; optional cover taps and accessories not modelled. Not made, endorsed or checked by MISUMI.";
    let alt_p = alt_s;
    if alt_p == "" { alt_p = "NONE"; }      // SolidCraft refuses an empty parameter value
    let params = #{ part_type: typ, alts: alt_p };
    let props = #{ part_number: pn, material: "ADC12", surface: surface, description: desc };
    #{ configuration: size.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let a = if parameters.alts == "" || parameters.alts == "NONE" { () } else { parameters.alts };
    #{ part_type: parameters.part_type, alts: a }
}
