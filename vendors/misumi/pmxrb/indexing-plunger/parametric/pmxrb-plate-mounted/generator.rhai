// MISUMI PXSP and PXSPL plate mounted indexing plungers: MISUMI 2019 US catalog p.1771. The messages are the checker's (src/catalogue.py).
fn digits(text) {                          // a text field also takes letters, so the shape is checked here
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn strange(name) { refuse("invalid", "`" + name + "` is not a MISUMI PXSP and PXSPL plate mounted indexing plungers ordering code"); }
fn props(typ, name, size, page, what) {
    let desc = "MISUMI " + name + " " + what;
    desc += ", 2019 US catalog p." + page + ". ";
    desc += "Pin drawn fully out. Spring load " + table("sizes", size, "load_min").to_string();
    desc += " to " + table("sizes", size, "load_max").to_string() + " N. ";
    desc += "Collar round, knob contour and catch piece length and height are scaled from the drawing (approximate). https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    #{ part_number: name, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc }
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size.to_string();
    let name = typ + size;
    if !digits(size) { strange(name.to_upper()); }
    let pin = table("sizes", typ, "b").to_string();
    if size != pin {
        let text = name + ": B " + size + " is not offered for ";
        text += typ + " (2019 US catalog p.1771); offered: ";
        text += pin + "; did you mean ";
        refuse("invalid", text + typ + pin + "?");
    }
    let what = "plate mounted indexing plunger, plate on the right";
    if typ == "PXSPL" { what = "plate mounted indexing plunger, plate on the left"; }
    what += " seen from the knob with the pin down";
    #{ configuration: typ, parameters: #{}, properties: props(typ, name, typ, "1771", what) }
}

fn fields(configuration, parameters) {
    #{ part_type: configuration, size: table("sizes", configuration, "b").to_string() }
}
