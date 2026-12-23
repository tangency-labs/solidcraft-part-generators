// MISUMI flanged linear bushings, 2019 US catalog pp.380-381: double compact4.
fn unpadded(size) {
    let n = size;
    while n.len() > 1 && n.starts_with("0") { n = n.sub_string(1); }
    n
}
// [shaft size, grease letter or ""] of what follows the type, or () when it is not written like that.
fn split_code(joined) {
    let size = "";
    let tail = joined;
    while tail.len() > 0 && size.len() < 3 && "0123456789".contains(tail.sub_string(0, 1)) {
        size += tail.sub_string(0, 1);
        tail = tail.sub_string(1);
    }
    if size == "" { return (); }
    if tail.len() == 2 && " -_/.".contains(tail.sub_string(0, 1)) { tail = tail.sub_string(1); }
    if tail == "" { return [size, ""]; }
    if tail.len() == 1 && "LGH".contains(tail) { return [size, tail]; }
    ()
}
// Why the catalog does not offer the type in this size, or "". The checker gives the same words (src/catalogue.py).
fn problem(typ, size) {
    let n = unpadded(size);
    let sizes = "|" + table("types", typ, "sizes").to_string() + "|";
    if !sizes.contains("|" + n + "|") {
        let text = typ + n + ": " + typ + " is printed for dr ";
        text += table("types", typ, "printed").to_string() + " mm";
        text += " (2019 US catalog p.";
        return text + table("types", typ, "citation").to_string() + ")";
    }
    if n != size {
        return typ + size + ": write the shaft size without a leading zero: " + typ + n;
    }
    ""
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let joined = fields.joined.to_string().to_upper();
    let parts = split_code(joined);
    if parts == () {
        let text = typ + joined;
        text += ": a code here is the type, the shaft size dr and at most one grease letter L, G or H";
        refuse("invalid", text + " (2019 US catalog pp.380-381)");
    }
    let size = parts[0];
    let wrong = problem(typ, size);
    if wrong != "" { refuse("invalid", wrong); }
    if !"|16|20|25|30|35|40|50|".contains("|" + size + "|") {
        refuse("invalid", "`" + typ + size + "` is not a double compact flange code with 4 holes");
    }
    let grease = "NONE";
    if parts[1] != "" { grease = parts[1]; }
    let pn = typ + size;
    if grease != "NONE" { pn += grease; }
    let desc = "MISUMI " + pn + " flanged linear bushing, 2019 US catalog p.381. Compact flange with four counterbored holes.";
    desc += " Balls, retainer and seals are not modeled. Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: pn, material: table("types", typ, "material"), surface: table("types", typ, "surface"), grease: grease, description: desc };
    let back = 0;
    let side = "Counterbores on the free end face.";
    if table("types", typ, "style").to_string() == "opposite" {
        back = 1;
        side = "Counterbores on the flange face toward the body.";
    }
    props.description = desc + " " + side;
    let params = #{ part_type: typ, size: size, grease: grease, cb_back: back };
    #{ configuration: size, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    let joined = parameters.size.to_string();
    if parameters.grease != "NONE" { joined += parameters.grease; }
    #{ part_type: parameters.part_type, joined: joined }
}
