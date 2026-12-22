// GPA 2GT high torque timing pulleys, A shape, H round hole: MISUMI 2019 US catalog p.1340, one row per tooth count with its list of whole-millimeter bores.
fn is_code(kind, rest) {                // kind: GPA<teeth>GT2; rest: <width>-A-H<bore>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 3 || parts[1] != "A" || !parts[2].starts_with("H") { return false; }
    if table("widths", "GT2" + parts[0], "belt_mm") == () { return false; }
    let bores = table("pulleys", "T" + kind.sub_string(3, kind.len() - 6), "bores_a_h");
    if bores == () { return false; }
    let listed = bores.to_string().split("|");
    listed.contains(parts[2].sub_string(1))
}
fn suggest(kind, rest) {                // the code lacks a hyphen: names every real code with one more; always refuses
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(kind, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = kind + code;
    }
    if last == "" { refuse("invalid", "`" + kind + rest + "` is not a MISUMI GPA 2GT high torque timing pulleys, A shape, H round hole ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", kind + rest + ": did you mean " + names + last + "?");
}
fn resolve(fields) {
    let teeth = fields.teeth.to_string();
    if fields.joined != () { suggest("GPA" + teeth + "GT2", fields.joined.to_upper()); }
    let width = fields.width.to_string();
    let shape = fields.shape.to_string();
    let bore = fields.bore.to_string();
    let page = "1340";
    let name = "GPA" + teeth + "GT2" + width + "-" + shape + "-H" + bore;
    let row = table("pulleys", "T" + teeth, "bores_a_h");
    if row == () {
        let text = name + ": " + teeth + " teeth is not offered (2019 US catalog p." + page + "); offered: ";
        text += "14, 15, 16, 18, 20, 21, 22, 24, 25, 26, 28, 30, 32, 34, 36, 38, 40, 44, 48, 50, 60";
        refuse("invalid", text);
    }
    if shape != "A" {
        let text = name + ": shape " + shape + " is not modeled here; only the A shape (flanged, no hub) is offered";
        text += " (2019 US catalog p." + page + ")";
        refuse("not_modelled", text);
    }
    let listed = "";
    let found = false;
    for item in row.to_string().split("|") {
        if item == bore { found = true; }
        if listed != "" { listed += ", "; }
        listed += item;
    }
    if !found {
        let text = name + ": bore " + bore + " mm is not offered for " + teeth + " teeth (A shape, H round hole, whole millimeters, ";
        text += "2019 US catalog p." + page + "); offered: " + listed;
        refuse("invalid", text);
    }
    let pd = table("pulleys", "T" + teeth, "pd").to_string();
    let od = table("pulleys", "T" + teeth, "od").to_string();
    let belt = table("widths", "GT2" + width, "belt_mm").to_string();
    let part_number = "GPA" + teeth + "GT2" + width + "-A-H" + bore;
    let desc = "MISUMI GPA 2GT high torque timing pulley, A shape, " + teeth + " teeth, pitch 2 mm, belt width " + belt + " mm, bore " + bore;
    desc += " mm H round hole, P.D. " + pd + " mm, O.D. " + od + " mm, 2019 US catalog p." + page;
    desc += ". Printed P.D., O.D., shoulder E, flange F, belt width and bore; the teeth are a plain cylinder at the O.D. and the flange is a straight disc against them (appearance, approximate). https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ teeth: teeth, width: width, bore: fields.bore };
    let props = #{ part_number: part_number, material: "2000 series aluminum alloy, flanges aluminum alloy", surface: "clear anodize", description: desc };
    #{ configuration: "T" + teeth + "GT2" + width, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ teeth: parameters.teeth, width: parameters.width, shape: "A", bore: parameters.bore }
}
