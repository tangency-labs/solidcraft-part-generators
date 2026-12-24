// MISUMI 2019 US catalog p.1760-1761. The messages are the checker's (src/catalogue.py).
fn bad(text) { refuse("invalid", text); }
fn strokes(size) {
    let map = #{ "12": [15, 20], "16": [15, 20, 30], "20": [15, 20, 30] };
    map[size]
}
fn listed(values) {
    let out = "";
    for v in values {
        if out != "" { out += ", "; }
        out += v.to_string();
    }
    out
}
fn nearest(wanted, offered) {
    let best = offered[0];
    for v in offered {
        if (v - wanted).abs() < (best - wanted).abs() { best = v; }
    }
    best
}
fn digits(text) {                       // the field also takes letters, which parse_int() cannot read
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn resolve(fields) {
    let kind = fields.kind.to_string().to_upper();
    let size = fields.size.to_string();
    let stroke = fields.stroke.to_string();
    let name = kind + size + "-" + stroke;
    let offered = strokes(size);
    if offered == () {
        bad(name + ": M" + size + " is not offered for " + kind + " (2019 US catalog p.1760-1761); offered: 12, 16, 20");
    }
    let found = false;
    for v in offered {
        if v.to_string() == stroke { found = true; }
    }
    if !found {
        let text = name + ": stroke " + stroke + " is not offered for " + kind + size + " (2019 US catalog p.1760-1761); offered: ";
        text += listed(offered);
        if !digits(stroke) { bad(text); }
        let near = nearest(stroke.parse_int(), offered);
        text += "; did you mean " + kind + size + "-" + near + "?";
        bad(text);
    }
    let desc = "MISUMI " + kind + " spring plunger M" + size + ", stroke " + stroke + " mm, tapped pin end, pin drawn fully out, spring not drawn, 2019 US p.1760-1761. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: name, material: "1045 carbon steel or equivalent", surface: "black oxide body, " + table("types", kind, "pin_surface") + " pin", description: desc };
    #{ configuration: "T" + size + "-" + stroke, parameters: #{}, properties: props }
}

fn fields(configuration, parameters) {
    #{ kind: "PJLTP", size: "16", stroke: "20" }
}
