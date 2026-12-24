// MISUMI ACH6 slotted shims: 2019 US catalog p.1899. One configuration row per printed thickness.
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
fn unread(number) { "`" + number + "` is not a MISUMI ACH6 slotted shim ordering code" }
fn spec_of(fields) {                    // the specification with its ending, 6-KIT
    let spec = fields.spec.to_string();
    if fields.tail != () { spec += "-" + fields.tail.to_string(); }
    spec.to_upper()
}
// Why the catalog does not offer the code, or "" when it does.
fn problem(typ, spec) {
    let number = typ + spec;
    let head = spec;
    if spec.ends_with("-KIT") { head = spec.sub_string(0, spec.len() - 4); }
    if !digits(head) { return unread(number); }
    if table("specs", number, "page") != () { return ""; }
    let reason = table("refused", number, "reason");
    if reason != () {
        let said = number + ": " + reason;
        return said + " (2019 US catalog p." + cell("refused", number, "page") + ")";
    }
    let text = number + ": specification " + spec;
    text + " is not printed; the page has 602, 605, 610 and 620 (2019 US catalog p.1899)"
}
fn describe(number) {
    let text = "MISUMI " + number + " slotted shim, 110 x 110 mm, thickness " + cell("specs", number, "thickness");
    text += ", two slots 10.6 mm wide, 2019 US catalog p." + cell("specs", number, "page");
    text + ". https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let spec = spec_of(fields);
    let wrong = problem(typ, spec);
    if wrong != "" { refuse("invalid", wrong); }
    let number = typ + spec;
    let params = #{ part_type: typ, spec: spec };
    let props = #{ part_number: number, material: "SAE 1010 cold rolled steel", surface: cell("specs", number, "finish") };
    props.thickness = cell("specs", number, "thickness");
    props.description = describe(number);
    #{ configuration: spec, parameters: params, properties: props }
}
fn fields(configuration, parameters) { #{ part_type: parameters.part_type, spec: parameters.spec } }
