// MSSRN: MISUMI 2019 US catalog p.851. The checker gives the same words (src/catalogue.py).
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
    let name = "MSSRN" + size;
    if rest != () { name += "-" + rest; }
    if !digits(size) { return "`" + name + "` is not a MISUMI miniature slide screw ordering code"; }    // another type's letter
    if table("sizes", size, "d") == () {
        let text = name + ": size " + size + " (D and lead) is not listed " + page();
        return text + "; listed: " + spelled(table("lists", "sizes", "items"));
    }
    if rest != () {
        let text = name + ": the nut alone takes no length or other field; did you mean MSSRN";
        return text + size + "? " + page();
    }
    ""
}
fn resolve(fields) {
    let size = fields.size_code.to_string();
    let rest = ();
    if fields.rest != () { rest = fields.rest.to_string().to_upper(); }
    let wrong = problem(size, rest);
    if wrong != "" {
        if wrong.contains("is not modeled") { refuse("not_modelled", wrong); }
        refuse("invalid", wrong);
    }
    let code = "MSSRN" + size;
    let params = #{ size_code: size };
    let desc = "MISUMI " + code + " resin slide screw nut, 2019 US catalog p.851. The nut thread is not modeled.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let lead = table("sizes", size, "lead").to_string() + " mm, " + table("sizes", size, "starts").to_string() + " start(s), right hand";
    let props = #{ part_number: code, material: "special resin (PPS base)", lead: lead, description: desc };
    #{ configuration: table("sizes", size, "d").to_string(), parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ size_code: parameters.size_code }
}
