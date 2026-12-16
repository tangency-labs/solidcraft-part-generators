// Mid-band compact flange geometry; inlet guide modeled; other end treatments omitted.
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let size = fields.size_code.to_upper();
    let key = typ + size;
    let lengths = table("sizes", key, "lengths");
    if lengths == () { refuse("invalid", "size not listed on 2019 US pp.447/450"); }
    let requested = fields.length.to_string();
    if typ == "SHTNZ" {
        if (size == "8" && requested == "25") ||
           (size == "25" && requested == "60") ||
           (size == "30" && requested == "70") {
            refuse("not_modelled", "SHTNZ length not modeled: 2019 US p.450 main table contradicts the availability grid for SHTNZ8-25, SHTNZ25-60 and SHTNZ30-70");
        }
    }
    let allowed = false;
    for item in lengths.to_string().split("|") {
        if item == requested { allowed = true; }
    }
    if !allowed { refuse("invalid", "L must be a listed discrete length on 2019 US pp.447/450; no alterations"); }
    let params = #{ part_type: typ, size_code: size, length: fields.length };
    let material_name = "High Tensile Brass Alloy with embedded graphite";
    if typ == "SHTNZ" { material_name = "Special Bronze Castings; lubrication required"; }
    let props = #{ part_number: key + "-" + requested,
        material: material_name,
        description: "MISUMI US compact flange oil-free bushing; mid-band fits; inlet guide modeled; other end treatments omitted. Detail A, shoulder rounds, graphite distribution, accessories and surface texture not modeled. Not made, endorsed or checked by MISUMI." };
    #{ configuration: key.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code, length: parameters.length }
}
