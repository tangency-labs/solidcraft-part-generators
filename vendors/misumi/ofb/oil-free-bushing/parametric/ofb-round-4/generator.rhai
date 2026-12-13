// Mid-band round flange geometry; end treatments are not modeled.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = fields.size_code.to_upper();
    // Availability applies to the exact ordering code, before size validation.
    if typ.starts_with("E-") || typ.starts_with("C-") {
        let rejected = typ + size + "-" + fields.length.to_string();
        let message = "not sold on MISUMI US (2019 US catalogue)";
        if rejected == "E-SHBZ10-12" { message += "; US standard code: SHBZ10-12"; }
        if rejected == "E-SHFZ30-50" { message += "; US standard code: SHFZ30-50"; }
        refuse("invalid", message);
    }
    let unmodeled = ["MFMSC", "MFMSC-S", "MFKSC", "MFKSC-S", "MFNSC", "MFNSC-S", "MFMWC", "MFMWC-S", "MFKWC", "MFKWC-S", "MFNWC", "MFNWC-S", "MFMS", "MFMS-S", "MFKS", "MFKS-S", "MFNS", "MFNS-S", "MFMW", "MFMW-S", "MFKW", "MFKW-S", "MFNW", "MFNW-S", "MFML", "MFML-S", "MFKL", "MFKL-S", "MFIMSC", "MFIMSC-S", "MFIKSC", "MFIKSC-S", "MFINSC", "MFINSC-S", "MFIMWC", "MFIMWC-S", "MFIKWC", "MFIKWC-S", "MFINWC", "MFINWC-S", "MFIMS", "MFIMS-S", "MFIKS", "MFIKS-S", "MFINS", "MFINS-S", "MFIMW", "MFIMW-S", "MFIKW", "MFIKW-S", "MFINW", "MFINW-S", "MFIML", "MFIML-S", "MFIKL", "MFIKL-S", "MFCMW", "MFCMW-S", "MFCKW", "MFCKW-S", "MFCNW", "MFCNW-S", "MFST", "MFST-S", "MPBA", "MPCA", "MPRA", "MPSA", "MHCTS", "MHCTS-S", "MHCTW", "MHCTW-S", "MHCAS", "MHCAS-S", "MHCAW", "MHCAW-S", "MHUTS", "MHUTS-S", "MHUTW", "MHUTW-S", "MHUAS", "MHUAS-S", "MHUAW", "MHUAW-S", "SMZ", "SMZF", "SMZH", "MHSR", "MFMS-DS", "MFNS-DS", "MFMW-DS", "MFNW-DS",
                     "MPBR", "MPBRU", "MPBP", "MPBPU", "MPFZ", "MPFZU", "MPIZ", "MPITZ", "MPCZ", "MPCTZ", "MPWZ", "MPWTZ", "SHTNZ", "MPNT", "MPNTW",
                     "MPGZ", "MPSZ", "MPKZ", "MPTP", "MPTNP", "MPTSZ", "MPTNZ",
                     "MDZB", "MDZF", "MDZW", "BFLB", "MDRA", "MDRAW"];
    if unmodeled.contains(typ) { refuse("invalid", typ + ": valid type, not modeled"); }
    let key = typ + size;
    let lengths = table("sizes", key, "lengths");
    if lengths == () { refuse("invalid", "size not listed on 2019 US pp.447/450"); }
    let requested = fields.length.to_string();
    let allowed = false;
    for item in lengths.to_string().split("|") {
        if item == requested { allowed = true; }
    }
    if !allowed { refuse("invalid", "L must be a listed discrete length on 2019 US pp.447/450; no alterations"); }
    let params = #{ part_type: typ, size_code: size, length: fields.length };
    let material_name = "High Tensile Brass Alloy with embedded graphite";
    if typ == "SHTZ" { material_name = "Special Bronze Castings; lubrication required"; }
    let props = #{ part_number: key + "-" + requested,
        material: material_name,
        description: "MISUMI US round flange oil-free bushing; mid-band fits; end treatments omitted. End treatments, graphite distribution, accessories and surface texture not modeled. Not made, endorsed or checked by MISUMI." };
    #{ configuration: key.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length: parameters.length }
}
