// Published dimensions from this package's generated tables.
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () {
        let location = tbl + "/" + key + "/" + column;
        refuse("invalid", "a table value the reader needs is missing: " + location + " has no value");
    }
    value
}
fn tnum(tbl, key, column) {
    let value = cell(tbl, key, column);
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn whole(value) {
    if value == "" { return false; }
    if value.len() > 1 && value.starts_with("0") { return false; }
    for c in value.split("") {
        if c != "" && !"0123456789".contains(c) { return false; }
    }
    true
}
fn usage() { "use FSRP0.8-300-200 with the printed size fields and separators" }
fn decode(tail) {
    let p = tail.split("-");
    if p[0].starts_with("A") || p[0].starts_with("B") || p[0].starts_with("V") {
        return "folded and welded types are not modeled; use flat FSRP only";
    }
    if p.len() != 3 { return usage(); }
    [p[0], p[1], p[2]]
}
fn problem(tail) {
    let decoded = decode(tail);
    if type_of(decoded) == "string" { return decoded; }
    let key = decoded[0];
    let length = decoded[1];
    let width = decoded[2];
    if table("sizes", key, "height") == () { return "size combination is not listed on p.1207"; }
    if !whole(length) { return "length must be written as whole millimeters"; }
    let value = parse_float(length);
    let low = tnum("sizes", key, "length_min");
    let high = tnum("sizes", key, "length_max");
    let step = tnum("sizes", key, "length_step");
    if value < low || value > high || value % step != 0.0 {
        return "length is outside the printed range or increment on p.1207";
    }
    if !whole(width) { return "B must be written as whole millimeters"; }
    let b = parse_float(width);
    let limit = tnum("sizes", key, "width_max");
    if value <= tnum("sizes", key, "short_until") { limit = tnum("sizes", key, "width_max_short"); }
    if b < tnum("sizes", key, "width_min") || b > limit {
        return "B is outside the printed range for A on p.1207";
    }
    ""
}
fn message(tail) {
    let wrong = problem(tail);
    if wrong == "" { return ""; }
    if wrong != usage() { return wrong; }
    for i in 1..tail.len() {
        let candidate = tail.sub_string(0, i) + "-";
        candidate += tail.sub_string(i);
        if problem(candidate) == "" { return "missing separator; use " + candidate; }
    }
    wrong
}
fn summary(number) {
    let text = "MISUMI " + number + ", 2019 US catalog p.1207. ";
    text += "One-sided polish is on +Z; protective film and finish are not modeled or checked.";
    text += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    text
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let tail = fields.tail.to_upper();
    let wrong = message(tail);
    if wrong != "" { refuse("invalid", wrong); }
    let decoded = decode(tail);
    let key = decoded[0];
    let length = parse_float(decoded[1]);
    let width = parse_float(decoded[2]);
    let number = typ + "" + tail;
    let params = #{ part_type: typ, tail_code: tail, length: length, width: width };
    let props = #{ part_number: number, material: "304 Stainless Steel", description: summary(number) };
    #{ configuration: key, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, tail: parameters.tail_code }
}
