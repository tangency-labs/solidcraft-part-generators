// UMBBR, UMBWR, UMSBR, UMSWR and SUMBBR crowned mold bearings: MISUMI 2019 US catalog pp.1170 and 1171, one row per printed d and D.
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn listed(items, wanted) {
    for item in items.to_string().split("|") {
        if item != "" && item == wanted { return true; }
    }
    false
}
fn is_size(text) { listed(table("lists", "sizes", "items"), text) }
fn whole(text) {                        // a number without a leading zero
    if text == "" || text.starts_with("0") { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn without_zeros(text) {
    let rest = text;
    for i in 0..text.len() {
        if rest.starts_with("0") { rest = rest.sub_string(1); }
    }
    rest
}
fn hyphens(text) {                      // 25X65 is written with an X for the hyphen
    let out = "";
    for c in text.split("") {
        if c == "X" { out += "-"; } else { out += c; }
    }
    out
}
// The printed size a slightly different spelling stands for, or "". The checker has the same rules (src/catalogue.py).
fn near(rest) {
    let text = hyphens(rest);
    let parts = text.split("-");
    if parts.len() == 2 {
        let key = without_zeros(parts[0]) + "-";
        key += without_zeros(parts[1]);
        if is_size(key) { return key; }
        return "";
    }
    for i in 1..text.len() {
        let key = text.sub_string(0, i) + "-";
        key += text.sub_string(i);
        if is_size(key) { return key; }
    }
    ""
}
fn offered(typ, size) {
    let column = table("types", typ, "column").to_string();
    table("sizes", size, column).to_string() == "yes"
}
fn not_offered(typ, size) {
    let steel = "UMB" + typ.sub_string(3);
    let text = typ + size + ": this size is not offered with a bearing of ";
    text += table("types", typ, "bearing_steel").to_string();
    text += " (2019 US catalog p.1171); with ";
    text += table("types", steel, "bearing_steel").to_string();
    text + " it is " + steel + size
}
fn not_code(name) {
    "`" + name + "` is not a MISUMI UMBBR, UMBWR, UMSBR, UMSWR and SUMBBR mold bearings ordering code"
}
fn not_listed(name, rest) {
    let parts = rest.split("-");
    if parts.len() > 2 || !whole(parts[0]) { return not_code(name); }
    if parts.len() == 2 && !whole(parts[1]) { return not_code(name); }
    let d = parts[0];
    let outers = table("bores", d, "D_list");
    if outers == () {
        let text = name + ": d " + d;
        text += " mm is not listed (2019 US catalog p.1170); listed: ";
        return text + spelled(table("lists", "d", "items"));
    }
    if parts.len() == 1 {
        let text = name + ": the outer diameter D is missing; listed for d ";
        text += d + " mm: " + spelled(outers);
        return text + " (2019 US catalog p.1170)";
    }
    let text = name + ": D " + parts[1];
    text += " mm is not listed for d " + d;
    text + " mm (2019 US catalog p.1170); listed: " + spelled(outers)
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words.
fn problem(typ, rest) {
    let name = typ + rest;
    if is_size(rest) {
        if offered(typ, rest) { return ""; }
        return not_offered(typ, rest);
    }
    let meant = near(rest);
    if meant == "" { return not_listed(name, rest); }
    if !offered(typ, meant) { return not_offered(typ, meant); }
    name + ": did you mean " + typ + meant + "?"
}
fn described(number, typ, size) {
    let desc = "MISUMI " + number + " mold bearing, crowned, shape ";
    desc += table("sizes", size, "shape").to_string();
    desc += ", 2019 US catalog p.1170. Two bodies, the bearing and the tire. The bearing is a plain ring: balls, cage and shields are not modeled. The rounds r at the bore are drawn at their printed minimum.";
    if table("sizes", size, "shape").to_string() == "B" {
        desc += " The lip of the tire beside the bearing is measured from the drawing; not a printed dimension.";
    }
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size_code.to_string().to_upper();
    let wrong = problem(typ, size);
    if wrong != "" { refuse("invalid", wrong); }
    let number = typ + size;
    let params = #{ part_type: typ, size_code: size };
    let props = #{ part_number: number, tire_material: table("types", typ, "tire"), tire_hardness: table("types", typ, "hardness"), tire_color: table("types", typ, "color"), bearing_material: table("types", typ, "bearing_steel"), bearing_number: table("sizes", size, "bearing").to_string(), bearing_accuracy: "JIS B 1514 Class 0", tolerances: table("sizes", size, "tolerances"), description: described(number, typ, size) };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size_code: parameters.size_code }
}
