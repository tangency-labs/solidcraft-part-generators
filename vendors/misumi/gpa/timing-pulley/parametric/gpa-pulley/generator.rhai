// GPA 2GT high torque timing pulleys, A shape, H round hole: MISUMI 2019 US catalog p.1340, one row per tooth count with its list of whole-millimeter bores.
fn resolve(fields) {
    let teeth = fields.teeth.to_string();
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
    desc += ". Printed P.D., O.D., body E, flange F, belt width and bore; the teeth are a plain cylinder at the O.D. and the flange rim is straight (appearance, approximate). https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ teeth: teeth, width: width, bore: fields.bore };
    let props = #{ part_number: part_number, material: "2000 series aluminum alloy, flanges aluminum alloy", surface: "clear anodize", description: desc };
    #{ configuration: "T" + teeth + "GT2" + width, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ teeth: parameters.teeth, width: parameters.width, shape: "A", bore: parameters.bore }
}
