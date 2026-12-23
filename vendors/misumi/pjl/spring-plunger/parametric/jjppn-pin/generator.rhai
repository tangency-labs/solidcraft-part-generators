// MISUMI 2019 US catalog p.1760-1761. The messages are the checker's (src/catalogue.py).
fn bad(text) { refuse("invalid", text); }
fn tip_of(size) {
    let map = #{ "2": "1.5", "3": "2.5", "4": "3.5", "5": "4.5" };
    map[size]
}
fn near_size(wanted) {
    if wanted < 2 { return "2"; }
    if wanted > 5 { return "5"; }
    wanted.to_string()
}
fn resolve(fields) {
    let size = fields.size.to_string();
    let d = fields.tip.to_string();
    let nut = "";
    if fields.nut != () { nut = "-NT" + fields.nut.to_string(); }
    let name = "JJPPN" + size + "-" + d + nut;
    let tip = tip_of(size);
    if tip == () {
        let near = near_size(size.parse_int());
        bad(name + ": M" + size + " is not offered for JJPPN (2019 US catalog p.1760); offered: 2, 3, 4, 5; did you mean JJPPN" + near + "-" + tip_of(near) + "?");
    }
    if d != tip {
        bad(name + ": D is " + tip + " for JJPPN" + size + " (2019 US catalog p.1760); did you mean JJPPN" + size + "-" + tip + "?");
    }
    if nut != "" {
        bad(name + ": the nuts alteration " + nut.sub_string(1) + " is not modeled; the page offers NT1 and NT2 for M2 only (p.1760)");
    }
    let desc = "MISUMI JJPPN micro spring pin M" + size + ", tip D " + d + " mm, pin drawn fully out, spring not drawn, 2019 US p.1760-1761. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: name, material: "SK steel pin and sleeve, polyacetal tip, brass collar", surface: "electroless nickel plating", description: desc };
    #{ configuration: "J" + size, parameters: #{}, properties: props }
}

fn fields(configuration, parameters) {
    #{ size: "4", tip: "3.5" }
}
