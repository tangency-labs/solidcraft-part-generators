// US catalogue availability; all sold finishes use the same casting.
fn offered(typ, size, options) {       // the options as one text: C, SET, C-SET
    let alts = options.split("-");
    if alts[0] == "C" { alts.remove(0); }
    if alts.len() == 0 { return true; }
    let finishes = table("accessories", size.to_string() + "-" + alts[0], "finishes");
    alts.len() == 1 && finishes != () && !(typ == "HBLFSB6" && finishes == "plain")
}
fn suggest(code, meant) { refuse("invalid", code + ": did you mean " + meant + "?"); }
fn missing_hyphen(typ, size, tail) {   // HBLFS6C: names HBLFS6-C when that is sold; always refuses
    if offered(typ, size, tail) { suggest(typ + tail, typ + "-" + tail); }
    for c in tail.split("-")[0].split("") {
        if c != "" && !("0123456789".contains(c)) { refuse("invalid", "not an HBLFS6 or HBLFS8 ordering code"); }
    }
    refuse("invalid", "not sold on MISUMI US (2019 US catalog)");
}
fn joined_options(typ, size, options) { // HBLFS6-CSET: names HBLFS6-C-SET
    for i in 1..options.len() {
        let split = options.sub_string(0, i) + "-" + options.sub_string(i);
        if offered(typ, size, split) { suggest(typ + "-" + options, typ + "-" + split); }
    }
}
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = table("types", typ, "size");
    if size == () {
        refuse("invalid", "not an HBLFS6 or HBLFS8 ordering code");
    }
    if fields.tail != () { missing_hyphen(typ, size, fields.tail.to_upper()); }
    let alts = [];
    let cover = "0";                         // option C: M5 taps for a cover in both side walls
    let left_out = "";                       // what a set code orders and the part does not have
    if fields.alts != () { alts = fields.alts.to_upper().split("-"); }
    if alts.len() > 0 && alts[0] == "C" { alts.remove(0); cover = "1"; }
    if alts.len() > 0 {
        let key = size.to_string() + "-" + alts[0];
        let finishes = table("accessories", key, "finishes");
        if alts.len() != 1 || finishes == () {
            joined_options(typ, size, fields.alts.to_upper());
            refuse("invalid", "not sold on MISUMI US (2019 US catalog)");
        }
        if typ == "HBLFSB6" && finishes == "plain" {
            refuse("invalid", "not sold on MISUMI US (2019 US catalog)");
        }
        left_out = " The screws and nuts of the set are not modeled: ";
        left_out += table("accessories", key, "screw_qty").to_string() + " x " + table("accessories", key, "screw").to_string();
        left_out += " and " + table("accessories", key, "nut_qty").to_string() + " x " + table("accessories", key, "nut").to_string() + ".";
    }
    let alt_s = "";
    if fields.alts != () { alt_s = fields.alts.to_upper(); }
    let pn = typ;
    if alt_s != "" { pn += "-" + alt_s; }
    let surface = table("types", typ, "surface");
    let desc = "MISUMI 2019 US tabbed bracket. Drawn-only ribs, rounds and tabs; the reliefs in the back faces are left out.";
    desc += left_out;
    if cover == "1" { desc += " Option C: an M5 cover tap through each side wall, as drawn; its depth, pitch and bore are not printed (coarse thread, bore approximate)."; }
    desc += " Not made, endorsed or checked by MISUMI.";
    let alt_p = alt_s;
    if alt_p == "" { alt_p = "NONE"; }      // SolidCraft refuses an empty parameter value
    // shape_revision: the newest shape (docs/designs.md "Shape revisions"); a part saved before it has none and keeps the recipe's 1
    let params = #{ part_type: typ, alts: alt_p, cover: cover, shape_revision: "3" };
    let props = #{ part_number: pn, material: "ADC12", surface: surface, description: desc };
    #{ configuration: size.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let a = if parameters.alts == "" || parameters.alts == "NONE" { () } else { parameters.alts };
    #{ part_type: parameters.part_type, alts: a }
}
