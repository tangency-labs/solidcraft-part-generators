// MISUMI long nuts for HFS6 aluminum extrusions, 2019 US catalog p.2763. The checker gives the same words (src/catalogue.py).
fn cell(name, row, column) {            // a table value as text
    let value = table(name, row, column);
    if value == () {
        let place = name + "/" + row;
        place += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + place);
    }
    value.to_string()
}
fn limit(name) { parse_int(cell("limits", name, "value")) }
fn whole(text) {                        // a printed whole number of at most four digits; -1 when it is written in another way
    if text == "" || text.len() > 4 || text.starts_with("0") { return -1; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return -1; } }
    parse_int(text)
}
fn after(text, letters) {               // the number after its letters: N10; -1 when it is written in another way
    if !text.starts_with(letters) { return -1; }
    whole(text.sub_string(letters.len()))
}
fn page_of(typ) { "(2019 US catalog p." + cell("types", typ, "page") + ")" }
fn spot_letters() { ["XA", "XB", "XC", "XD", "XE"] }
fn read_pitch(parts) {                  // L-M-N-P-S; () when the code is written in another way
    if parts.len() != 5 { return (); }
    let out = #{ length: whole(parts[0]), tap: after(parts[1], "M"), first: after(parts[2], "N"), pitch: after(parts[3], "P"), holes: whole(parts[4]), spots: [] };
    for value in [out.length, out.tap, out.first, out.pitch, out.holes] { if value < 0 { return (); } }
    out
}
fn read_spots(parts) {                  // L-M-XA to XE, one to five of them; () when the code is written in another way
    if parts.len() < 3 || parts.len() > 7 { return (); }
    let out = #{ length: whole(parts[0]), tap: after(parts[1], "M"), first: 0, pitch: 0, holes: parts.len() - 2, spots: [] };
    if out.length < 0 || out.tap < 0 { return (); }
    let letters = spot_letters();
    let at = 2;
    while at < parts.len() {
        let spot = after(parts[at], letters[at - 2]);
        if spot < 0 { return (); }
        out.spots.push(spot);
        at += 1;
    }
    out
}
fn read_parts(form, rest) {
    let parts = rest.split("-");
    if form == "pitch" { return read_pitch(parts); }
    if form == "spots" { return read_spots(parts); }
    if parts.len() != 1 || whole(parts[0]) < 0 { return (); }
    #{ length: whole(parts[0]), tap: 0, first: 0, pitch: 0, holes: 0, spots: [] }
}
fn between(what, value, low, high) {    // "" when the value is inside the range
    if value >= low && value <= high { return ""; }
    let text = what + " " + value.to_string();
    text += " is outside " + low.to_string();
    text + " to " + high.to_string() + " mm"
}
fn pitch_problem(nut) {
    let edge = limit("edge");
    let two = limit("pitch_per_m") * nut.tap;
    let found = between("N", nut.first, edge, nut.length - edge);
    if found == "" { found = between("P", nut.pitch, two, nut.length - two); }
    if found != "" { return found; }
    let low = limit("holes_min");
    let high = limit("holes_max");
    if nut.holes < low || nut.holes > high {
        let text = "S " + nut.holes.to_string() + " is outside ";
        return text + low.to_string() + " to " + high.to_string() + " tapped holes";
    }
    let last = nut.first + (nut.holes - 1) * nut.pitch;
    if last <= nut.length - edge { return ""; }
    let text = "the last hole would be at " + last.to_string();
    text + " mm, past L - 5 = " + (nut.length - edge).to_string() + " mm"
}
fn spots_problem(nut) {
    let edge = limit("edge");
    let letters = spot_letters();
    let before = -100;
    let at = 0;
    for spot in nut.spots {
        let found = between(letters[at], spot, edge, nut.length - edge);
        if found != "" { return found; }
        if spot <= before { return letters[at] + " must be larger than " + letters[at - 1] + ", as drawn"; }
        if spot - before <= nut.tap { return "the holes " + letters[at - 1] + " and " + letters[at] + " would run into each other"; }
        before = spot;
        at += 1;
    }
    ""
}
fn thread_problem(nut) {
    if nut.tap == 0 { return ""; }
    let text = "";
    for size in cell("limits", "threads", "value").split("|") {
        if size == "M" + nut.tap.to_string() { return ""; }
        if text != "" { text += ", "; }
        text += size;
    }
    "M" + nut.tap.to_string() + " is not listed, listed: " + text
}
fn written(typ, code) {                 // the refusal of a code that is written in another way than printed
    let text = code + ": the code is " + cell("types", typ, "order");
    text += ", for example " + cell("types", typ, "example");
    text + " " + page_of(typ)
}
fn problem(typ, rest) {                 // why the catalog does not offer the code, or "" when it does
    let code = typ + "-" + rest;
    let form = cell("types", typ, "form");
    let nut = read_parts(form, rest);
    if nut == () { return written(typ, code); }
    let found = between("L", nut.length, parse_int(cell("types", typ, "l_min")), parse_int(cell("types", typ, "l_max")));
    if found == "" { found = thread_problem(nut); }
    if found == "" && form == "pitch" { found = pitch_problem(nut); }
    if found == "" && form == "spots" { found = spots_problem(nut); }
    if found == "" { return ""; }
    code + ": " + found + " " + page_of(typ)
}
fn spot(nut, at) {                      // the place of a hole; a place on the bar for a hole the code does not have
    if at < nut.spots.len() { return parse_float(nut.spots[at].to_string()); }
    parse_float(cell("limits", "edge", "value"))
}
fn row_of(typ, form, nut) {
    let section = cell("types", typ, "section");
    if form == "spots" { return section + "-" + nut.holes.to_string(); }
    section + "-" + form
}
fn refuse_joined(typ, tail) {
    let whole = typ + tail;
    if problem(typ, tail) != "" { refuse("invalid", "`" + whole + "` is not an ordering code of the MISUMI HFS6 long nuts"); }
    let text = whole + ": did you mean ";
    text += typ + "-";
    text += tail + "?";
    refuse("invalid", text);
}
fn resolve(fields) {
    let typ = fields.part_type.to_string().to_upper();
    let why = table("refused", typ, "why");
    if why != () { refuse("not_modelled", typ + ": " + why.to_string()); }
    if fields.joined != () {
        let tail = fields.joined.to_string().to_upper();
        refuse_joined(typ, tail);
    }
    if fields.rest == () { refuse("invalid", written(typ, typ)); }
    let rest = fields.rest.to_string().to_upper();
    let found = problem(typ, rest);
    if found != "" { refuse("invalid", found); }
    let form = cell("types", typ, "form");
    let nut = read_parts(form, rest);
    let number = typ + "-" + rest;
    let desc = "MISUMI " + number + " long nut for HFS6 aluminum extrusions, ";
    desc += cell("types", typ, "insertion") + " insertion, 2019 US catalog p.";
    desc += cell("types", typ, "page") + ".";
    if form != "plain" { desc += " The tapped holes are drawn at the nominal thread size."; }
    desc += " The bottom width is scaled from the drawing, approximate. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, rest: rest, thread_m: 6.0, first: 20.0, pitch: 40.0, holes: 2 };
    params.length = parse_float(nut.length.to_string());
    params.x_a = spot(nut, 0);
    params.x_b = spot(nut, 1);
    params.x_c = spot(nut, 2);
    params.x_d = spot(nut, 3);
    params.x_e = spot(nut, 4);
    if nut.tap > 0 { params.thread_m = parse_float(nut.tap.to_string()); }
    if form == "pitch" {
        params.first = parse_float(nut.first.to_string());
        params.pitch = parse_float(nut.pitch.to_string());
        params.holes = nut.holes;
    }
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), description: desc };
    #{ configuration: row_of(typ, form, nut), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.rest }
}
