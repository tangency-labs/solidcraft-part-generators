// Catalog tables and labels are cited in sources.toml. One closed keyway on +Z.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl + "/" + row + "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") {
        if c != "" && !"0123456789".contains(c) { return false; }
    }
    true
}
fn larger(a,b) { if a > b { return a; } b }
fn smaller(a,b) { if a < b { return a; } b }
fn number(text, fractional) {
    let p = text.split(".");
    if p.len() > 2 || text == "" { return (); }
    if p.len() == 2 && (!fractional || p[1].len() != 1) { return (); }
    if p[0].len() > 1 && p[0].starts_with("0") { return (); }
    for part in p { if !digits(part) { return (); } }
    parse_float(text)
}
fn shape_message() { "Use L-KA<KA>-A<A>, with F<F>-S<S> before KA for grooved types." }
fn values(rest) {
    let p = rest.split("-");
    let count = 3;
    if true { count = 5; }
    if p.len() < count { refuse("invalid", shape_message()); }
    if p.len() > count { refuse("not_modelled", "Extra keyways and alterations are not modeled."); }
    let labels = ["KA", "A"];
    if true { labels = ["F", "S", "KA", "A"]; }
    let got = [number(p[0], true)];
    for i in 0..labels.len() {
        let label = labels[i];
        let text = p[i+1];
        if !text.starts_with(label) { refuse("invalid", shape_message()); }
        got.push(number(text.sub_string(label.len()), false));
    }
    for v in got {
        if v == () { refuse("invalid", "L takes 0.1 mm steps; keyway and groove positions and A take whole millimeters."); }
    }
    got
}
fn row_problem(typ, key) {
    let why = table("refusals", key, "reason");
    if why != () { return why.to_string(); }
    if table("sizes", key, "D") == () { return "D is not a printed size for this series."; }
    if tnum("types", typ, "accessories") == 1.0 { return "Supplied retaining rings are printed but not modeled; use the type without A."; }
    if tnum("types", typ, "stainless") == 0.0 { return ""; }
    if "h7" == "h9" && key == "6" { return "This diameter is not offered in stainless steel for this series."; }
    if "h7" == "g6" && ["13", "16", "18", "22"].contains(key) { return "This diameter is not offered in stainless steel for this series."; }
    ""
}
fn range_problem(key, v) {
    let length = v[0];
    let at = v[v.len()-2];
    let extent = v[v.len()-1];
    if length < tnum("sizes", key, "l_min") || length > tnum("sizes", key, "l_max") { return "L is outside the printed range for this diameter."; }
    if extent < tnum("sizes", key, "b") || extent > 100.0 { return "A must be at least nominal b and at most 100 mm."; }
    let left = 0.0;
    let right = 0.0;
    if true {
        left = v[1]; right = v[2];
        let least = tnum("sizes", key, "fs_min");
        if left < least || left > 150.0 || right < least || right > 150.0 { return "F and S must lie between the printed minimum and 150 mm."; }
    }
    if at < left || at+extent > length-right { return "The keyway must lie within the printed axial limits."; }
    if at <= larger(left, 0.5) || at+extent >= smaller(length-right, length-0.5) { return "End-open keyways and keyways touching a groove or end bevel are not modeled."; }
    ""
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let key = fields.d.to_string();
    let rest = fields.rest.to_upper();
    let why = row_problem(typ, key);
    if why != "" { refuse("invalid", why); }
    let v = values(rest);
    why = range_problem(key, v);
    if why != "" { refuse("invalid", why); }
    if fields.accessory == true {
        let correct = typ + key + "-" + rest;
        refuse("not_modelled", "Supplied retaining rings are printed but not modeled; use " + correct + ".");
    }
    let params = #{part_type: typ, size_code: key, rest_code: rest, length: v[0]};
    params.key_at = v[v.len()-2];
    params.key_len = v[v.len()-1];
    if true { params.left_inner = v[1]; params.right_inner = v[2]; }
    let text = "MISUMI SFHKRR h7 grooved keyway shafts, MISUMI 2019 US catalog pp.860-861; common details p.853. One closed +Z keyway; chosen root radius (GAP).";
    text += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{part_number: typ+key+"-"+rest, material: table("types",typ,"material"), surface: table("types",typ,"surface"), description: text};
    #{configuration: key, parameters: params, properties: props}
}
fn fields(configuration, parameters) {
    #{part_type: parameters.part_type, d: parse_int(parameters.size_code), rest: parameters.rest_code}
}
