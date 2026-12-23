// MISUMI roller chain sprockets 25B and 35B: 2019 US catalog p.1512 and p.1513. One row per printed type and number of teeth.
// The checker's reader (src/catalogue.py) gives the same words.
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
fn cell(tbl, row, col) {                // the cell as a text, "" when it is empty
    let value = table(tbl, row, col);
    if value == () { return ""; }
    value.to_string()
}
fn counted(text) {                      // 1 to 999 without a leading zero
    if text == "" || text.len() > 3 || text.starts_with("0") { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn bore_written(text) {                 // 10 or 10K
    let body = text;
    if body.ends_with("K") { body = body.sub_string(0, body.len() - 1); }
    counted(body)
}
fn spec_written(text) {
    text.len() == 1 && "ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(text)
}
fn offered(key, bore) {
    let found = false;
    for item in cell("sizes", key, "n_bores").split("|") { if item == bore { found = true; } }
    found
}
fn spelled(items) {
    let text = "";
    for item in items.split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn conflict_problem(name, typ, teeth, spec, bore, page) {
    let key = typ + teeth;
    let text = name + ": the page prints two pitch diameters Dp for " + teeth;
    text += " teeth, " + cell("conflicts", key, "printed");
    text += " for " + typ + " and ";
    text += cell("conflicts", key, "other") + " for B" + typ;
    text += ", so " + key + " is not made ";
    text += page;
    if spec == "N" && offered(key, bore) { text += "; B" + name + " (black oxide) is"; }
    text
}
fn pilot_problem(name, typ, teeth, bore, page) {
    let key = typ + teeth;
    let pilot = cell("sizes", key, "s_bore");
    if pilot == "" {
        let near = typ.sub_string(1) + teeth;
        let text = name + ": " + typ;
        text += " is not offered with the pilot bore S " + page;
        if table("conflicts", near, "printed") != () { return text; }
        text += "; " + near + "-S-";
        return text + cell("sizes", near, "s_bore") + " (no black oxide) is";
    }
    if bore == pilot { return ""; }
    let text = name + ": the pilot bore S of " + key;
    text += " is " + pilot + " mm ";
    text += page + "; write " + key;
    text += "-S-" + pilot;
    if offered(key, bore) {
        text += ", or " + key + "-N-";
        text += bore + " for the bore with keyway";
    }
    text
}
fn keyed_problem(name, key, bore, page) {
    if offered(key, bore) { return ""; }
    let text = name + ": bore " + bore;
    text += " is not offered as N for " + key + " ";
    text += page + "; printed: ";
    text += spelled(cell("sizes", key, "n_bores"));
    let pilot = cell("sizes", key, "s_bore");
    if bore == pilot { text += "; the pilot bore is " + key + "-S-" + pilot; }
    text
}
// Why the catalog does not offer the code, or "" when it does.
fn problem(typ, teeth, spec, bore) {
    let page = "(2019 US catalog p." + cell("types", typ, "page") + ")";
    let key = typ + teeth;
    let name = key + "-" + spec;
    name += "-" + bore;
    if spec != "S" && spec != "N" {
        let text = name + ": bore specification " + spec;
        text += " is not printed " + page;
        return text + "; write S (pilot bore) or N (keyway and two tapped holes)";
    }
    if table("sizes", key, "Do") == () {
        let text = name + ": " + typ;
        text += " with " + teeth + " teeth is not listed ";
        text += page + "; listed: ";
        return text + cell("lists", typ, "items");
    }
    if table("conflicts", key, "printed") != () { return conflict_problem(name, typ, teeth, spec, bore, page); }
    if spec == "S" { return pilot_problem(name, typ, teeth, bore, page); }
    keyed_problem(name, key, bore, page)
}
fn is_code(typ, rest) {                 // rest: <teeth>-<S or N>-<bore>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 3 { return false; }
    if !counted(parts[0]) || !spec_written(parts[1]) || !bore_written(parts[2]) { return false; }
    problem(typ, parts[0], parts[1], parts[2]) == ""
}
fn suggest(typ, rest) {                 // the code lacks a hyphen: names every real code with one more; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { refuse("invalid", "`" + typ + rest + "` is not a MISUMI roller chain sprockets 25B and 35B ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn screw_size(typ, teeth, bore) {
    let series = cell("types", typ, "series");
    let odd = series + "-" + teeth;
    odd += "-" + bore;
    if table("bore_exceptions", odd, "M") != () { return tnum("bore_exceptions", odd, "M").to_int(); }
    tnum("bores", series + "-" + bore, "M").to_int()
}
fn describe(number, key, page) {
    let desc = "MISUMI " + number + " roller chain sprocket, 2019 US catalog p.";
    desc += page + ". Pitch diameter Dp " + cell("sizes", key, "Dp");
    desc += " mm, outside diameter Do " + cell("sizes", key, "Do");
    desc += " mm. The tooth form is not printed and is drawn approximately; the taper of the tooth tips and the rounded hub edge are not modeled.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, fields.joined.to_upper()); }
    let teeth = fields.teeth_code.to_string();
    let spec = fields.spec.to_string().to_upper();
    let bore = fields.bore_code.to_string().to_upper();
    if !counted(teeth) || !spec_written(spec) || !bore_written(bore) {
        let rest = teeth + "-" + spec;
        rest += "-" + bore;
        suggest(typ, rest);
    }
    let wrong = problem(typ, teeth, spec, bore);
    if wrong != "" { refuse("invalid", wrong); }

    let key = typ + teeth;
    let number = key + "-" + spec;
    number += "-" + bore;
    // An S bore has no keyway and no tapped holes: these are the sizes of the smallest N bore, and their features are off.
    let size = cell("types", typ, "series") + "-10";
    let screw = 0;
    let key_on = 0;
    let tap_row = "4";
    let bore_text = "pilot bore " + bore + " mm (S)";
    if spec == "N" {
        size = cell("types", typ, "series") + "-" + bore;
        screw = screw_size(typ, teeth, bore);
        key_on = 1;
        tap_row = screw.to_string();
        bore_text = cell("bores", size, "D") + " mm H7 with New JIS keyway " + cell("bores", size, "b2");
        bore_text += " x " + cell("bores", size, "t2") + " mm (N)";
    }
    let diameter = parse_float(bore.split("K")[0]);          // the printed bore: problem() found it in the table
    let params = #{ bore: diameter, key_on: key_on, key_b: tnum("bores", size, "b2"), key_t: tnum("bores", size, "t2"),
                    screw_m: screw, pilot: tnum("threads", tap_row, "pilot") };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"),
                   shaft_bore: bore_text, printed_mass: cell("sizes", key, "mass") + " g",
                   description: describe(number, key, cell("types", typ, "page")) };
    if screw > 0 { props.tapped_holes = "2 x M" + screw + ", 120 degrees apart"; }
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let parts = configuration.split("5B");
    let spec = "S";
    let bore = parameters.bore.to_int().to_string();
    if parameters.key_on == 1 { spec = "N"; }
    if spec == "N" && bore == "10" && parameters.key_b > 3.5 { bore = "10K"; }
    #{ part_type: parts[0] + "5B", teeth_code: parts[1], spec: spec, bore_code: bore }
}
