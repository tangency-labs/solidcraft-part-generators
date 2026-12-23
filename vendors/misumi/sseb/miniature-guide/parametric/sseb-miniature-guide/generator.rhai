// Miniature linear guides with standard (SSEB), short (SSEBS) and wide (SSEBM) blocks: MISUMI 2019 US catalog pp.614, 610, 618 and 608.
// One row per block and printed H.
// Miniature linear guides with long blocks: MISUMI 2019 US catalog pp.620, 621 and 608, one row per printed H.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    // Numeric table cells already carry a number; preserve its runtime type.
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn shown(tbl, row, col) { table(tbl, row, col).to_string() }
fn listed(name, wanted) {
    for item in shown("lists", name, "items").split("|") {
        if item == wanted { return true; }
    }
    false
}
fn in_list(text, wanted) {
    for item in text.split("|") {
        if item == wanted { return true; }
    }
    false
}
fn spelled(list) {
    let text = "";
    for item in list.split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn listed(name, wanted) { in_list(shown("lists", name, "items"), wanted) }
fn block_of(typ) { table("types", typ, "block") }
fn row_of(typ, height) { block_of(typ) + height }
fn block_text(typ, column) { shown("blocks", block_of(typ), column) }
fn page_text(page) { " (2019 US catalog p." + page + ")" }
fn type_page(typ) { page_text(block_text(typ, "page")) }
fn facing_page(typ) { page_text(block_text(typ, "page2")) }
fn only(text, allowed) {
    if text == "" { return false; }
    for c in text.split("") {
        if c != "" && !(allowed.contains(c)) { return false; }
    }
    true
}
// [MX part, H, grease letter, L, alteration] of a code after its type, written exactly as printed; () otherwise.
fn split_rest(rest) {
    let mx = "";
    let text = rest;
    if rest.starts_with("-MX") { mx = "-MX"; text = rest.sub_string(3); }
    let parts = text.split("-");
    if parts.len() < 2 || parts.len() > 3 { return (); }
    let height = parts[0];
    let grease = "";
    if height == "" { return (); }
    let last = height.sub_string(height.len() - 1, 1);
    if !only(last, "0123456789") {
        if !only(last, "ABCDEFGHIJKLMNOPQRSTUVWXYZ") { return (); }
        grease = last;
        height = height.sub_string(0, height.len() - 1);
    }
    if !only(height, "0123456789") || height.len() > 2 || height.starts_with("0") { return (); }
    let length = parts[1];
    if !only(length, "0123456789.") || length.len() > 6 { return (); }
    if length.starts_with("0") || length.starts_with(".") { return (); }
    let alt = "";
    if parts.len() == 3 {
        alt = parts[2];
        if !only(alt, "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") || alt.len() > 8 { return (); }
    }
    [mx, height, grease, length, alt]
}
fn cut_problem(name, typ, order) {
    let height = order[1];
    let alt = order[4];
    if table("types", typ, "length") != "selectable" {
        let text = name + ": " + alt + " is printed for the selectable lengths only";
        text += facing_page(typ) + "; the selectable type is ";
        return text + table("types", typ, "selectable");
    }
    let row = row_of(typ, height);
    if tnum("sizes", row, "cut") == 0.0 {
        let text = name + ": " + alt + " is not printed for H ";
        return text + height + facing_page(typ);
    }
    if parse_float(order[3]) != tnum("sizes", row, "no_cut_L") { return ""; }
    let text = name + ": " + alt + " is not applicable to L ";
    text += order[3] + " of H " + height;
    text + facing_page(typ)
}
fn blocks_problem(name, typ, height, alt) {
    if tnum("types", typ, "blocks") != 1.0 {
        let text = name + ": " + alt;
        return text + " is printed for the 1-block types only" + facing_page(typ);
    }
    let shortest = tnum("sizes", row_of(typ, height), "L_min3");
    if alt == "B4" { shortest = tnum("sizes", row_of(typ, height), "L_min4"); }
    if shortest > 0.0 { return ""; }
    let text = name + ": " + alt + " is not printed for H ";
    text + height + facing_page(typ)
}
fn alteration_problem(name, typ, order) {
    let alt = order[4];
    if alt == "" { return ""; }
    if !in_list(block_text(typ, "alterations"), alt) {
        let text = name + ": alteration " + alt + " is not printed; printed: ";
        return text + spelled(block_text(typ, "alterations")) + facing_page(typ);
    }
    if table("alterations", alt, "modeled") != "yes" {
        let text = name + ": alteration " + alt + " is not modeled: ";
        return text + table("alterations", alt, "meaning") + facing_page(typ);
    }
    if alt == "LLC" || alt == "RLC" { return cut_problem(name, typ, order); }
    if alt == "B3" || alt == "B4" { return blocks_problem(name, typ, order[1], alt); }
    ""
}
// [number of blocks, column of the shortest L, page column]
fn block_plan(typ, alt) {
    if alt == "B3" { return [3, "L_min3", "page2"]; }
    if alt == "B4" { return [4, "L_min4", "page2"]; }
    if tnum("types", typ, "blocks") == 2.0 { return [2, "L_min2", "page"]; }
    [1, "L_min", "page"]
}
fn is_cut(typ) { table("types", typ, "length") == "configurable" }
fn longest_column(typ, row) {           // p.614: longer rails for the high grade, selectable lengths only
    if is_cut(typ) || table("types", typ, "grade") != "high" { return "L_max"; }
    if tnum("sizes", row, "L_max_high") > 0.0 { return "L_max_high"; }
    "L_max"
}
// Number of rail holes: L = 2 G + (M - 1) F for a selectable length, the p.608 table for a length that is cut; 0 where the page has none.
fn holes_of(typ, height, length) {
    if table("types", typ, "length") == "selectable" {
        let row = row_of(typ, height);
        let pitch = tnum("sizes", row, "F");
        let next = 2.0 * tnum("sizes", row, "G");
        let holes = 1.0;
        while next < length { next += pitch; holes += 1.0; }
        if next == length { return holes; }
        return 0.0;
    }
    for m in 2..20 {
        let key = height + "-" + m.to_string();
        if table("holes", key, "l_min") == () { continue; }
        if length >= tnum("holes", key, "l_min") && length <= tnum("holes", key, "l_max") { return m.to_float(); }
    }
    0.0
}
fn fits(typ, order) {
    let plan = block_plan(typ, order[4]);
    let row = row_of(typ, order[1]);
    let value = parse_float(order[3]);
    if value < tnum("sizes", row, plan[1]) || value > tnum("sizes", row, longest_column(typ, row)) { return false; }
    holes_of(typ, order[1], value) > 0.0
}
// "; order <code>" when the same guide is offered as `typ` (the other length type of the same block and grade), else nothing.
fn order_text(typ, order) {
    if alteration_problem("", typ, order) != "" || !fits(typ, order) { return ""; }
    "; order " + code_name(typ, order)
}
fn mx_problem(name, typ, order) {      // "" when the pages print MX for the block and H
    let height = order[1];
    if table("sizes", row_of(typ, height), "mx") == "yes" { return ""; }
    let text = name + ": the lubrication unit MX is not printed for the ";
    text += block_text(typ, "name") + " blocks of H " + height + type_page(typ);
    let plain = ["", height, order[2], order[3], order[4]];
    if problem(typ, plain) == "" { text += "; without it: " + code_name(typ, plain); }
    text
}
fn height_problem(name, typ, height) {
    let printed = block_text(typ, "heights");
    if !in_list(printed, height) {
        let text = name + ": H " + height + " is not printed for the ";
        text += block_text(typ, "name") + " blocks" + type_page(typ);
        return text + "; printed: " + spelled(printed);
    }
    if height != "6" || table("types", typ, "grade") == "high" { return ""; }
    let text = name + ": H 6 is printed for the high grade types only" + type_page(typ);
    text + "; the high grade type is " + table("types", typ, "high_grade")
}
fn size_problem(name, typ, order) {
    let wrong = height_problem(name, typ, order[1]);
    if wrong != "" { return wrong; }
    if order[0] != "" {
        wrong = mx_problem(name, typ, order);
        if wrong != "" { return wrong; }
    }
    let grease = order[2];
    if grease == "" { return ""; }
    if !listed("greases", grease) {
        let text = name + ": grease " + grease + " is not printed; printed: ";
        return text + spelled(shown("lists", "greases", "items")) + " (2019 US catalog p.608)";
    }
    if order[0] == "" { return ""; }
    let text = name + ": the greases " + spelled(shown("lists", "greases", "items"));
    text + " are not offered with the lubrication unit MX (2019 US catalog p.608)"
}
fn range_problem(name, typ, order, plan) {
    let row = row_of(typ, order[1]);
    let value = parse_float(order[3]);
    let low = shown("sizes", row, plan[1]);
    let high = shown("sizes", row, longest_column(typ, row));
    if value >= parse_float(low) && value <= parse_float(high) { return ""; }
    let text = name + ": L " + order[3] + " mm is outside the printed range ";
    text += low + " to " + high;
    text += " mm for H " + order[1] + " with ";
    text += plan[0].to_string() + " block";
    if plan[0] > 1 { text += "s"; }
    text += page_text(block_text(typ, plan[2]));
    if is_cut(typ) { text += order_text(table("types", typ, "selectable"), order); }
    text
}
fn length_problem(name, typ, order, plan) {
    let wrong = range_problem(name, typ, order, plan);
    if wrong != "" { return wrong; }
    if holes_of(typ, order[1], parse_float(order[3])) > 0.0 { return ""; }
    let text = name + ": L " + order[3];
    if is_cut(typ) {
        text += " mm is not in the table of rails cut to length (2019 US catalog p.608)";
        return text + order_text(table("types", typ, "selectable"), order);
    }
    let row = row_of(typ, order[1]);
    text += " mm is not a selectable length: " + shown("sizes", row, plan[1]);
    text += " to " + shown("sizes", row, longest_column(typ, row));
    text += " mm in steps of the hole pitch " + shown("sizes", row, "F");
    text += " mm" + page_text(block_text(typ, plan[2]));
    text + order_text(table("types", typ, "configurable"), order)
}
fn code_name(typ, order) {
    let name = typ + order[0] + order[1];
    name += order[2] + "-" + order[3];
    if order[4] != "" { name += "-" + order[4]; }
    name
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(typ, order) {
    let name = code_name(typ, order);
    let wrong = size_problem(name, typ, order);
    if wrong != "" { return wrong; }
    if order[3].contains(".") {
        return name + ": L " + order[3] + " is not a whole number of mm (2019 US catalog p.608)";
    }
    wrong = alteration_problem(name, typ, order);
    if wrong != "" { return wrong; }
    length_problem(name, typ, order, block_plan(typ, order[4]))
}
fn is_code(typ, rest) {
    let order = split_rest(rest);
    if order == () { return false; }
    problem(typ, order) == ""
}
fn one_piece(typ, whole) {              // SSEB-L10-55: the type itself is written with a hyphen
    for other in shown("lists", "types", "items").split("|") {
        if other == typ || !whole.starts_with(other) { continue; }
        if is_code(other, whole.sub_string(other.len())) { return true; }
    }
    false
}
fn can_split(rest, i) {                 // no second hyphen side by side, no number with a leading zero
    let next = rest.sub_string(i, 1);
    if next == "-" { return false; }
    if i > 0 && rest.sub_string(i - 1, 1) == "-" { return false; }
    if next != "0" || i + 1 == rest.len() { return true; }
    !only(rest.sub_string(i + 1, 1), "0123456789")
}
fn longest_type(whole) {                // the list is sorted from the longest type to the shortest
    for other in shown("lists", "types", "items").split("|") {
        if whole.starts_with(other) { return other; }
    }
    ""
}
fn after_type(rest) {                   // one separator after the type or after -MX is not part of the code
    if rest.starts_with("-MX") { return "-MX" + unseparated(rest.sub_string(3)); }
    unseparated(rest)
}
fn unseparated(rest) {
    if rest.len() < 2 || !rest.starts_with("-") { return rest; }
    if !only(rest.sub_string(1, 1), "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") { return rest; }
    rest.sub_string(1)
}
fn did_you_mean(written, meant) {
    refuse("invalid", written + ": did you mean " + meant + "?");
}
fn refuse_precision(typ, rest) {        // SSEBSV10-75: the grade V on a short or wide block; refuses only that
    if !rest.starts_with("V") || block_of(typ) == "SSEB" { return; }
    if table("types", typ, "grade") != "high" { return; }
    let text = typ + rest + ": the precision grade V is printed for the standard blocks only";
    text += type_page(typ) + "; the high grade type is " + typ;
    let plain = rest.sub_string(1);
    if is_code(typ, plain) { text += "; order " + typ + plain; }
    refuse("invalid", text);
}
fn mx_first(rest) {                     // the hyphen of -MX stands behind it
    if rest.starts_with("MX-") { return "-MX" + rest.sub_string(3); }
    rest
}
fn suggest(kind, tail) {                // the code is not written as printed: names every real code with one more hyphen; always refuses
    let read = kind + mx_first(tail);
    if one_piece(kind, read) { did_you_mean(kind + "-" + tail, read); }
    let typ = longest_type(read);
    let rest = mx_first(after_type(read.sub_string(typ.len())));
    refuse_precision(typ, rest);
    name_codes(typ, rest);
}
fn name_codes(typ, written) {
    let rest = after_type(written);
    let whole = typ + rest;
    if is_code(typ, rest) { did_you_mean(typ, whole); }
    let names = "";
    let last = "";
    for i in 0..rest.len() {
        if !can_split(rest, i) { continue; }
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { refuse("invalid", "`" + whole + "` is not a MISUMI miniature linear guide ordering code"); }
    if names != "" { names += " or "; }
    did_you_mean(whole, names + last);
}
fn typed(fields) {                      // the code after its type
    let rest = "";
    if fields.mx != () { rest = "-MX"; }
    if fields.joined != () { return rest + unseparated(fields.joined.to_upper()); }
    rest += fields.height_code.to_upper() + "-";
    rest += fields.length_code.to_upper();
    if fields.alt != () { rest += "-" + fields.alt.to_upper(); }
    rest
}
fn refuse_other(other, rest) {
    let near = table("other_types", other, "near");
    let text = other + ": " + table("other_types", other, "reason");
    text += page_text(shown("other_types", other, "page")) + "; ";
    text += table("other_types", other, "offer") + ": " + near;
    if is_code(near, rest) { text += rest; }
    refuse("not_modelled", text);
}
fn describe(number, typ, mx) {
    let text = "MISUMI " + number + " miniature linear guide with " + block_text(typ, "name");
    text += " blocks, 2019 US catalog pp." + block_text(typ, "page") + ", " + block_text(typ, "page2");
    text += " and 608. The reference side is +Y; the rail end at x = 0 is the left (LLC) end.";
    text += " Mounting threads are plain holes of the nominal diameter. End cap width and height scaled from the drawing, not printed dimensions;";
    text += " clearance to the rail (appearance, approximate); the block position on the rail is an illustration.";
    text += " Ball grooves, seals and the groove that marks the reference side are not modeled.";
    if mx != "" { text += " The lubrication unit MX is not drawn; it may need room beyond the printed block length."; }
    text + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn rail_holes_text(row, alt, holes) {
    let text = holes.to_int().to_string() + " x ";
    if alt == "MC" { return text + shown("sizes", row, "MC") + " tapped through"; }
    text + "counterbored"
}
fn mounting_text(row) {
    let text = shown("sizes", row, "S");
    if tnum("sizes", row, "S_depth") == 0.0 { return text + " through"; }
    text + " x " + shown("sizes", row, "S_depth") + " mm"
}
fn resolve(fields) {
    let rest = typed(fields);
    if fields.other_type != () { refuse_other(fields.other_type.to_string(), rest); }
    let typ = fields.part_type.to_string();
    let order = split_rest(rest);
    if order == () { suggest(typ, rest); }
    let wrong = problem(typ, order);
    if wrong != "" { refuse("invalid", wrong); }

    let row = row_of(typ, order[1]);
    let alt = order[4];
    let length = parse_float(order[3]);
    let plan = block_plan(typ, alt);
    let holes = holes_of(typ, order[1], length);
    let end = (length - (holes - 1.0) * tnum("sizes", row, "F")) / 2.0;
    let rail = length;
    if alt == "LLC" || alt == "RLC" { rail = length - tnum("sizes", row, "cut"); }
    if alt == "LLC" { end = tnum("sizes", row, "N"); }
    let tapped = 0;
    if alt == "MC" { tapped = 1; }
    let number = typ + rest;
    let shown_alt = "NONE";
    if alt != "" { shown_alt = alt; }
    let params = #{ part_type: typ, height_code: order[1] + order[2], length_code: order[3], alt_code: shown_alt, mx_code: "NONE",
        rail_length: rail, hole_count: holes, end_distance: end, block_count: plan[0], tapped: tapped };
    if order[0] != "" { params.mx_code = "MX"; }
    let props = #{ part_number: number, material: table("types", typ, "material"), grade: table("types", typ, "grade"),
        preload: table("types", typ, "preload"), block_threads: mounting_text(row), rail_holes: rail_holes_text(row, alt, holes),
        reference_side: "+Y", description: describe(number, typ, order[0]) };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let alt = ();
    if parameters.alt_code != "NONE" { alt = parameters.alt_code; }
    let mx = ();
    if parameters.mx_code != "NONE" { mx = parameters.mx_code; }
    #{ part_type: parameters.part_type, mx: mx, height_code: parameters.height_code, length_code: parameters.length_code, alt: alt }
}
