// MISUMI ANL NC blocks, L-shaped: 2019 US catalog pp.1924-1926. One configuration row per printed specification number.
// The words and the order of every refusal are the checker's (src/catalogue.py).
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn padded(spec) {                       // the printed numbers have three digits: 80 is 080
    let text = spec;
    while text.starts_with("0") { text = text.sub_string(1); }
    while text.len() < 3 { text = "0" + text; }
    text
}
// Why the catalog does not offer the code, or "" when it does.
fn problem(typ, spec) {
    let number = typ + "-" + spec;
    if !digits(spec) { return "`" + number + "` is not a MISUMI ANL NC block ordering code"; }
    if table("specs", number, "page") != () { return ""; }
    let reason = table("refused", number, "reason");
    if reason != () {
        let said = number + ": " + reason;
        return said + " (2019 US catalog p." + cell("refused", number, "page") + ")";
    }
    let text = number + ": specification " + spec;
    text += " is not printed (2019 US catalog pp.1924-1926)";
    let near = typ + "-" + padded(spec);
    if near != number && table("specs", near, "page") != () { text += "; did you mean " + near + "?"; }
    text
}
fn describe(number) {
    let text = "MISUMI " + number + " L-shaped NC block, " + cell("specs", number, "holes");
    text += ", " + cell("specs", number, "size");
    text += ", 2019 US catalog p." + cell("specs", number, "page");
    text += ". The dowel holes are drawn at the middle of their printed limits.";
    if cell("specs", number, "selection_hole").starts_with("M") { text += " Threads are cosmetic on an approximate tap drill, which is not printed."; }
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let spec = fields.spec.to_string().to_upper();
    let wrong = problem(typ, spec);
    if wrong != "" { refuse("invalid", wrong); }
    let number = typ + "-" + spec;
    let params = #{ part_type: typ, spec: spec };
    let props = #{ part_number: number, material: cell("specs", number, "material"), surface_treatment: cell("specs", number, "coating") };
    props.dowel_holes = "2, " + cell("specs", number, "dowel_hole");
    props.selection_holes = cell("specs", number, "selection_hole");
    props.description = describe(number);
    #{ configuration: spec, parameters: params, properties: props }
}
fn fields(configuration, parameters) { #{ part_type: parameters.part_type, spec: parameters.spec } }
