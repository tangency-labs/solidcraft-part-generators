// Counterbored urethane bumpers: MISUMI 2019 US catalog pp.2580-2581, one row per printed D range; D, V, H, G and L come from the code.
fn digits(text, extra) {
    if text == "" { return false; }
    let known = "0123456789" + extra;
    for c in text.split("") { if c != "" && !known.contains(c) { return false; } }
    true
}
fn whole(text) {
    digits(text, "") && (text.len() == 1 || !text.starts_with("0"))
}
fn lettered(part, letter) {              // D22: the letter, then up to five digits and points
    if part.len() < 2 || part.len() > 6 || !part.starts_with(letter) { return false; }
    let value = part.sub_string(1);
    !value.starts_with(".") && digits(value, ".")
}
// rest: D22-V5-H10-G10-L38 or D22-V5-H10-G10-L38-N, as printed; the ranges are checked later.
fn shaped(parts) {
    if parts.len() < 5 || parts.len() > 6 { return false; }
    let letters = ["D", "V", "H", "G", "L"];
    for i in 0..5 { if !lettered(parts[i], letters[i]) { return false; } }
    if parts.len() == 5 { return true; }
    let color = parts[5];
    color != "" && color.len() < 4 && !color.contains(".")
}
fn band_of(d) {                          // the printed D range that offers this diameter, or ""
    for band in table("lists", "bands", "items").split("|") {
        if d < table("bands", band, "d_min") || d > table("bands", band, "d_max") { continue; }
        let above = d - table("bands", band, "d_min");
        if above % table("bands", band, "d_step") == 0 { return band; }
    }
    ""
}
fn limit(key) { table("limits", key, "value") }
fn of_d(band) {
    let text = " for D " + table("bands", band, "d_min");
    text += " to " + table("bands", band, "d_max");
    text + " mm"
}
fn outside(letter, value, low, high) {   // "" when value is inside the printed range
    if value >= low && value <= high { return ""; }
    let text = letter + " " + value;
    text += " mm is outside the printed range " + low;
    text + " to " + high + " mm"
}
fn not_in_material(letter, value, typ, most) {
    let text = letter + " " + value + " mm is not offered in ";
    text += table("types", typ, "material");
    text + ", only up to " + most + " mm"
}
fn d_v_l_problem(typ, band, d, v, l) {
    let most = table("types", typ, "d_max");
    if d > most { return not_in_material("D", d, typ, most); }
    let text = outside("V", v, table("bands", band, "v_min"), table("bands", band, "v_max"));
    if text != "" { return text + of_d(band); }
    text = outside("L", l, table("bands", band, "l_min"), table("bands", band, "l_max"));
    if text != "" { return text + of_d(band); }
    most = table("types", typ, "l_max");
    if l > most { return not_in_material("L", l, typ, most); }
    ""
}
fn h_problem(band, v, h, l) {            // H is the material under the counterbore, not its depth
    let least = table("bands", band, "h_min");
    if h < least || h >= l {
        let text = "H " + h + " mm must be at least " + least;
        text += " mm" + of_d(band);
        return text + " and less than L " + l + " mm";
    }
    if v == limit("narrow_v") && h > limit("narrow_h_max") {
        let text = "H " + h + " mm is not offered with V " + v;
        return text + " mm, only up to " + limit("narrow_h_max") + " mm";
    }
    ""
}
fn g_problem(d, v, h, bore, l) {
    let text = outside("G", bore, limit("g_min"), limit("g_max"));
    if text != "" { return text; }
    let depth = limit("shallow_max");
    let wall = "wall_shallow";
    let side = " mm or less";
    if l - h > depth { wall = "wall_deep"; }
    let widest = d - limit(wall);
    if bore > widest {
        text = "G " + bore + " mm is too wide for D " + d;
        text += " mm: at most " + widest;
        text += " mm when the counterbore depth L - H is ";
        if l - h > depth { return text + "more than " + depth + " mm"; }
        return text + depth + side;
    }
    if bore > v { return ""; }
    text = "G " + bore + " mm is not wider than V " + v;
    text + " mm; the counterbore G is drawn wider than the hole V"
}
fn size_problem(typ, d, v, h, bore, l) {
    let band = band_of(d);
    if band == "" {
        let text = "D " + d + " mm is not offered; offered: ";
        return text + table("lists", "diameters", "items");
    }
    let text = d_v_l_problem(typ, band, d, v, l);
    if text == "" { text = h_problem(band, v, h, l); }
    if text == "" { text = g_problem(d, v, h, bore, l); }
    text
}
fn color_problem(typ, plain, color) {
    if table("types", typ, "color_field") == "no" {
        if color == "" { return ""; }
        let text = "the color of " + typ + " is not selectable (";
        text += table("types", typ, "color");
        return text + "); the code is " + plain;
    }
    if color != "" && table("colors", color, "name") != () { return ""; }
    let text = "the color is missing; the codes are ";
    if color != "" { text = "color " + color + " is not printed; the codes are "; }
    let joint = "";
    for letter in table("lists", "colors", "items").split("|") {
        text += joint + plain;
        text += "-" + letter + " (";
        text += table("colors", letter, "name") + ")";
        joint = " and ";
    }
    text
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, parts) {
    let page = " (2019 US catalog p." + table("types", typ, "page").to_string() + ")";
    let plain = typ;
    for i in 0..5 { plain += "-" + parts[i]; }
    let color = "";
    let name = plain;
    if parts.len() == 6 { color = parts[5]; name += "-" + color; }
    let sizes = [];
    for i in 0..5 {
        let value = parts[i].sub_string(1);
        if !whole(value) {
            let text = name + ": " + parts[i].sub_string(0, 1);
            text += " " + value;
            return text + " is not a whole number of millimeters" + page;
        }
        sizes.push(parse_int(value));
    }
    let text = size_problem(typ, sizes[0], sizes[1], sizes[2], sizes[3], sizes[4]);
    if text == "" { text = color_problem(typ, plain, color); }
    if text == "" { return ""; }
    name + ": " + text + page
}
fn is_code(typ, rest) {
    let parts = rest.split("-");
    if !shaped(parts) { return false; }
    problem(typ, parts) == ""
}
fn suggest(typ, rest, hyphen) {          // the code lacks a hyphen: names every real code with one more; always refuses
    let names = "";
    let last = "";
    let shown = typ + rest;
    if hyphen {
        shown = typ + "-" + rest;
        for i in 1..rest.len() {
            let code = rest.sub_string(0, i);
            code += "-" + rest.sub_string(i);
            if !is_code(typ, code) { continue; }
            if names != "" { names += ", "; }
            names += last;
            last = typ + "-" + code;
        }
    } else if is_code(typ, rest) {
        last = typ + "-" + rest;
    }
    if last == "" { refuse("invalid", "`" + shown + "` is not a MISUMI counterbored urethane bumpers ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", shown + ": did you mean " + names + last + "?");
}
fn joined_fields(fields) {
    let text = fields.d_code.to_string() + "-" + fields.v_code;
    text += "-" + fields.h_code;
    text += "-" + fields.bore_code;
    text += "-" + fields.l_code;
    if fields.color_code != () { text += "-" + fields.color_code; }
    text.to_upper()
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.run_on != () { suggest(typ, fields.run_on.to_string().to_upper(), false); }
    let rest = "";
    if fields.tail != () { rest = fields.tail.to_string().to_upper(); } else { rest = joined_fields(fields); }
    let parts = rest.split("-");
    if !shaped(parts) { suggest(typ, rest, true); }
    let wrong = problem(typ, parts);
    if wrong != "" { refuse("invalid", wrong); }

    let sizes = [];
    for i in 0..5 { sizes.push(parse_int(parts[i].sub_string(1))); }
    let number = typ + "-" + rest;
    let color = table("types", typ, "color");
    let color_code = "NONE";
    if parts.len() == 6 {
        color_code = parts[5];
        color = table("colors", color_code, "name");
    }
    let desc = "MISUMI " + number + " counterbored urethane bumper, 2019 US catalog p.";
    desc += table("types", typ, "page").to_string();
    desc += ". H is the material under the counterbore; the counterbore is L - H deep and open at the end away from H. Drawn at the nominal sizes with sharp edges, as printed.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, d_code: parts[0], v_code: parts[1], h_code: parts[2], bore_code: parts[3], l_code: parts[4], color_code: color_code, outer_d: sizes[0], hole_d: sizes[1], floor_t: sizes[2], counterbore_d: sizes[3], total_l: sizes[4] };
    let props = #{ part_number: number, material: table("types", typ, "material"), hardness: table("types", typ, "hardness"), color: color, description: desc };
    #{ configuration: band_of(sizes[0]), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let color = ();
    if parameters.color_code != "NONE" { color = parameters.color_code; }
    #{ part_type: parameters.part_type, d_code: parameters.d_code, v_code: parameters.v_code, h_code: parameters.h_code, bore_code: parameters.bore_code, l_code: parameters.l_code, color_code: color }
}
