// MISUMI ALB L wide blocks: 2019 US catalog pp.1892-1894. One configuration row per printed metric specification.
// The words of every refusal are the checker's (src/catalogue.py).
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
// Why the block is not made, or "" when it is. The template reads only the specifications the three pages print.
fn problem(number) {
    let reason = table("refused", number, "reason");
    if reason == () { return ""; }
    let text = number + ": " + reason;
    text + " (2019 US catalog p." + cell("refused", number, "page") + ")"
}
fn describe(number) {
    let text = "MISUMI " + number + " L wide block, " + cell("specs", number, "holes");
    text += ", " + cell("specs", number, "size");
    text += ", 2019 US catalog p." + cell("specs", number, "page");
    text += ". The dowel holes are drawn at the middle of their printed limits. Threads are cosmetic on an approximate tap drill, which is not printed.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let spec = fields.spec.to_string().to_upper();
    let number = typ + spec;
    let wrong = problem(number);
    if wrong != "" { refuse("invalid", wrong); }
    let params = #{ part_type: typ, spec: spec };
    let props = #{ part_number: number, material: cell("specs", number, "material"), surface_treatment: cell("specs", number, "coating") };
    props.base_holes = cell("specs", number, "base_hole");
    props.base_dowel_holes = "2, " + cell("specs", number, "base_dowel");
    props.upright_holes = cell("specs", number, "upright_hole");
    props.upright_dowel_holes = "2, " + cell("specs", number, "upright_dowel");
    props.description = describe(number);
    #{ configuration: spec, parameters: params, properties: props }
}
fn fields(configuration, parameters) { #{ part_type: parameters.part_type, spec: parameters.spec } }
