// Mid-band bronze geometry; end treatments are not modeled.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = fields.size_code.to_upper();
    let key = typ + size;
    let requested = fields.length.to_string();
    // A size that does not start with a digit belongs to a longer type name: SolidCraft's own no-match text.
    if !"0123456789".contains(size.sub_string(0, 1)) {
        refuse("invalid", "`" + key + "-" + requested + "` is not a MISUMI US bronze oil-free bushings ordering code");
    }
    let page = #{ SHBZ: "449", SHBR: "449" }[typ];
    let lengths = table("sizes", key, "lengths");
    if lengths == () { refuse("invalid", key + ": size not listed on 2019 US p." + page); }
    if !(lengths.to_string().split("|").contains(requested)) {
        refuse("invalid", key + ": L must be one of " + lengths.to_string() + " mm (2019 US p." + page + ")");
    }
    let params = #{ part_type: typ, size_code: size, length: fields.length };
    let props = #{ part_number: key + "-" + requested,
        material: "Special Bronze Castings",
        description: "MISUMI US bronze oil-free bushing; mid-band fits; end treatments omitted. Guide, end treatments, lubrication and surface texture not modeled. Not made, endorsed or checked by MISUMI." };
    #{ configuration: key.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length: parameters.length }
}
