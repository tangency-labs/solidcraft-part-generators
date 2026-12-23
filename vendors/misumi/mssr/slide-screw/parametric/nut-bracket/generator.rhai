// MSSRH nut bracket: MISUMI 2019 US catalog p.851. The checker gives the same words (src/catalogue.py).
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn page() { "(2019 US catalog p.851)" }
fn problem(size, rest) {
    let name = "MSSRH" + size;
    if rest != () { name += "-" + rest; }
    if !digits(size) { return "`" + name + "` is not a MISUMI miniature slide screw ordering code"; }
    if table("bracket", size, "key") == () {
        let text = name + ": bracket No. " + size + " is not listed " + page();
        return text + "; listed: " + spelled(table("lists", "sizes", "items"));
    }
    if rest != () {
        let text = name + ": the bracket has no further field; did you mean MSSRH";
        return text + size + "? " + page();
    }
    ""
}
fn resolve(fields) {
    let size = fields.size_code.to_string();
    let rest = ();
    if fields.rest != () { rest = fields.rest.to_string().to_upper(); }
    let wrong = problem(size, rest);
    if wrong != "" { refuse("invalid", wrong); }
    let code = "MSSRH" + size;
    let desc = "MISUMI " + code + " nut bracket for slide screw nuts, 2019 US catalog p.851. The bore axis height is scaled from the drawing, not printed.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: code, material: "1045 carbon steel or equivalent", surface: "electroless nickel plating", description: desc };
    #{ configuration: size, parameters: #{ size_code: size }, properties: props }
}
fn fields(configuration, parameters) {
    #{ size_code: parameters.size_code }
}
