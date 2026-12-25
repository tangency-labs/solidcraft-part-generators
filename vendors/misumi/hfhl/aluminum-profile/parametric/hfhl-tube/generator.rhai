// MISUMI aluminum rectangular tubes HFHQ, 2019 US catalog p.2885. The checker gives the same words (src/catalogue.py).
fn planes() { ["X", "Y", "Z", "Q"] }              // the machining planes the page prints for this shape, in its order
fn cell(name, row, column) {            // a table value as text
    let value = table(name, row, column);
    if value == () {
        let place = name + "/" + row;
        place += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + place);
    }
    value.to_string()
}
fn listed(items, wanted) {
    for item in items.split("|") { if item == wanted { return true; } }
    false
}
fn spelled(items) {
    let text = "";
    for item in items.split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn whole(text) {                        // a printed whole number of at most four digits; -1 when it is written in another way
    if text == "" || text.len() > 4 || text.starts_with("0") { return -1; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return -1; } }
    parse_int(text)
}
fn letter(text, at) { "ABCDEFGHIJKLMNOPQRSTUVWXYZ".contains(text.sub_string(at, 1)) }
fn read_hole(text) {                    // XA42; () when it is written in another way
    if text.len() < 3 || !letter(text, 0) || !letter(text, 1) { return (); }
    let place = whole(text.sub_string(2));
    if place < 0 { return (); }
    #{ plane: text.sub_string(0, 1), letter: text.sub_string(1, 1), place: place }
}
fn read_code(rest) {                    // AB-T-L or AB-T-L-N-holes; () when it is written in another way
    let parts = rest.split("-");
    if parts.len() < 3 || parts.len() == 4 || whole(parts[2]) < 0 { return (); }
    let out = #{ size: parts[0], wall: parts[1], length: whole(parts[2]), screw: 0, holes: [] };
    if parts.len() == 3 { return out; }
    if !parts[3].starts_with("N") { return (); }
    out.screw = whole(parts[3].sub_string(1));
    if out.screw < 0 { return (); }
    let at = 4;
    while at < parts.len() {
        let hole = read_hole(parts[at]);
        if hole == () { return (); }
        out.holes.push(hole);
        at += 1;
    }
    out
}
fn place_of(items, wanted) {            // the position of an entry, -1 when it is not there
    let at = 0;
    for item in items {
        if item == wanted { return at; }
        at += 1;
    }
    -1
}
fn joined(items) {
    let text = "";
    for item in items {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn half(value) {                        // value / 2 as it is written: 6.5, 7
    let text = (value / 2).to_string();
    if value % 2 == 1 { text += ".5"; }
    text
}
fn end_problem(hole, screw, length) {
    let name = hole.plane + hole.letter + " " + hole.place.to_string();
    let need = 10 + screw;
    if 2 * hole.place >= need && 2 * (length - hole.place) >= need { return ""; }
    name + " is closer to an end than 5 + N/2 = " + half(need) + " mm"
}
fn pair_problem(last, hole, screw) {    // two holes of one plane
    let one = last.plane + last.letter;
    let two = hole.plane + hole.letter;
    if hole.place <= last.place { return two + " must be larger than " + one + ", as drawn"; }
    let apart = parse_float((hole.place - last.place).to_string());
    if apart > parse_float(cell("holes", "N" + screw.to_string(), "d")) { return ""; }
    "the holes " + one + " and " + two + " would run into each other"
}
fn unprinted_plane(typ, plane) {
    let text = "plane " + plane;
    text += " is not printed for " + typ;
    text + ", printed: " + joined(planes())
}
fn order_problem(typ, last, hole) {
    let plane = place_of(planes(), hole.plane);
    if plane < 0 { return unprinted_plane(typ, hole.plane); }
    let at = place_of(["A", "B", "C", "D", "E"], hole.letter);
    if at < 0 { return "one plane takes up to five holes, A to E"; }
    let before = -1;
    let wanted = 0;
    if last != () { before = place_of(planes(), last.plane); }
    if plane == before { wanted = place_of(["A", "B", "C", "D", "E"], last.letter) + 1; }
    if plane >= before && at == wanted { return ""; }
    "the holes are written plane by plane (" + joined(planes()) + ") and in the order A, B, C, D, E"
}
fn holes_problem(typ, part) {
    let last = ();
    for hole in part.holes {
        let found = order_problem(typ, last, hole);
        if found == "" { found = end_problem(hole, part.screw, part.length); }
        if found == "" && last != () && last.plane == hole.plane { found = pair_problem(last, hole, part.screw); }
        if found != "" { return found; }
        last = hole;
    }
    ""
}
fn screw_problem(typ, part) {
    if part.screw == 0 { return ""; }
    let name = part.screw.to_string();
    let all = cell("types", typ, "screws");
    if !listed(all, "N" + name) { return "N" + name + " is not listed, listed: " + spelled(all); }
    let own = cell("sizes", typ + part.size, "screws");
    if listed(own, "N" + name) { return ""; }
    "N" + name + " is not offered for " + typ + part.size + ", offered: " + spelled(own)
}
fn size_problem(typ, part) {
    let key = typ + part.size;
    if table("sizes", key, "walls") == () { return "size " + part.size + " is not listed, listed: " + spelled(cell("types", typ, "sizes")); }
    let walls = cell("sizes", key, "walls");
    if !listed(walls, part.wall) { return "T " + part.wall + " is not listed for " + key + ", listed: " + spelled(walls); }
    let low = parse_int(cell("types", typ, "l_min"));
    let high = parse_int(cell("types", typ, "l_max"));
    if part.length >= low && part.length <= high { return ""; }
    let text = "L " + part.length.to_string() + " is outside " + low.to_string();
    text + " to " + high.to_string() + " mm"
}
fn count(part, plane) {
    let found = 0;
    for hole in part.holes { if hole.plane == plane { found += 1; } }
    found
}
fn spot(part, plane, wanted) {          // the place of a hole; a place on the bar for a hole the code does not have
    let at = 0;
    for hole in part.holes {
        if hole.plane == plane && at == wanted { return parse_float(hole.place.to_string()); }
        if hole.plane == plane { at += 1; }
    }
    parse_float(part.length.to_string()) * parse_float((2 * wanted + 1).to_string()) / 10.0
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let rest = fields.rest.to_string().to_upper();
    let page = "(2019 US catalog p." + cell("types", typ, "page") + ")";
    let part = read_code(rest);
    if part == () {
        let text = typ + rest + ": the code is " + cell("types", typ, "order");
        text += ", for example " + cell("types", typ, "example");
        refuse("invalid", text + " " + page);
    }
    let found = size_problem(typ, part);
    if found == "" { found = screw_problem(typ, part); }
    if found == "" { found = holes_problem(typ, part); }
    if found != "" { refuse("invalid", typ + rest + ": " + found + " " + page); }
    let dia = 9.0;
    if part.screw > 0 { dia = parse_float(cell("holes", "N" + part.screw.to_string(), "d")); }
    let desc = "MISUMI " + typ + rest + " aluminum extrusion, " + cell("types", typ, "shape");
    desc += ", 2019 US catalog p." + cell("types", typ, "page");
    desc += ". https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, rest: rest, length: parse_float(part.length.to_string()), hole_d: dia, count_x: count(part, "X"), x_a: spot(part, "X", 0), x_b: spot(part, "X", 1), x_c: spot(part, "X", 2), x_d: spot(part, "X", 3), x_e: spot(part, "X", 4), count_y: count(part, "Y"), y_a: spot(part, "Y", 0), y_b: spot(part, "Y", 1), y_c: spot(part, "Y", 2), y_d: spot(part, "Y", 3), y_e: spot(part, "Y", 4), count_z: count(part, "Z"), z_a: spot(part, "Z", 0), z_b: spot(part, "Z", 1), z_c: spot(part, "Z", 2), z_d: spot(part, "Z", 3), z_e: spot(part, "Z", 4), count_q: count(part, "Q"), q_a: spot(part, "Q", 0), q_b: spot(part, "Q", 1), q_c: spot(part, "Q", 2), q_d: spot(part, "Q", 3), q_e: spot(part, "Q", 4) };
    let props = #{ part_number: typ + rest, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), description: desc };
    #{ configuration: part.size + "-" + part.wall, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
