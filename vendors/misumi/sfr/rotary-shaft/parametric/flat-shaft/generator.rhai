// D5 straight rotary shafts with a set screw flat (FC, G): MISUMI 2019 US catalog p.854 and p.855.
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
    let gmax = table("shafts", key, "g_max").to_string().parse_int();
    let fpage = table("shafts", key, "flat_page").to_string();
    let length = fields.length;
    if length < lmin || length > lmax {
        let text = typ + size + "-" + length.to_string() + ": " + length.to_string();
        text += " mm is outside the printed range " + lmin.to_string() + " to " + lmax.to_string() + " mm";
        text += " (2019 US catalog p." + page + ")";
        refuse("invalid", text);
    }
    let fc = fields.fc;
    let g = fields.g;
    let name = typ + size + "-" + length.to_string();
    name += "-FC" + fc.to_string() + "-G" + g.to_string();
    if fc < 1 {
        let text = name + ": FC must be 1 mm or more (this generator's own limit, to stay clear of the end chamfer; the catalog prints none)";
        refuse("invalid", text);
    }
    if g < 1 || g > gmax {
        let text = name + ": G " + g.to_string() + " mm is outside 1 to " + gmax.to_string();
        text += " mm (2019 US catalog p." + fpage + ")";
        refuse("invalid", text);
    }
    if fc + g > length {
        let text = name + ": FC plus G (" + (fc + g).to_string() + " mm) is longer than the shaft";
        text += " (" + length.to_string() + " mm)";
        refuse("invalid", text);
    }
    let desc = "MISUMI " + typ + " D5 straight rotary shaft with a set screw flat, 2019 US catalog p." + page;
    desc += " and p." + fpage;
    desc += ". Printed D, L, the C0.5 end chamfers, flat depth H, distance FC from the end and flat length G; the tolerance band and the flat end shape are not modeled. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ size_code: size, length: length, fc: fc, flat_g: g };
    let props = #{ part_number: name, tolerance_class: table("types", typ, "tolerance_class").to_string(), material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ size_code: parameters.size_code, length: parameters.length, fc: parameters.fc, g: parameters.flat_g }
}
