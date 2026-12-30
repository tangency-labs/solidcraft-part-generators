fn cell(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let text = tbl + "/" + row;
        text += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + text);
    }
    value
}
fn tnum(tbl, row, col) {
    let value = cell(tbl, row, col);
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn compact(text) {
    let out = "";
    for item in text.split("-") { out += item; }
    out
}
fn listed() {
    let out = "";
    let items = cell("lists", "sizes", "items").to_string();
    for item in items.split("|") {
        if out != "" { out += ", "; }
        out += item;
    }
    out
}
fn problem(key) {
    if table("sizes", key, "key") != () { return ""; }
    let items = cell("lists", "sizes", "items").to_string();
    for item in items.split("|") {
        if compact(item) == compact(key) { return "XPLTE" + key + ": did you mean XPLTE" + item + "?"; }
    }
    let text = "XPLTE" + key + ": size is not listed on 2019 US p.2021; listed: ";
    text + listed()
}
fn resolve(fields) {
    let key = fields.key.to_string();
    key = key.to_upper();
    let why = problem(key);
    if why != "" { refuse("invalid", why); }
    if key != "60" { refuse("not_modelled", "XPLTE" + key + ": select the design for this printed size"); }
    let params = #{ code_key: key };
    #{ configuration: key, parameters: params, properties: summary(key) }
}
fn summary(key) {
    let text = "MISUMI XPLTE" + key + ", 2019 US catalog p.2021. ";
    text += "Tap-drill diameters are appearance choices, not printed dimensions. ";
    text += "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    #{ part_number: "XPLTE" + key, description: text, material: cell("materials", "XPLTE", "material"), surface: cell("materials", "XPLTE", "surface") }
}
fn fields(configuration, parameters) { #{ key: parameters.code_key } }
