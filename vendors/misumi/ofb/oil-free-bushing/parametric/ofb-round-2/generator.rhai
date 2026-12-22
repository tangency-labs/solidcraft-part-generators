// Mid-band round flange geometry; inlet guide modeled; other end treatments omitted.
fn is_code(kind, rest) {                // rest: <size>-<length>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 2 { return false; }
    let lengths = table("sizes", kind + parts[0], "lengths");
    if lengths == () { return false; }
    let listed = lengths.to_string().split("|");
    listed.contains(parts[1])
}
fn suggest(kind, rest) {                // the code lacks a hyphen: names every real code with one more; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(kind, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = kind + code;
    }
    if last == "" { refuse("invalid", "`" + kind + rest + "` is not a MISUMI US round flange oil-free bushings ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", kind + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let size = fields.size_code.to_upper();
    let key = typ + size;
    let requested = fields.length.to_string();
    // A size that does not start with a digit belongs to a longer type name, and a size with the other hole count to the sibling design: SolidCraft's own no-match text.
    if !"0123456789".contains(size.sub_string(0, 1)) || table("other_hole_count", key, "holes") != () {
        refuse("invalid", "`" + key + "-" + requested + "` is not a MISUMI US round flange oil-free bushings ordering code");
    }
    let page = #{ MPTZ: "447", SHTZ: "450", MPKZ: "446", MPTP: "447" }[typ];
    let lengths = table("sizes", key, "lengths");
    if lengths == () { refuse("invalid", key + ": size not listed on 2019 US p." + page); }
    if !(lengths.to_string().split("|").contains(requested)) {
        refuse("invalid", key + ": L must be one of " + lengths.to_string() + " mm (2019 US p." + page + ")");
    }
    let params = #{ part_type: typ, size_code: size, length: fields.length };
    let material_name = "High Tensile Brass Alloy with embedded graphite";
    if typ == "SHTZ" { material_name = "Special Bronze Castings; lubrication required"; }
    let props = #{ part_number: key + "-" + requested,
        material: material_name,
        description: "MISUMI US round flange oil-free bushing; mid-band fits; inlet guide modeled; other end treatments omitted. Detail A, shoulder rounds, graphite distribution, accessories and surface texture not modeled. Not made, endorsed or checked by MISUMI." };
    #{ configuration: key.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length: parameters.length }
}
