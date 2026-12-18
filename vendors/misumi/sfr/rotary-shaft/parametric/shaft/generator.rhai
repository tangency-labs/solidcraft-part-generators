// D5 straight rotary shafts: MISUMI 2019 US catalog p.854, one row (D5) with the printed length range.
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string();
    let key = "D" + size;
    let page = table("shafts", key, "page").to_string();
    if table("shafts", key, "l_min") == () {
        refuse("invalid", typ + size + ": not offered here; this generator models D5 only (2019 US catalog p.854)");
    }
    let lmin = table("shafts", key, "l_min").to_string().parse_int();
    let lmax = table("shafts", key, "l_max").to_string().parse_int();
    let length = fields.length;
    if length < lmin || length > lmax {
        let text = typ + size + "-" + length.to_string() + ": " + length.to_string();
        text += " mm is outside the printed range " + lmin.to_string() + " to " + lmax.to_string() + " mm";
        text += " (2019 US catalog p." + page + ")";
        refuse("invalid", text);
    }
    let desc = "MISUMI " + typ + " D5 straight rotary shaft, 2019 US catalog p." + page;
    desc += ". Printed D, L and the C0.5 end chamfers; the tolerance band is not modeled. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ size_code: size, length: length };
    let number = typ + size + "-" + length.to_string();
    let props = #{ part_number: number, tolerance_class: table("types", typ, "tolerance_class").to_string(), material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ size_code: parameters.size_code, length: parameters.length }
}
