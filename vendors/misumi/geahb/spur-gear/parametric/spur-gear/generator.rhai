// MISUMI spur gears module 1.5 (GEAHB, GEAB, GEAKB and their BB, BG and S forms): MISUMI 2019 US catalog p.1480 and p.1481.
// One row per number of teeth. The checker's reader (src/catalogue.py) gives the same words.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    // Numeric table cells already carry a number; preserve its runtime type.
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
fn bore_parts(text) {                   // [whole, fraction with its dot or "", "N", "K" or ""]; () when it is not written like that
    let body = text;
    let suffix = "";
    if body.ends_with("N") { suffix = "N"; }
    if body.ends_with("K") { suffix = "K"; }
    if suffix != "" { body = body.sub_string(0, body.len() - 1); }
    let parts = body.split(".");
    if parts.len() > 2 || !counted(parts[0]) || parts[0].len() > 2 { return (); }
    if parts.len() == 1 { return [parts[0], "", suffix]; }
    if !digits(parts[1]) || parts[1].len() > 2 { return (); }
    [parts[0], "." + parts[1], suffix]
}
fn span_keyway(low, high) {
    let text = low.to_string() + "N";
    if low != high { text += " to " + high.to_string() + "N"; }
    text
}
fn span_straight(low, high) {
    let text = low.to_string() + " to ";
    text += high.to_string() + " mm in 1 mm steps";
    if low <= 6 { text += ", and " + table("drawing", "bore_extra", "value").to_string(); }
    text
}
fn head(typ, teeth, width, shape, bore) {
    let name = typ + "1.5-";
    name += teeth + "-";
    name += width + "-";
    if shape != "" { name += shape + "-"; }
    name + bore
}
fn used_shape(teeth, shape) {
    if shape != "" { return shape; }
    if parse_int(teeth) <= 13 { return "K"; }
    "B"
}
// Why the shape is not offered, or "".
fn shape_problem(name, family, teeth, shape) {
    let used = used_shape(teeth, shape);
    let column = "teeth_14_up";
    if parse_int(teeth) <= 13 { column = "teeth_12_13"; }
    let allowed = table("shapes", family, column).to_string().split("|");
    let listed = "";
    let found = false;
    for item in allowed {
        if item == used { found = true; }
        if listed != "" { listed += ", "; }
        listed += item;
    }
    if found { return ""; }
    if family == "tap" && used == "A" {
        let text = name + ": shaft bores with set screws are not available for shape A (2019 US catalog p.1480); write -";
        return text + allowed[0] + "-";
    }
    if family == "keyway" && used == "K" {
        let text = name + ": p.1480 prints both \"Keyway + Tap (Shape B)\" and \"Keyway + Tap Shape B / Shape K\", so a keyway bore ";
        text += "in shape K is not offered";
        if shape == "" {
            text += "; without a shape letter " + teeth;
            text += " teeth are shape K, write -A- for a keyway without a tapped hole";
        }
        return text;
    }
    let text = name + ": shape " + used;
    text += " is not selectable with " + teeth;
    text += " teeth (2019 US catalog p.1480); selectable: ";
    text + listed
}
fn keyway_problem(name, teeth, shape, parts) {
    let low = tnum("sizes", teeth, "keyway_min").to_int();
    let high = tnum("sizes", teeth, "keyway_max").to_int();
    let whole = parts[0];
    let fraction = parts[1];
    let suffix = parts[2];
    if suffix == "" {
        let text = name + ": a keyway bore is written with N (2019 US catalog p.1480)";
        let near = fraction == "" && parse_int(whole) >= low;
        near = near && parse_int(whole) <= high;
        if near && table("keyways", whole + "N", "P") != () {
            text += "; write " + whole;
            return text + "N";
        }
        text += "; printed for " + teeth;
        return text + " teeth: " + span_keyway(low, high);
    }
    let size = whole + fraction;
    size += suffix;
    if size == "9N" { return name + ": the keyway table has no 9 mm row, so bore 9N has no printed keyway size"; }
    let printed = table("keyways", size, "P") != ();
    if printed {
        let diameter = tnum("keyways", size, "P").to_int();
        printed = diameter >= low && diameter <= high;
    }
    if !printed {
        let text = name + ": keyway bore " + size;
        text += " is not offered with " + teeth;
        text += " teeth; printed (2019 US catalog p.1480): ";
        return text + span_keyway(low, high);
    }
    if size == "10K" && shape == "A" {
        return name + ": 10K is printed for Keyway + Tap only (2019 US catalog p.1480); with shape A write 10N";
    }
    ""
}
fn straight_problem(name, teeth, bore, parts) {
    let low = tnum("sizes", teeth, "straight_min").to_int();
    let high = tnum("sizes", teeth, "straight_max").to_int();
    if parts[2] != "" {
        let text = name + ": a straight bore is written without N or K (2019 US catalog p.1480); printed for ";
        text += teeth + " teeth: ";
        return text + span_straight(low, high);
    }
    let written = parts[0] + parts[1];
    if written == table("drawing", "bore_extra", "value").to_string() && low <= 6 { return ""; }
    if parts[1] == "" && parse_int(parts[0]) >= low && parse_int(parts[0]) <= high { return ""; }
    let text = name + ": bore " + bore;
    text += " mm is not offered with " + teeth;
    text += " teeth; printed (2019 US catalog p.1480): ";
    text + span_straight(low, high)
}
fn problem(typ, teeth, width, shape, bore) {
    let name = head(typ, teeth, width, shape, bore);
    let offered = table("lists", "offered", "items").to_string();
    if table("sizes", teeth, "listed") == () {
        let text = name + ": " + teeth;
        text += " teeth is not in the dimension table (2019 US catalog p.1480); offered: ";
        return text + offered;
    }
    if table("sizes", teeth, "listed") != "yes" {
        let text = name + ": p.1480 has a row for " + teeth;
        text += " teeth but Available Types on p.1481 has none, so it is not offered; offered: ";
        return text + offered;
    }
    let face = table("drawing", "B", "value").to_string();
    if width != face {
        let text = name + ": the face width B is " + face;
        return text + " mm (2019 US catalog p.1480)";
    }
    if table("types", typ, "is_stainless") == "yes" && table("sizes", teeth, "stainless") != "yes" {
        let text = name + ": " + typ;
        text += " is not available with " + teeth;
        text += " teeth (2019 US catalog p.1480 and p.1481); ";
        return text + table("types", typ, "carbon_type") + " in carbon steel is";
    }
    let family = table("types", typ, "family").to_string();
    let wrong = shape_problem(name, family, teeth, shape);
    if wrong != "" { return wrong; }
    let parts = bore_parts(bore);
    if family == "keyway" { return keyway_problem(name, teeth, used_shape(teeth, shape), parts); }
    straight_problem(name, teeth, bore, parts)
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let teeth = fields.teeth_code.to_string();
    let width = fields.width_code.to_string();
    let bore = fields.bore_code.to_string().to_upper();
    let shape = "";
    if fields.shape != () { shape = fields.shape.to_string().to_upper(); }
    if !counted(teeth) || !counted(width) || bore_parts(bore) == () {
        let text = "`" + head(typ, teeth, width, shape, bore);
        refuse("invalid", text + "` is not a MISUMI GEAHB, GEAB and GEAKB spur gears module 1.5 ordering code");
    }
    let wrong = problem(typ, teeth, width, shape, bore);
    if wrong != "" { refuse("invalid", wrong); }

    let used = used_shape(teeth, shape);
    let family = table("types", typ, "family").to_string();
    let keyed = family == "keyway";
    let diameter = 0.0;
    let key_b = tnum("keyways", "10K", "b");
    let key_t = tnum("keyways", "10K", "t");
    if keyed {
        diameter = tnum("keyways", bore, "P");
        key_b = tnum("keyways", bore, "b");
        key_t = tnum("keyways", bore, "t");
    } else {
        diameter = parse_float(bore);
    }
    let size = tnum("sizes", teeth, "M").to_int();
    let screw = 0;
    if used != "A" && family != "straight" { screw = size; }
    let hub_on = 1;
    if used == "A" { hub_on = 0; }
    let key_on = 0;
    if keyed { key_on = 1; }
    let number = head(typ, teeth, width, used, bore);
    let desc = "MISUMI " + number + " spur gear, module 1.5, pressure angle 20 degrees, 2019 US catalog p.1480. ";
    desc += "The flank is the involute without backlash; root fillet, undercut and chamfers are not modeled.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ bore: diameter, pilot: tnum("threads", size.to_string(), "pilot"), screw_m: screw, hub_on: hub_on, key_on: key_on,
                    key_b: key_b, key_t: key_t };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"),
                   teeth: parse_int(teeth), description: desc };
    if screw > 0 { props.set_screw = "M" + screw + ", " + table("types", typ, "set_screw"); }
    #{ configuration: teeth, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let typ = "GEAB";
    let shape = "B";
    if parameters.screw_m == 0 { typ = "GEAHB"; }
    if parameters.hub_on == 0 { shape = "A"; }
    let bore = parameters.bore.to_int().to_string();
    if parameters.key_on == 1 { typ = "GEAKB"; bore += "N"; }
    if parameters.hub_on == 1 && parse_int(configuration) <= 13 { shape = "K"; }
    #{ part_type: typ, teeth_code: configuration, width_code: "15", shape: shape, bore_code: bore }
}
