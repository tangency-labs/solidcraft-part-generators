// HIWIN DFSV ball screws, ground high lead double start nut with flange and return tubes above the nut: HIWIN S99TE22-2009 pp.87, 39, 15 and 36.
// A code is 2R<diameter>-<lead and turns>-DFSV, and -<thread length>-<total length>-<accuracy> for the nut on its shaft.
fn cell(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let name = tbl;
        name += "/" + row;
        name += "/" + col;
        refuse("invalid", "a table value the reader needs is missing: " + name + " has no value");
    }
    value
}
fn catalog_page(number) { "(HIWIN S99TE22-2009 p." + number.to_string() + ")" }
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn whole(text) {                        // 1 to 99999 without a leading zero
    if text.len() > 5 || text.starts_with("0") { return false; }
    digits(text)
}
fn diameter(size) {
    let parts = size.split("-");
    parts[0]
}
fn code_of(start, size, tail) {
    let text = start + size;
    text += "-DFSV";
    if tail != "" { text += "-" + tail; }
    text
}
fn without(parts, left_out) {           // the parts joined again, one of them left out
    let text = "";
    let used = 0;
    for i in 0..parts.len() {
        if i == left_out { continue; }
        if used > 0 { text += "-"; }
        used += 1;
        text += parts[i];
    }
    text
}
fn marked(start, size, tail) {          // a printed option or note letter: it changes the part and is not modeled
    let parts = tail.split("-");
    for i in 0..parts.len() {
        if parts[i] == "" { continue; }
        let what = table("marks", parts[i], "name");
        if what == () { continue; }
        let text = code_of(start, size, tail) + ": ";
        text += parts[i] + ", ";
        text += what + ", is printed ";
        text += catalog_page(39) + " but not modeled";
        let rest = without(parts, i);
        if problem(start, size, rest) == "" { text += "; without it: " + code_of(start, size, rest); }
        return text;
    }
    ""
}
fn unknown(name, size) {
    let dia = diameter(size);
    let text = name + ": model ";
    text += size + " is not in the DFSV table ";
    text += catalog_page("87");
    text += "; offered for diameter " + dia;
    text + ": " + spelled(cell("offered", dia, "items"))
}
fn not_whole(name, what, value) {
    let text = name + ": " + what;
    text += " " + value;
    text += " is not a whole number of millimeters from 1 to 99999 ";
    text + catalog_page(39)
}
fn too_long(name, total, most, dia, accuracy) {
    let text = name + ": total length ";
    text += total.to_string() + " mm is above ";
    text += most.to_string() + " mm, the longest shaft of diameter ";
    text += dia + " at ";
    text += accuracy + ", grade ";
    text += cell("accuracy", accuracy, "grade") + " ";
    text + catalog_page(36)
}
fn lengths_problem(name, size, parts) {
    if !whole(parts[0]) { return not_whole(name, "thread length", parts[0]); }
    if !whole(parts[1]) { return not_whole(name, "total length", parts[1]); }
    let accuracy = parts[2];
    let grade = ();
    if accuracy != "" { grade = table("accuracy", accuracy, "grade"); }
    if grade == () {
        let text = name + ": accuracy " + accuracy;
        text += " is not offered " + catalog_page(15);
        return text + "; offered: " + spelled(cell("lists", "accuracy", "items"));
    }
    let dia = diameter(size);
    let column = grade.to_lower();
    let most = table("lengths", dia, column);
    let threaded = parse_int(parts[0]);
    let total = parse_int(parts[1]);
    if threaded > total {
        let text = name + ": thread length " + threaded.to_string();
        text += " mm is longer than total length " + total.to_string();
        return text + " mm " + catalog_page(39);
    }
    let nut = cell("sizes", size, "nut_l");
    if threaded < nut {
        let text = name + ": thread length " + threaded.to_string();
        text += " mm is shorter than the nut, " + nut.to_string();
        return text + " mm " + catalog_page(cell("sizes", size, "page"));
    }
    if total > most { return too_long(name, total, most, dia, accuracy); }
    ""
}
fn start_problem(name, start, size, tail) {      // DFSV is a double start type, so its code starts with 2R
    if start == "2R" { return ""; }
    let text = name + ": DFSV screws have two thread starts ";
    text += catalog_page(39) + ", so the code starts with 2R: ";
    text + code_of("2R", size, tail)
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(start, size, tail) {
    let name = code_of(start, size, tail);
    if table("sizes", size, "d") == () { return unknown(name, size); }
    if tail == "" { return start_problem(name, start, size, tail); }
    let option = marked(start, size, tail);
    if option != "" { return option; }
    let parts = tail.split("-");
    if parts.len() == 3 {
        let wrong = lengths_problem(name, size, parts);
        if wrong != "" { return wrong; }
        return start_problem(name, start, size, tail);
    }
    let text = name + ": after DFSV the code has <thread length>-<total length>-<accuracy>, such as ";
    text += "2R32-32A2-DFSV-800-1000-0.018, or nothing for the nut alone ";
    text + catalog_page(39)
}
fn summary(number, size, parts) {
    let desc = "HIWIN " + number;
    desc += " ground ball screw, high lead double start nut with flange and outside return tubes (DFSV), S99TE22-2009 p.";
    desc += cell("sizes", size, "page").to_string();
    desc += ": lead " + cell("sizes", size, "lead").to_string();
    desc += " mm, " + cell("sizes", size, "turns").to_string();
    desc += " circuits, right hand, double start.";
    if parts.len() == 3 {
        desc += " Shaft " + diameter(size);
        desc += " x " + parts[1];
        desc += " mm, a plain cylinder at the nominal diameter (appearance, approximate); its ends are machined to the customer's drawing and are left plain. Thread length ";
        desc += parts[0] + " mm is stated, not drawn; accuracy ";
        desc += parts[2] + ", grade ";
        desc += cell("accuracy", parts[2], "grade") + ".";
        desc += " The nut stands in the middle of the shaft, a chosen place.";
    } else {
        desc += " Nut alone, without a shaft.";
    }
    desc += " The nut's bore is drawn at the nominal diameter; grooves, balls and wipers are left out.";
    desc += " Place, depth and bore of the oil hole are scaled or derived, not printed dimensions; its passage to the balls is left out.";
    desc += " The return tubes are one block of the printed width and height on each side of the nut (appearance, approximate); its length is scaled.";
    desc + " https://hiwin.com/ Not made, endorsed or checked by HIWIN."
}
fn resolve(fields) {
    let start = fields.start.to_string();
    let size = fields.dia.to_string() + "-" + fields.turns.to_upper();
    let tail = "";
    if fields.tail != () { tail = fields.tail.to_upper(); }
    let wrong = problem(start, size, tail);
    if wrong.contains(" but not modeled") { refuse("not_modelled", wrong); }
    if wrong != "" { refuse("invalid", wrong); }

    let number = code_of(start, size, tail);
    let parts = tail.split("-");
    let params = #{ ordering: number, has_screw: 0, length: 10.0, nut_x: 0.0 };
    if parts.len() == 3 {
        let total = parse_float(parts[1]);
        params.has_screw = 1;
        params.length = total;
        params.nut_x = (total - cell("sizes", size, "nut_l").to_float()) / 2.0;
    }
    let description = summary(number, size, parts);
    let props = #{ part_number: number, description: description };
    // SolidCraft stores the top-level description on the part; it does not read `properties`.
    #{ configuration: size, parameters: params, properties: props, description: description }
}

fn fields(configuration, parameters) {
    let parts = parameters.ordering.split("-");
    let start = "2R";                   // only a double start code is ever resolved
    let dia = parts[0].sub_string(start.len());
    let out = #{ start: start, dia: dia, turns: parts[1] };
    if parts.len() > 3 {
        let tail = parts[3];
        for i in 4..parts.len() { tail += "-" + parts[i]; }
        out.tail = tail;
    }
    out
}
