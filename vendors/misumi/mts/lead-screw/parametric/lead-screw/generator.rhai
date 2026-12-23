// MISUMI lead screws with stepped ends: MISUMI 2019 US catalog pp.826 and 827. A code is <type><D>-<L> and one letter with its number per step.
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
fn of_layout(typ, col) {
    let layout = cell("types", typ, "layout");
    cell("layouts", layout, col)
}
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn joined(items, mark) {
    let text = "";
    for item in items {
        if text != "" { text += mark; }
        text += item;
    }
    text
}
fn spelled(items) {
    let all = items.to_string().split("|");
    joined(all, ", ")
}
fn number_like(text) {                  // 1 to 4 digits without a leading zero
    if text == "" || text.len() > 4 || text.starts_with("0") { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
// The parts of a code after the type, written in the order of its layout: [D, L, number of each letter]; () when it is not.
fn shaped(typ, rest) {
    let letters = of_layout(typ, "letters").split("|");
    let parts = rest.split("-");
    if parts.len() != letters.len() + 2 { return (); }
    let out = [parts[0], parts[1]];
    for i in 0..letters.len() {
        let part = parts[i + 2];
        if !part.starts_with(letters[i]) { return (); }
        out.push(part.sub_string(1));
    }
    for part in out { if !number_like(part) { return (); } }
    out
}
fn values(typ, parts) {
    let letters = of_layout(typ, "letters").split("|");
    let v = #{};
    for i in 0..letters.len() {
        let letter = letters[i];
        v[letter] = parse_int(parts[i + 2]);
    }
    v
}
fn code_of(typ, parts) {
    let letters = of_layout(typ, "letters").split("|");
    let text = typ + parts[0];
    text += "-" + parts[1];
    for i in 0..letters.len() { text += "-" + letters[i]; text += parts[i + 2]; }
    text
}
fn catalog_page(number) { "(2019 US catalog p." + number.to_string() + ")" }
fn range_text(name, low, high) {
    let text = name + " mm is outside ";
    text += low.to_string() + " to ";
    text + high.to_string() + " mm"
}
fn letters_minus(names) { joined(names, " - ") }
fn total(v, names) {
    let sum = 0;
    for name in names { sum += v[name]; }
    sum
}
fn left_lengths(typ) {
    if cell("types", typ, "layout") == "B" { return ["F", "G"]; }
    ["F"]
}
fn right_lengths(typ) {
    if cell("types", typ, "layout") == "B" { return ["S"]; }
    ["T", "S"]
}
fn all_lengths(typ) {
    let all = left_lengths(typ);
    for name in right_lengths(typ) { all.push(name); }
    all
}
fn y_problem(typ, name, reach, y, v) {
    let center = cell("types", typ, "center").to_string();
    let formula = "Y = L - " + center;
    formula += " - " + letters_minus(all_lengths(typ));
    formula += " - X = " + y.to_string() + " mm";
    if y < 1 { return name + ": " + formula + " leaves no right-hand thread"; }
    let right = right_lengths(typ);
    let longest = reach - total(v, right);
    if y <= longest { return ""; }
    let text = name + ": " + formula;
    text += " is over " + longest.to_string() + " mm, ";
    text + reach.to_string() + " - " + letters_minus(right)
}
fn thread_problem(typ, name, d, length, v) {
    let rest = length - total(v, all_lengths(typ));
    let center = cell("types", typ, "center");
    if center == 0 {
        if rest >= 1 { return ""; }
        let text = name + ": L - " + letters_minus(all_lengths(typ));
        return text + " = " + rest.to_string() + " mm leaves no thread";
    }
    let page = " " + catalog_page(cell("sizes", d, "page"));
    let reach = cell("sizes", d, "half") - center / 2;      // half of the longest bar less half of the center
    let left = left_lengths(typ);
    let longest = reach - total(v, left);
    let least = cell("rules", "x_min", "value");
    if v.X < least || v.X > longest {
        let text = range_text(name + ": X " + v.X.to_string(), least, longest);
        text += ", " + reach.to_string();
        return text + " - " + letters_minus(left) + page;
    }
    let wrong = y_problem(typ, name, reach, rest - center - v.X, v);
    if wrong.contains(" is over ") { wrong += page; }
    wrong
}
fn diameter_problem(name, d, letter, value) {
    let steps = cell("sizes", d, "steps");
    if listed(steps, value.to_string()) { return ""; }
    let text = name + ": " + letter;
    text += " " + value.to_string() + " mm is not offered for D ";
    text += d + " mm " + catalog_page(cell("sizes", d, "page"));
    text + "; offered: " + spelled(steps)
}
fn length_problem(typ, name, d, pair, v) {
    let names = pair.split(":");
    let letter = names[0];
    let across = names[1];
    let factor = cell("rules", "factor", "value");
    let small = v[across] < cell("rules", "small_below", "value");
    if small && cell("types", typ, "layout") == "K" { factor = cell("rules", "factor_small", "value"); }
    let least = cell("rules", "step_min", "value");
    let longest = factor * v[across];
    if v[letter] >= least && v[letter] <= longest { return ""; }
    let what = name + ": " + letter + " ";
    let text = range_text(what + v[letter].to_string(), least, longest);
    text += ", " + factor.to_string() + " x " + across;
    text + " " + catalog_page(cell("sizes", d, "page"))
}
fn step_problem(typ, name, d, v) {
    let inner = of_layout(typ, "inner");
    for letter in ["R", inner] {
        let wrong = diameter_problem(name, d, letter, v[letter]);
        if wrong != "" { return wrong; }
    }
    let low = (v[inner] + 1) / 2;
    let high = v[inner] - 1;
    if v.E < low || v.E > high {
        let text = range_text(name + ": E " + v.E.to_string(), low, high);
        text += ", " + inner + "/2 to ";
        return text + inner + " - 1 " + catalog_page(cell("sizes", d, "page"));
    }
    for pair in of_layout(typ, "lengths").split("|") {
        let wrong = length_problem(typ, name, d, pair, v);
        if wrong != "" { return wrong; }
    }
    ""
}
fn size_problem(typ, name, d) {
    let sizes = cell("types", typ, "sizes");
    if listed(sizes, d) { return ""; }
    let text = name + ": D " + d + " mm is not offered as ";
    text += typ + " " + catalog_page(cell("types", typ, "page"));
    text += "; offered: " + spelled(sizes);
    for other in cell("types", typ, "near").split("|") {
        if other == "NONE" || !listed(cell("types", other, "sizes"), d) { continue; }
        return text + "; D " + d + " mm is offered as " + other;
    }
    text
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, parts) {
    let d = parts[0];
    let name = code_of(typ, parts);
    let wrong = size_problem(typ, name, d);
    if wrong != "" { return wrong; }
    let low = cell("sizes", d, "l_min");
    let high = cell("sizes", d, "l_max");
    let limit = cell("types", typ, "l_max");
    if limit < high { high = limit; }
    let length = parse_int(parts[1]);
    if length < low || length > high {
        let text = range_text(name + ": L " + length.to_string(), low, high);
        return text + " " + catalog_page(cell("types", typ, "page"));
    }
    let v = values(typ, parts);
    wrong = step_problem(typ, name, d, v);
    if wrong != "" { return wrong; }
    thread_problem(typ, name, d, length, v)
}
fn suggest(typ, rest) {                 // the code lacks a hyphen: refuses with every real code that has one more
    let names = "";
    let last = "";
    let pieces = rest.split("-").len() + 1;
    if pieces != of_layout(typ, "letters").split("|").len() + 2 { return; }
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        let parts = shaped(typ, code);
        if parts == () { continue; }
        if problem(typ, parts) != "" { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { return; }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn altered(typ, rest) {                 // an alteration after a complete code: printed, not modeled
    let count = of_layout(typ, "letters").split("|").len() + 2;
    let parts = rest.split("-");
    if parts.len() <= count { return; }
    let first = [];
    for i in 0..count { first.push(parts[i]); }
    let base = joined(first, "-");
    let read = shaped(typ, base);
    if read == () || base.len() + 1 > rest.len() { return; }
    let wrong = problem(typ, read);
    if wrong != "" { refuse("invalid", wrong); }
    let extra = parts[count];
    if extra.len() < 2 { return; }
    let mark = extra.sub_string(0, 2);
    let what = table("alterations", mark, "name");
    if what == () { return; }
    let text = typ + rest + ": alteration ";
    text += mark + ", " + what;
    text += ", is printed " + catalog_page(cell("alterations", mark, "page"));
    text += " but not modeled; without it: ";
    refuse("not_modelled", text + typ + base);
}
fn misread(typ, rest) {                 // the code is not written in the order of its layout; always refuses
    suggest(typ, rest);
    altered(typ, rest);
    let parts = rest.split("-");
    if !number_like(parts[0]) { refuse("invalid", "`" + typ + rest + "` is not a MISUMI MTS lead screw with stepped ends ordering code"); }
    let order = of_layout(typ, "letters").split("|");
    let text = typ + rest + ": ";
    text += typ + " is written " + typ;
    text += "<D>-<L>-" + joined(order, "-");
    text += ", each letter with its number in whole millimeters, such as ";
    text += of_layout(typ, "example") + " ";
    refuse("invalid", text + catalog_page(of_layout(typ, "page")));
}
fn span_text(hand, from_x, to_x) {
    let text = hand + "-hand from x = ";
    text += from_x.to_string() + " to ";
    text + to_x.to_string() + " mm"
}
fn describe(number, center, page) {
    let desc = "MISUMI " + number + " lead screw with stepped ends, 2019 US catalog p." + page.to_string();
    desc += ". L is the overall length, steps included. The thread is drawn as a plain cylinder of diameter D (appearance, approximate); its hand and pitch are in the part properties.";
    if center == 80 { desc += " The 80 mm between the two threads is an incomplete thread that is not usable: its diameter is not printed, D less the pitch is drawn (appearance, approximate)."; }
    if center == 30 { desc += " The two threads are 30 mm apart; that part has diameter D and holds about 1.5 pitches of incomplete thread at each end."; }
    desc += " The end chamfers have no printed size and are left out.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
// Distances from the end with the single step: the left end (side 1), on the B types the right end (side -1).
fn shape(typ, length, v) {
    let single_l = v[of_layout(typ, "single_len")];
    let inner = of_layout(typ, "inner");
    let inner_l = v[of_layout(typ, "inner_len")];
    let outer_l = v[of_layout(typ, "outer_len")];
    let center = cell("types", typ, "center");
    let free = length - single_l - inner_l - outer_l;
    let start = 0;
    let side = 1;
    if cell("types", typ, "layout") == "B" { start = length; side = -1; }
    // With one thread the necked body is suppressed; its neck still needs a place inside the thread.
    let near = single_l.to_float() + free.to_float() / 3.0;
    let far = near + free.to_float() / 3.0;
    if center != 0 {
        let first = v.X;
        if side == -1 { first = free - center - v.X; }
        near = (single_l + first).to_float();
        far = near + center.to_float();
    }
    #{ length: length.to_float(), start: start.to_float(), side: side.to_float(), single_d: v.R.to_float(), single_l: single_l.to_float(),
       inner_d: v[inner].to_float(), inner_l: inner_l.to_float(), outer_d: v.E.to_float(), outer_l: outer_l.to_float(), neck_near: near, neck_far: far }
}
fn thread_text(typ, d, length, v) {
    let left = total(v, left_lengths(typ));
    let right = length - total(v, right_lengths(typ));
    let text = "D " + d + " mm, pitch ";
    text += cell("sizes", d, "P").to_string() + " mm, ";
    let center = cell("types", typ, "center");
    if center == 0 { return text + span_text(cell("types", typ, "hand"), left, right); }
    let middle = left + v.X;
    text += span_text("left", left, middle) + ", ";
    text + span_text("right", middle + center, right)
}
fn resolve(fields) {
    if fields.other_type != () {
        let other = fields.other_type.to_string();
        let text = other + ": " + cell("other_types", other, "answer");
        refuse("invalid", text + " " + catalog_page(cell("other_types", other, "page")));
    }
    let typ = fields.part_type.to_string();
    let rest = fields.joined.to_upper();
    let parts = shaped(typ, rest);
    if parts == () { misread(typ, rest); }
    let wrong = problem(typ, parts);
    if wrong != "" { refuse("invalid", wrong); }

    let d = parts[0];
    let length = parse_int(parts[1]);
    let v = values(typ, parts);
    let center = cell("types", typ, "center");
    let row = "D" + d;
    if center == 80 { row += "-W"; }
    let number = typ + rest;
    let made = shape(typ, length, v);
    let params = #{ part_type: typ, dimensions: rest, length: made.length, start: made.start, side: made.side, single_d: made.single_d, single_l: made.single_l, inner_d: made.inner_d, inner_l: made.inner_l, outer_d: made.outer_d, outer_l: made.outer_l, neck_near: made.neck_near, neck_far: made.neck_far };
    let props = #{ part_number: number, material: cell("types", typ, "material"), surface: cell("types", typ, "surface"), screw_thread: thread_text(typ, d, length, v), description: describe(number, center, cell("types", typ, "page")) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, joined: parameters.dimensions }
}
