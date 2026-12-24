// MISUMI ARL rough locators, L-shaped, bent away from the foot: 2019 US catalog p.1935. One configuration row per printed size; case hardening does not change the shape.
// The words and the order of every refusal are the checker's (src/catalogue.py).
fn design() { "outside" }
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
fn head_of(spec) {                      // the digits a specification starts with
    let head = "";
    for c in spec.split("") {
        if c == "" { continue; }
        if !("0123456789".contains(c)) { return head; }
        head += c;
    }
    head
}
fn letters(text) {
    for c in text.split("") { if c != "" && !("ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(c)) { return false; } }
    true
}
fn padded(digits) {                     // the printed numbers have three digits: 75R is 075R
    let text = digits;
    while text.starts_with("0") { text = text.sub_string(1); }
    while text.len() < 3 { text = "0" + text; }
    text
}
fn printed(number) { table("specs", number, "page") != () }
fn unread(number) { "`" + number + "` is not a MISUMI ARL rough locator ordering code" }
fn hint(typ, number, head, tail) {
    let near = typ + "-" + padded(head) + tail;
    if near != number && printed(near) { return "; did you mean " + near + "?"; }
    if tail == "" && printed(near + "R") { return "; did you mean " + near + "R or " + near + "L?"; }
    ""
}
// Why the catalog does not offer the code, or "" when it does.
fn problem(typ, spec) {
    let number = typ + "-" + spec;
    let head = head_of(spec);
    let tail = spec.sub_string(head.len());
    if head == "" || tail.len() > 2 || !letters(tail) { return unread(number); }
    if printed(number) { return ""; }
    let reason = table("refused", number, "reason");
    if reason != () {
        let said = number + ": " + reason;
        return said + " (2019 US catalog p." + cell("refused", number, "page") + ")";
    }
    let text = number + ": specification " + spec;
    text += " is not printed (2019 US catalog pp.1931-1936)";
    text + hint(typ, number, head, tail)
}
fn describe(number) {
    let text = "MISUMI " + number + " rough locator, " + cell("specs", number, "form");
    text += ", A " + cell("specs", number, "A") + " mm";
    text += ", 2019 US catalog p." + cell("specs", number, "page");
    text += ". The thickness and the slot width are drawn at the middle of their printed limits; the 60.0 of the slot is read between the centers of its ends.";
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let spec = fields.spec.to_string().to_upper();
    let wrong = problem(typ, spec);
    if wrong != "" { refuse("invalid", wrong); }
    let number = typ + "-" + spec;
    if cell("specs", number, "shape") != design() { refuse("invalid", unread(number)); }
    let params = #{ part_type: typ, spec: spec };
    let props = #{ part_number: number, material: cell("specs", number, "material"), heat_treatment: cell("specs", number, "finish") };
    props.thickness = cell("specs", number, "thickness");
    props.slot = cell("specs", number, "slot");
    props.description = describe(number);
    #{ configuration: cell("specs", number, "row"), parameters: params, properties: props }
}
fn fields(configuration, parameters) { #{ part_type: parameters.part_type, spec: parameters.spec } }
