// HIWIN FSI miniature ground ball screws, complete with both machined ends: HIWIN S99TE22-2009 pp.88-97 and 39.
// A code is R<diameter>-<lead and turns>-FSI-<thread length>-<total length>-0.008; only the printed pairs of lengths exist.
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
fn page_of(size) { catalog_page(cell("sizes", size, "page")) }
fn code_of(start, size, tail) {
    let text = start + size;
    text += "-FSI";
    if tail != "" { text += "-" + tail; }
    text
}
fn pairs(size) {                        // the printed lengths of a model
    let text = "";
    for item in cell("pairs", size, "items").to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn codes(size) {                        // the printed codes of a model
    let text = "";
    for item in cell("pairs", size, "items").to_string().split("|") {
        if text != "" { text += ", "; }
        text += "R" + size;
        text += "-FSI-" + item;
        text += "-0.008";
    }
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
fn spelling(start, size, tail) {        // a model the catalog writes in another way
    let right = cell("spellings", size, "model");
    let text = code_of(start, size, tail) + ": the catalog writes this model ";
    text += right + " " + page_of(right);
    text += "; ";
    if problem(start, right, tail) == "" { return text + "did you mean " + code_of(start, right, tail) + "?"; }
    text + "offered: " + codes(right)
}
fn lengths_problem(name, size, parts) {
    if parts[2] != "0.008" {
        let text = name + ": accuracy " + parts[2];
        text += " is not printed for this model, only 0.008, grade C3 ";
        return text + page_of(size);
    }
    if parts[0] != "" && parts[1] != "" {
        let key = size + "-" + parts[0];
        key += "-" + parts[1];
        if table("offers", key, "l3") != () { return ""; }
    }
    let text = name + ": lengths " + parts[0];
    text += "-" + parts[1];
    text += " are not printed for this model " + page_of(size);
    text + "; offered: " + pairs(size)
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(start, size, tail) {
    if table("spellings", size, "model") != () { return spelling(start, size, tail); }
    let name = code_of(start, size, tail);
    if tail == "" {
        let text = name + ": this miniature screw is printed only complete, nut on shaft with both ends machined ";
        text += page_of(size) + "; offered: ";
        return text + codes(size);
    }
    let option = marked(start, size, tail);
    if option != "" { return option; }
    let parts = tail.split("-");
    if parts.len() == 3 { return lengths_problem(name, size, parts); }
    let text = name + ": after FSI the code has <thread length>-<total length>-0.008 ";
    text += page_of(size) + "; offered: ";
    text + codes(size)
}
fn summary(number, size, offer) {
    let desc = "HIWIN " + number;
    desc += " miniature ground ball screw (FSI), complete with both machined ends, S99TE22-2009 p.";
    desc += cell("sizes", size, "page").to_string();
    desc += ": lead " + cell("sizes", size, "lead").to_string();
    desc += " mm, " + cell("sizes", size, "turns").to_string();
    desc += " circuits, right hand, single start, accuracy 0.008 (grade C3). Total length ";
    desc += cell("offers", offer, "l3").to_string() + " mm, thread length ";
    desc += cell("offers", offer, "l1").to_string() + " mm, stroke ";
    desc += cell("offers", offer, "stroke").to_string() + " mm.";
    desc += " The ball thread is a plain cylinder at the shaft diameter (appearance, approximate); grooves, balls and wipers are left out.";
    desc += " The nut stands in the middle of the ball thread, a chosen place.";
    desc + " https://hiwin.com/ Not made, endorsed or checked by HIWIN."
}
fn resolve(fields) {
    let start = fields.start.to_string();
    let size = "";
    if fields.model != () { size = fields.model.to_string(); } else { size = fields.alone.to_string(); }
    let tail = "";
    if fields.tail != () { tail = fields.tail.to_upper(); }
    let wrong = problem(start, size, tail);
    if wrong.contains(" but not modeled") { refuse("not_modelled", wrong); }
    if wrong != "" { refuse("invalid", wrong); }

    let number = code_of(start, size, tail);
    let parts = tail.split("-");
    let offer = size + "-" + parts[0];
    offer += "-" + parts[1];
    let total = cell("offers", offer, "l3").to_float();
    let shoulder = total - cell("sizes", size, "right_l").to_float();
    let threaded = cell("offers", offer, "l1").to_float();
    let nut = cell("sizes", size, "nut_l").to_float();
    let half = (threaded + nut) / 2.0;
    let params = #{ ordering: number, length: total, nut_x: shoulder - half };
    let description = summary(number, size, offer);
    let props = #{ part_number: number, description: description };
    // SolidCraft stores the top-level description on the part; it does not read `properties`.
    #{ configuration: size, parameters: params, properties: props, description: description }
}

fn fields(configuration, parameters) {
    let parts = parameters.ordering.split("-");
    let start = "R";
    if parts[0].starts_with("1R") { start = "1R"; }
    let tail = parts[3];
    for i in 4..parts.len() { tail += "-" + parts[i]; }
    #{ start: start, model: configuration, tail: tail }
}
