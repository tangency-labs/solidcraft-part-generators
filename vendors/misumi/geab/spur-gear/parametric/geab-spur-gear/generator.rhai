// MISUMI spur gears module 0.8 (GEAHB, GEAB and their BN, BB, BG and BS forms): MISUMI 2019 US catalog p.1474 and p.1475.
// One row per number of teeth. The checker's reader (src/catalogue.py) gives the same words.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn counted(text) {                      // 1 to 999 without a leading zero
    digits(text) && text.len() <= 3 && !text.starts_with("0")
}
fn is_bore(text) {                      // 1 to 99, or with one or two decimals
    let parts = text.split(".");
    if parts.len() > 2 || !counted(parts[0]) || parts[0].len() > 2 { return false; }
    if parts.len() == 1 { return true; }
    digits(parts[1]) && parts[1].len() <= 2
}
fn listed(text, joint) {                // "5|7" with " or ": 5 or 7
    let out = "";
    for item in text.split("|") {
        if out != "" { out += joint; }
        out += item;
    }
    out
}
fn cite(teeth) { " (2019 US catalog p." + table("sizes", teeth, "page").to_string() + ")" }
fn head(typ, teeth, width, shape, bore) {
    let name = typ + "0.8-";
    name += teeth + "-";
    name += width + "-";
    if shape != "" { name += shape + "-"; }
    name + bore
}
fn used_shape(teeth, shape) {
    if shape != "" { return shape; }
    table("sizes", teeth, "default_shape").to_string()
}
// Why the type is not offered with this number of teeth, or "".
fn type_problem(name, typ, teeth) {
    if table("types", typ, "family") == "tap" && table("sizes", teeth, "l2") == () {
        let text = name + ": the place l2 of the tapped hole is not printed for " + teeth;
        text += " teeth" + cite(teeth);
        text += ", so the tapped types are not modeled there; ";
        return text + table("types", typ, "straight_type") + " without the tapped hole is";
    }
    if table("types", typ, "is_brass") == "yes" && table("sizes", teeth, "brass") != "yes" {
        let text = name + ": the page prints a dash for brass with " + teeth;
        text += " teeth" + cite(teeth);
        text += ", so " + typ;
        text += " is not offered; ";
        return text + table("types", typ, "steel_type") + " in carbon steel is";
    }
    ""
}
fn shape_problem(name, family, teeth, shape) {
    let used = used_shape(teeth, shape);
    if used == "none" {
        let text = name + ": no gear shape is written, and the page prints a default for 12 to 50 teeth only";
        return text + cite(teeth) + "; write -A- or -B-";
    }
    let shapes = table("sizes", teeth, "shapes").to_string();
    if family == "tap" && used == "A" {
        let right = "B";
        if shapes == "K" { right = "K"; }
        let text = name + ": shaft bores with set screws are not available for shape A";
        text += cite(teeth) + "; write -";
        return text + right + "-";
    }
    if used in shapes.split("|") { return ""; }
    if family == "tap" { shapes = shapes.split("|")[shapes.split("|").len() - 1]; }
    let text = name + ": shape " + used;
    text += " is not selectable with " + teeth;
    text += " teeth" + cite(teeth);
    text + "; selectable: " + listed(shapes, ", ")
}
fn bore_problem(name, teeth, bore) {
    let low = tnum("sizes", teeth, "bore_min").to_int();
    let high = tnum("sizes", teeth, "bore_max").to_int();
    let extra = table("sizes", teeth, "bore_635") == "yes";
    let special = table("drawing", "bore_extra", "value").to_string();
    if extra && bore == special { return ""; }
    if !bore.contains(".") && parse_int(bore) >= low && parse_int(bore) <= high { return ""; }
    let text = name + ": bore " + bore;
    text += " mm is not offered with " + teeth;
    text += " teeth; printed" + cite(teeth);
    text += ": " + low.to_string();
    text += " to " + high.to_string();
    text += " mm in 1 mm steps";
    if extra { text += ", and " + special; }
    text
}
fn problem(typ, teeth, width, shape, bore) {
    let name = head(typ, teeth, width, shape, bore);
    if table("sizes", teeth, "page") == () {
        let text = name + ": " + teeth;
        text += " teeth is not in the dimension table (2019 US catalog p.1474 and p.1475); offered: ";
        return text + table("lists", "offered", "items").to_string();
    }
    let wrong = type_problem(name, typ, teeth);
    if wrong != "" { return wrong; }
    let widths = table("sizes", teeth, "widths").to_string();
    if !(width in widths.split("|")) {
        let text = name + ": the face width B is " + listed(widths, " or ");
        text += " mm with " + teeth;
        return text + " teeth" + cite(teeth);
    }
    let family = table("types", typ, "family").to_string();
    wrong = shape_problem(name, family, teeth, shape);
    if wrong != "" { return wrong; }
    bore_problem(name, teeth, bore)
}
fn description(number, page) {
    let desc = "MISUMI " + number + " spur gear, module 0.8, pressure angle 20 degrees, 2019 US catalog p.";
    desc += page + ". The flank is the involute without backlash; ";
    desc += "root fillet, undercut and chamfers are not modeled.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let teeth = fields.teeth_code.to_string();
    let width = fields.width_code.to_string();
    let bore = fields.bore_code.to_string();
    let shape = "";
    if fields.shape != () { shape = fields.shape.to_string().to_upper(); }
    let extra = "";
    if fields.extra != () { extra = fields.extra.to_string().to_upper(); }
    if !counted(teeth) || !counted(width) || !is_bore(bore) {
        let text = "`" + head(typ, teeth, width, shape, bore);
        if extra != "" { text += "-" + extra; }
        refuse("invalid", text + "` is not a MISUMI GEAHB and GEAB spur gears module 0.8 ordering code");
    }
    let wrong = problem(typ, teeth, width, shape, bore);
    if wrong != "" { refuse("invalid", wrong); }
    if extra != "" {
        let text = head(typ, teeth, width, shape, bore);
        let whole = text + "-" + extra;
        refuse("not_modelled", whole + ": alterations are not modeled; write " + text);
    }

    let used = used_shape(teeth, shape);
    let hub_on = 1;
    if used == "A" { hub_on = 0; }
    let screw = 0;
    let off = 3.0;
    let pilot = 2.5;
    if table("types", typ, "family") == "tap" {
        screw = table("sizes", teeth, "M").to_int();
        off = table("sizes", teeth, "l2").to_float();
        pilot = tnum("threads", screw.to_string(), "pilot");
    }
    let number = head(typ, teeth, width, used, bore);
    let params = #{ bore: parse_float(bore), face_b: parse_float(width), hub_on: hub_on, screw_m: screw, hub_off: off, pilot: pilot };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"),
                   teeth: parse_int(teeth), description: description(number, table("sizes", teeth, "page").to_string()) };
    if screw > 0 { props.set_screw = "M" + screw + ", " + table("types", typ, "set_screw"); }
    #{ configuration: teeth, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let typ = "GEABN";
    if parameters.screw_m == 0 { typ = "GEAHBN"; }
    let shape = "B";
    if parse_int(configuration) <= 15 { shape = "K"; }
    if parameters.hub_on == 0 { shape = "A"; }
    let bore = parameters.bore.to_int().to_string();
    if parameters.bore > 6.3 && parameters.bore < 6.4 { bore = "6.35"; }
    let width = parameters.face_b.to_int().to_string();
    #{ part_type: typ, teeth_code: configuration, width_code: width, shape: shape, bore_code: bore }
}
