// Mid-band round flange geometry; inlet guide modeled; other end treatments omitted.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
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
