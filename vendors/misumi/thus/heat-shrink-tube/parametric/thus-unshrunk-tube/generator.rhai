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
fn problem(key) {
    if table("sizes", key, "inner_d") != () { return ""; }
    if key == "1" || key == "2" { return "THUS" + key + ": did you mean THUS" + key + ".0?"; }
    let text = "THUS" + key + ": nominal No. is not listed on 2019 US p.1980; ";
    text + "listed: 0.8, 1.0, 1.5, 2.0"
}
fn resolve(fields) {
    let key = fields.nominal.to_upper();
    let why = problem(key);
    if why != "" { refuse("invalid", why); }
    let params = #{ nominal: key };
    #{ configuration: key, parameters: params, properties: summary(key) }
}
fn summary(key) {
    let text = "MISUMI THUS" + key + ", unshrunk heat-shrink tube, 2019 US catalog p.1980. ";
    text += "Recovered dimensions are not modeled. ";
    text += "https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    #{ part_number: "THUS" + key, description: text, material: cell("materials", "THUS", "material"), surface: cell("materials", "THUS", "surface") }
}
fn fields(configuration, parameters) { #{ nominal: parameters.nominal } }
