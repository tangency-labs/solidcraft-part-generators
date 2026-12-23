// HIWIN CRG model numbers, catalog G99TE24-2410, printed pp.173-174.
// The three designs carry this same reader; only design_name() differs.
fn bad(message) { refuse("invalid", message); }
fn absent(message) { refuse("not_modelled", message); }
fn num(value) {
    if type_of(value) == "()" { bad("a table value the reader needs is missing (pp.183-185)"); }
    let text = value.to_string();
    if text == "" { bad("dimension has no value (pp.183-185)"); }
    parse_float(text)
}
fn digits_of(text) {
    let found = "";
    for ch in text.chars() {
        let digit = ch.to_string();
        if !"0123456789".contains(digit) { break; }
        found += digit;
    }
    found
}
fn first_of(text, choices) {
    for choice in choices {
        if text.starts_with(choice) { return choice; }
    }
    ""
}
fn after(text, count) {
    if count >= text.len() { return ""; }
    text.sub_string(count)
}
fn eat(rest, token, limit) {
    let remaining = rest;
    let used = 0;
    while used < limit && remaining.starts_with(token) {
        remaining = after(remaining, token.len());
        used += 1;
    }
    remaining
}
fn group(rest, nine, four, five, one) {
    if rest.starts_with(nine) { return after(rest, 2); }
    if rest.starts_with(four) { return after(rest, 2); }
    let remaining = eat(rest, five, 1);
    eat(remaining, one, 3)
}
fn canonical_roman(text) {
    let rest = eat(text, "X", 3);
    rest = group(rest, "IX", "IV", "V", "I");
    rest == ""
}
fn read_length(text) {
    let length = parse_int(text);
    if length < 100 || length > 4000 { bad("p.174: rail length must be 100-4000 mm"); }
    length
}
fn number_after_r(tail, message) {
    if !tail.starts_with("R") { bad(message); }
    let number = digits_of(after(tail, 1));
    if number == "" || number.starts_with("0") { bad(message); }
    if number.len() > 5 { bad("p.174: rail length must be 100-4000 mm"); }
    number
}
fn read_rail(out, tail) {
    out.kind = "rail";
    let number = number_after_r(tail, "p.173: rail mounting code must be R followed by length in millimeters");
    out.length = read_length(number);
    tail = after(tail, number.len() + 1);
    if tail.starts_with("E") { absent("p.173: E special rail has no standard dimension table"); }
    let precision = first_of(tail, ["H", "P"]);
    if precision == "" { bad("p.173: interchangeable rail accuracy must be H or P"); }
    out.accuracy = precision;
    tail = after(tail, 1);
    out.cover = tail == "+CS";
    let ends = ["", "+CS"];
    if !ends.contains(tail) { bad("p.173: a rail code ends after the accuracy or with +CS"); }
    out
}
fn read_count(out, tail) {
    let count = digits_of(tail);
    if count == "" { return out; }
    out.kind = "assembly";
    if count.starts_with("0") { bad("p.173: number of blocks per rail must be positive"); }
    if count.len() > 1 { absent("p.173: assemblies are modeled with 1 to 4 blocks per rail"); }
    out.count = parse_int(count);
    if out.count > 4 { absent("p.173: assemblies are modeled with 1 to 4 blocks per rail"); }
    let rest = after(tail, 1);
    let number = number_after_r(rest, "p.173: assembly requires positive block count followed by R and rail length");
    out.length = read_length(number);
    out.used = number.len() + 2;
    if after(rest, number.len() + 1).starts_with("E") { absent("p.173: E special rail has no standard dimension table"); }
    out
}
fn read_grade(out, tail) {
    let preload = first_of(tail, ["Z0", "ZA", "ZB"]);
    if preload == "" { bad("p.173: preload code must be Z0, ZA or ZB (matched assemblies only)"); }
    out.preload = preload;
    tail = after(tail, 2);
    let accuracy = first_of(tail, ["SP", "UP", "H", "P"]);
    if accuracy == "" { bad("p.173: accuracy must be H/P; SP/UP is for matched assemblies only"); }
    out.accuracy = accuracy;
    out.used += 2 + accuracy.len();
    out
}
fn check_interchangeable(out) {
    if out.preload == "ZB" { bad("p.173: ZB preload is restricted to non-interchangeable matched assemblies"); }
    let matched_only = ["SP", "UP"];
    if matched_only.contains(out.accuracy) { bad("p.173: SP/UP accuracy is restricted to non-interchangeable matched assemblies"); }
}
fn matched_rails(tail) {
    let roman = "";
    for ch in tail.chars() {
        let letter = ch.to_string();
        if !"IVXLCDM".contains(letter) { break; }
        roman += letter;
    }
    let canonical = canonical_roman(roman);
    if roman == "I" { bad("p.173: a single rail has no numeral, as in the other HIWIN series: leave out the I"); }
    if !canonical { bad("p.173: matched rails are counted with a Roman numeral of I, V and X, from II"); }
    roman.len()
}
fn read_protection(tail) {
    if !tail.ends_with("+CS") { bad("p.173: block and assembly codes must end in +CS (cover strip)"); }
    let found = #{ "+CS": "SS", "+ZZ+CS": "ZZ", "+DD+CS": "DD", "+KK+CS": "KK" };
    if !(tail in found) { bad("p.173: protection must be omitted (standard), +ZZ, +KK or +DD before +CS"); }
    found[tail]
}
fn read_block(out, prefix, tail) {
    let load = first_of(tail, ["CA", "HA", "CC", "HC"]);
    if load == "" { bad("p.173: load/mounting code must be CA/HA for square blocks or CC/HC for flange blocks"); }
    out.model = prefix + out.size + load;
    tail = after(tail, 2);
    let height = table("blocks", out.model, "H");
    if type_of(height) == "()" { bad("pp.183-185: block type, size and load/mounting combination is not tabulated"); }
    let special = tail.starts_with("E");
    if special { tail = after(tail, 1); }
    out.kind = "block";
    out = read_count(out, tail);
    tail = after(tail, out.used);
    out.used = 0;
    out = read_grade(out, tail);
    tail = after(tail, out.used);
    if out.kind == "block" { check_interchangeable(out); }
    else {
        let letters = matched_rails(tail);
        tail = after(tail, letters);
    }
    out.protection = read_protection(tail);
    if special { absent("p.173: E special block has no standard dimension table"); }
    out
}
fn read_code(code) {
    let out = #{ kind: "", size: "", model: "", preload: "", accuracy: "", protection: "SS", length: 0, count: 1, cover: true, used: 0 };
    let prefix = first_of(code, ["CRGH", "CRGL", "CRGW", "CRGR"]);
    if prefix == "" { bad("p.173: model prefix must be CRGH, CRGL, CRGW or CRGR followed by a size"); }
    let tail = after(code, 4);
    let size = digits_of(tail);
    let sizes = ["15", "20", "25", "30", "35", "45", "55", "65"];
    if !sizes.contains(size) { bad("p.173: size must be 15, 20, 25, 30, 35, 45, 55 or 65"); }
    out.size = size;
    tail = after(tail, size.len());
    if prefix == "CRGR" { return read_rail(out, tail); }
    read_block(out, prefix, tail)
}
fn put(values, name, value) {
    values[name] = value.to_string();
    values
}
fn rail_values(values, item) {
    let size = item.size;
    values = put(values, "rail_w", num(table("rails", size, "WR")));
    values = put(values, "rail_h", num(table("rails", size, "HR")));
    values = put(values, "cy0", num(table("sizes", size, "cy0")));
    values = put(values, "cz0", num(table("sizes", size, "cz0")));
    values = put(values, "cy1", num(table("sizes", size, "cy1")));
    values = put(values, "cz1", num(table("sizes", size, "cz1")));
    values = put(values, "cy2", num(table("sizes", size, "cy2")));
    values = put(values, "cz2", num(table("sizes", size, "cz2")));
    values = put(values, "cy3", num(table("sizes", size, "cy3")));
    values = put(values, "cz3", num(table("sizes", size, "cz3")));
    values = put(values, "cy4", num(table("sizes", size, "cy4")));
    values = put(values, "cz4", num(table("sizes", size, "cz4")));
    values = put(values, "cy5", num(table("sizes", size, "cy5")));
    values = put(values, "cz5", num(table("sizes", size, "cz5")));
    values
}
fn rail_hole_values(values, item) {
    let size = item.size;
    let width = num(table("rails", size, "WR"));
    let pitch = num(table("rails", size, "P"));
    let end = num(table("rails", size, "E"));
    let span = item.length.to_float() - 2.0 * end;
    let steps = (span / pitch).round();
    let off = span - steps * pitch;
    if span < 0.0 || off.abs() > 0.000001 { absent("p.183: standard rail length must equal 2E + (n - 1)P; nonstandard end distances are not specified"); }
    values = put(values, "rail_len", item.length);
    values = put(values, "strip_h", num(table("rails", size, "HC")));
    values = put(values, "strip_w", 0.9 * width);
    values = put(values, "cb_dia", num(table("rails", size, "D")));
    values = put(values, "cb_depth", num(table("rails", size, "h")));
    values = put(values, "bolt_dia", num(table("rails", size, "d")));
    values = put(values, "hole_pitch", pitch);
    values = put(values, "hole_end", end);
    values = put(values, "hole_count", steps.to_int() + 1);
    values
}
fn flange_of(model) { model.sub_string(3, 1) == "W" }
fn block_values(values, item) {
    let model = item.model;
    let size = item.size;
    let flange = flange_of(model);
    let width = num(table("blocks", model, "W"));
    let height = num(table("blocks", model, "H"));
    let body = num(table("blocks", model, "L1"));
    let roof_raise = num(table("corners", model.sub_string(0, 4), "roof_raise_ratio"));
    let rail_height = num(table("rails", size, "HR"));
    values = put(values, "cz5", num(table("sizes", size, "cz5")) + roof_raise * rail_height);
    let pitch = num(table("blocks", model, "C"));
    let tap = num(table("blocks", model, "nominal_M"));
    let side = num(table("blocks", model, "T"));
    let cap_wide = num(table("sizes", size, "cap_w"));
    let cap_high = num(table("sizes", size, "cap_top"));
    let key = size + model.sub_string(model.len() - 2, 1) + "_" + item.protection;
    let overall = num(table("lengths", key, "L"));
    values = put(values, "corner_y", num(table("corners", model.sub_string(0, 4), "y_ratio")) * width);
    values = put(values, "corner_z", num(table("corners", model.sub_string(0, 4), "z_ratio")) * num(table("blocks", model, "H")));
    let inset = num(table("corners", model.sub_string(0, 4), "side_inset_ratio")) * width;
    let wing = num(table("corners", model.sub_string(0, 4), "wing_y_ratio")) * width;
    let wing_z = num(table("corners", model.sub_string(0, 4), "wing_z_ratio")) * height;
    // The left chamfer lies on the drawn chamfer line and ends at the inset wall.
    let foot_z = wing_z * (1.0 - inset / wing);
    let outer_depth = 0.0;
    let mid_depth = 0.0;
    let mid_pitch = pitch;
    let flange_t = side;
    if flange {
        flange_t = parse_float(table("blocks", model, "T1").to_string());
        mid_pitch = parse_float(table("blocks", model, "C1").to_string());
        outer_depth = flange_t + 0.5;
        mid_depth = side;
    } else {
        outer_depth = parse_float(table("blocks", model, "tap_depth").to_string());
        mid_depth = outer_depth;
    }
    values = put(values, "seal_t", num(table("sizes", size, "seal_t")));
    let scraper = num(table("sizes", size, "scraper_t"));
    let stack = num(table("sizes", size, "seal_t"));
    if item.protection == "DD" || item.protection == "KK" { stack *= 2.0; }
    if item.protection == "ZZ" || item.protection == "KK" { stack += scraper; }
    values = put(values, "scraper_t", scraper);
    values = put(values, "stack_t", stack);
    values = put(values, "max_len", num(table("lengths", key, "maximum_L")));
    values = put(values, "blk_len", overall);
    values = put(values, "body_len", body);
    values = put(values, "blk_w", width);
    values = put(values, "cap_w", cap_wide);
    values = put(values, "blk_top", height);
    values = put(values, "blk_bot", num(table("blocks", model, "H1")));
    values = put(values, "cap_top", cap_high);
    values = put(values, "side_t", side);
    values = put(values, "flange_t", flange_t);
    values = put(values, "inset", inset);
    values = put(values, "inset_r", num(table("corners", model.sub_string(0, 4), "right_inset_ratio")) * width);
    let step_height = num(table("blocks", model, "H"));
    let step_t = num(table("blocks", model, "T"));
    values = put(values, "ls", if model.sub_string(0, 4) == "CRGL" { step_height*0.104167 } else { step_t });
    // the left step is a small slope, 0.5 x 0.5 at size 35: CRGL at its own height (p.184), CRGH and CRGW just below T (pp.183, 185)
    values = put(values, "ld", if model.sub_string(0, 4) == "CRGL" { step_height*0.114583 } else if model.sub_string(0, 4) == "CRGH" { step_t + step_height*0.009091 } else { step_t + step_height*0.010416667 });
    values = put(values, "tu0", if flange_of(model) { 0.3 } else { 0.25 });
    values = put(values, "tu3", if flange_of(model) { 0.1 } else { 0.098571 });
    values = put(values, "td", if model.sub_string(0, 4) == "CRGH" { step_height*0.009091 } else if model.sub_string(0, 4) == "CRGL" { step_height*0.010411 } else { step_height*0.010416667 });
    values = put(values, "wing", wing);
    values = put(values, "wing_z", wing_z);
    values = put(values, "foot_z", foot_z);
    // docs/designs.md, "Shape revisions": a new part gets the newest shape.
    values = put(values, "shape_revision", 2);
    values = put(values, "tap_dia", tap);
    values = put(values, "outer_depth", outer_depth);
    values = put(values, "mid_depth", mid_depth);
    values = put(values, "pitch_b", num(table("blocks", model, "B")));
    values = put(values, "pitch_c", pitch);
    values = put(values, "pitch_mid", mid_pitch);
    values = put(values, "port_c", num(table("blocks", model, "K1")));
    values = put(values, "port_l", num(table("blocks", model, "K2")));
    values = put(values, "nip_len", num(table("blocks", model, "G")));
    values = put(values, "nip_h", num(table("blocks", model, "H2")));
    values = put(values, "port_h", num(table("blocks", model, "H3")));
    values = put(values, "relief_dia", 1.6 * num(table("blocks", model, "nominal_M")));
    // nip_dia and port_dia are formulas in the recipe: SolidCraft takes at most 64 parameters from a reader. Only a parameter without
    // a value in the configuration rows can be a formula; the row's value would win.
    values
}
fn center_hole_note(model) {
    if !flange_of(model) { return ""; }
    let depth = table("center_holes", model, "thread_depth");
    if type_of(depth) == "()" { return " Depth of the two center-row holes: approximate, not in the catalog."; }
    let text = " The two center-row threads are " + depth.to_string() + " mm deep: ";
    if table("center_holes", model, "status").to_string() == "derived" {
        return text + "scaled from the drawing of another size, may differ from the real block.";
    }
    text + "measured from the drawing; not a printed dimension."
}
fn placement(values, item) {
    let size = item.size;
    let key = size + item.model.sub_string(item.model.len() - 2, 1) + "_" + item.protection;
    let overall = num(table("lengths", key, "L"));
    let gap = num(table("blocks", item.model, "G")) + 5.0;
    let used = item.count.to_float() * overall + (item.count - 1).to_float() * gap;
    let start = 0.0;
    if item.kind == "assembly" {
        if used > item.length.to_float() { bad("p.173: the blocks do not fit on the rail length (overall block length plus a G + 5 mm running gap per block)"); }
        start = (item.length.to_float() - used) / 2.0;
    }
    values = put(values, "blk_start", start);
    if item.kind == "assembly" {
        values = put(values, "blk_step", overall + gap);
    }
    values
}
fn resolve(fields) {
    let code = (fields.series + fields.ordering_code).to_upper();
    let item = read_code(code);
    let values = #{ ordering: code };
    let shape = "H";
    if item.kind != "rail" {
        if flange_of(item.model) { shape = "W"; }
        values = rail_values(values, item);
        values = block_values(values, item);
        values = placement(values, item);
    }
    if item.kind != "block" {
        if item.kind == "rail" { values = rail_values(values, item); }
        values = rail_hole_values(values, item);
    }
    let wanted = design_name();
    if item.kind != wanted { bad("`" + code + "` is not a CRG " + wanted + " ordering code"); }
    let row = shape;
    if item.kind == "assembly" { row = shape + item.count.to_string(); }
    if item.kind == "rail" {
        row = "NC";
        if item.cover { row = "CS"; }
    }
    if item.kind != "rail" { row += item.protection; }
    let description = "CRG " + item.kind + ", size " + item.size + ". Simplified from catalog G99TE24-2410; not made or endorsed by HIWIN.";
    if item.kind != "rail" { description += center_hole_note(item.model); }
    #{ configuration: row, parameters: values, properties: #{ part_number: code, description: description, preload: item.preload, accuracy: item.accuracy, protection: item.protection } }
}
fn fields(configuration, parameters) {
    #{ series: parameters.ordering.to_string().sub_string(0, 4), ordering_code: parameters.ordering.to_string().sub_string(4) }
}
fn design_name() { "assembly" }
