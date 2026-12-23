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
fn spelled(name) {
    let text = "";
    for item in shown("lists", name, "items").split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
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
fn cut_problem(name, typ, height, alt) {
    let page = "(2019 US catalog p.621)";
    if table("types", typ, "length") != "selectable" {
        let text = name + ": " + alt + " is printed for the selectable lengths only ";
        text += page + "; the selectable type is ";
        return text + table("types", typ, "selectable");
    }
    if tnum("sizes", height, "cut") > 0.0 { return ""; }
    let text = name + ": " + alt + " is not printed for H ";
    text += height + " " + page;
    text
}
fn blocks_problem(name, typ, height, alt) {
    let page = "(2019 US catalog p.621)";
    if tnum("types", typ, "blocks") != 1.0 {
        let text = name + ": " + alt;
        return text + " is printed for the 1-block types only " + page;
    }
    let shortest = tnum("sizes", height, "L_min3");
    if alt == "B4" { shortest = tnum("sizes", height, "L_min4"); }
    if shortest > 0.0 { return ""; }
    let text = name + ": " + alt + " is not printed for H ";
    text += height + " " + page;
    text
}
fn alteration_problem(name, typ, height, alt) {
    if alt == "" { return ""; }
    let page = "(2019 US catalog p.621)";
    if !listed("alterations", alt) {
        let text = name + ": alteration " + alt + " is not printed; printed: ";
        return text + spelled("alterations") + " " + page;
    }
    if table("alterations", alt, "modeled") != "yes" {
        let text = name + ": alteration " + alt + " is not modeled: ";
        return text + table("alterations", alt, "meaning") + " " + page;
    }
    if alt == "LLC" || alt == "RLC" { return cut_problem(name, typ, height, alt); }
    if alt == "B3" || alt == "B4" { return blocks_problem(name, typ, height, alt); }
    ""
}
// [number of blocks, column of the shortest L, page]
fn block_plan(typ, alt) {
    if alt == "B3" { return [3, "L_min3", "621"]; }
    if alt == "B4" { return [4, "L_min4", "621"]; }
    if tnum("types", typ, "blocks") == 2.0 { return [2, "L_min2", "620"]; }
    [1, "L_min", "620"]
}
// Number of rail holes: L = 2 G + (M - 1) F for a selectable length, the p.608 table for a length that is cut; 0 where the page has none.
fn holes_of(typ, height, length) {
    if table("types", typ, "length") == "selectable" {
        let pitch = tnum("sizes", height, "F");
        let next = 2.0 * tnum("sizes", height, "G");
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
fn size_problem(name, typ, mx, height, grease) {
    if !listed("heights", height) {
        let text = name + ": H " + height + " is not printed (2019 US catalog p.620); printed: ";
        return text + spelled("heights");
    }
    if height == "6" && table("types", typ, "grade") != "high" {
        let text = name + ": H 6 is printed for the high grade types only (2019 US catalog p.620); the high grade type is ";
        return text + table("types", typ, "high_grade");
    }
    if mx != "" && table("sizes", height, "mx") != "yes" {
        return name + ": the lubrication unit MX is not printed for H " + height + " (2019 US catalog p.620)";
    }
    if grease == "" { return ""; }
    if !listed("greases", grease) {
        let text = name + ": grease " + grease + " is not printed; printed: ";
        return text + spelled("greases") + " (2019 US catalog p.608)";
    }
    if mx == "" { return ""; }
    let text = name + ": the greases " + spelled("greases");
    text + " are not offered with the lubrication unit MX (2019 US catalog p.608)"
}
fn length_problem(name, typ, order, plan) {
    let height = order[1];
    let length = order[3];
    let value = parse_float(length);
    let low = shown("sizes", height, plan[1]);
    let high = shown("sizes", height, "L_max");
    if value < parse_float(low) || value > parse_float(high) {
        let text = name + ": L " + length + " mm is outside the printed range ";
        text += low + " to " + high;
        text += " mm for H " + height + " with ";
        text += plan[0].to_string() + " block";
        if plan[0] > 1 { text += "s"; }
        return text + " (2019 US catalog p." + plan[2] + ")";
    }
    if holes_of(typ, height, value) > 0.0 { return ""; }
    let text = name + ": L " + length;
    if table("types", typ, "length") == "selectable" {
        text += " mm is not a selectable length: " + low;
        text += " to " + high + " mm in steps of the hole pitch ";
        text += shown("sizes", height, "F") + " mm (2019 US catalog p.620); ";
        return text + table("types", typ, "configurable") + " is the type cut to length";
    }
    text += " mm is not in the table of rails cut to length (2019 US catalog p.608); order ";
    text += table("types", typ, "selectable") + order[0];
    text += height + order[2];
    text + "-" + length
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
    let wrong = size_problem(name, typ, order[0], order[1], order[2]);
    if wrong != "" { return wrong; }
    if order[3].contains(".") {
        return name + ": L " + order[3] + " is not a whole number of mm (2019 US catalog p.608)";
    }
    wrong = alteration_problem(name, typ, order[1], order[4]);
    if wrong != "" { return wrong; }
    length_problem(name, typ, order, block_plan(typ, order[4]))
}
fn is_code(typ, rest) {
    let order = split_rest(rest);
    if order == () { return false; }
    problem(typ, order) == ""
}
fn one_piece(typ, whole) {              // SSELB-L10-55: the type itself is written with a hyphen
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
fn suggest(kind, tail) {                // the code is not written as printed: names every real code with one more hyphen; always refuses
    let read = kind + tail;
    if one_piece(kind, read) { did_you_mean(kind + "-" + tail, read); }
    let typ = longest_type(read);
    let rest = after_type(read.sub_string(typ.len()));
    if rest.starts_with("MX-") {        // the hyphen of -MX stands behind it
        let behind = rest.sub_string(3);
        rest = "-MX" + behind;
        if is_code(typ, rest) { did_you_mean(typ + "MX-" + behind, typ + rest); }
    }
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
    if last == "" { refuse("invalid", "`" + whole + "` is not a MISUMI miniature linear guide with long blocks ordering code"); }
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
    text += " (2019 US catalog p." + shown("other_types", other, "page");
    text += "); the same dimensions in stainless steel: " + near;
    if is_code(near, rest) { text += rest; }
    refuse("not_modelled", text);
}
fn describe(number, order) {
    let text = "MISUMI " + number + " miniature linear guide with long blocks, 2019 US catalog pp.620, 621 and 608.";
    text += " The reference side is +Y; the rail end at x = 0 is the left (LLC) end.";
    text += " Mounting threads are plain holes of the nominal diameter. End cap section and clearance to the rail (appearance, approximate);";
    text += " the block position on the rail is an illustration.";
    if order[0] != "" { text += " The lubrication unit MX is not drawn; the catalog prints the same dimensions with it."; }
    text + " Ball grooves and the groove that marks the reference side are not modeled. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn rail_holes_text(height, alt, holes) {
    let text = holes.to_int().to_string() + " x ";
    if alt == "MC" { return text + shown("sizes", height, "MC") + " tapped through"; }
    text + "counterbored"
}
fn resolve(fields) {
    let rest = typed(fields);
    if fields.other_type != () { refuse_other(fields.other_type.to_string(), rest); }
    let typ = fields.part_type.to_string();
    let order = split_rest(rest);
    if order == () { suggest(typ, rest); }
    let wrong = problem(typ, order);
    if wrong != "" { refuse("invalid", wrong); }

    let height = order[1];
    let alt = order[4];
    let length = parse_float(order[3]);
    let plan = block_plan(typ, alt);
    let holes = holes_of(typ, height, length);
    let end = (length - (holes - 1.0) * tnum("sizes", height, "F")) / 2.0;
    let rail = length;
    if alt == "LLC" || alt == "RLC" { rail = length - tnum("sizes", height, "cut"); }
    if alt == "LLC" { end = tnum("sizes", height, "N"); }
    let tapped = 0;
    if alt == "MC" { tapped = 1; }
    let number = typ + rest;
    let mounting = shown("sizes", height, "S") + " x ";
    mounting += shown("sizes", height, "S_depth") + " mm";
    let shown_alt = "NONE";
    if alt != "" { shown_alt = alt; }
    let params = #{ part_type: typ, height_code: order[1] + order[2], length_code: order[3], alt_code: shown_alt, mx_code: "NONE",
        rail_length: rail, hole_count: holes, end_distance: end, block_count: plan[0], tapped: tapped };
    if order[0] != "" { params.mx_code = "MX"; }
    let props = #{ part_number: number, material: table("types", typ, "material"), grade: table("types", typ, "grade"),
        preload: table("types", typ, "preload"), block_threads: mounting, rail_holes: rail_holes_text(height, alt, holes),
        reference_side: "+Y", description: describe(number, order) };
    #{ configuration: height, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let alt = ();
    if parameters.alt_code != "NONE" { alt = parameters.alt_code; }
    let mx = ();
    if parameters.mx_code != "NONE" { mx = parameters.mx_code; }
    #{ part_type: parameters.part_type, mx: mx, height_code: parameters.height_code, length_code: parameters.length_code, alt: alt }
}
