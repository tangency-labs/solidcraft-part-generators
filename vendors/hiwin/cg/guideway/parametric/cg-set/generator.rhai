// HIWIN CG model numbers, catalog G99TE24-2410, printed p.133.
// The three designs carry this same reader; only design_name() differs.
fn bad(message) { refuse("invalid", message); }
fn absent(message) { refuse("not_modelled", message); }
fn num(value) {
    if type_of(value) == "()" { bad("a table value the reader needs is missing (pp.145-148)"); }
    let text = value.to_string();
    if text == "" { bad("dimension has no value (pp.145-148)"); }
    parse_float(text)
}
fn after(text, count) {
    if count >= text.len() { return ""; }
    text.sub_string(count)
}
fn head(text, count) {
    if count >= text.len() { return text; }
    text.sub_string(0, count)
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
fn roman_of(text) {
    let found = "";
    for ch in text.chars() {
        let letter = ch.to_string();
        if !"IVXLCDM".contains(letter) { break; }
        found += letter;
    }
    found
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
fn suffix(tail) {
    if tail.contains("+RC") { absent("p.133: the reinforced cap RC has no printed dimensions; it is not modeled"); }
    if tail.contains("+ZZ") || tail.contains("+KK") { bad("p.133: the CG dust protection codes are none (standard) and DD; ZZ and KK are not offered"); }
    let found = ["", "+DD", "+CS", "+DD+CS"];
    if !found.contains(tail) { bad("p.133: a code ends after the accuracy (and rail count), with +DD, +CS or +DD+CS"); }
    #{ seals: tail.contains("+DD"), cover: tail.contains("+CS") }
}
fn shown(value) {
    let text = value.to_string();
    if text.ends_with(".0") { text.sub_string(0, text.len() - 2) } else { text }
}
fn rail_length(size, number, before, rest) {
    let pitch = num(table("rails", size, "P"));
    let end = num(table("rails", size, "E"));
    let limit = 4000;
    let length = parse_int(number);
    let steps = (length.to_float() - 2.0 * end) / pitch;
    let off = steps - steps.round();
    let long_enough = length.to_float() >= 2.0 * end + pitch;
    let whole = off.abs() < 0.000000001;
    if long_enough && length <= limit && whole { return length; }
    let most = ((limit.to_float() - 2.0 * end) / pitch).floor().to_int();
    let near = 0;
    if steps > 0.0 { near = (steps + 0.5).floor().to_int(); }
    if near < 1 { near = 1; }
    if near > most { near = most; }
    let value = whole_length(end, pitch, near, most);
    long_refusal(size, before, length, rest, value);
}
fn whole_length(end, pitch, near, most) {
    let value = 2.0 * end + near.to_float() * pitch;
    while (value - value.floor()).abs() > 0.000000001 {
        if near < most { near += 1; } else { near = near - 1; }
        value = 2.0 * end + near.to_float() * pitch;
    }
    value.to_int()
}
fn long_refusal(size, before, length, rest, value) {
    let message = "p.144: a CGR" + size + " rail is 2 x ";
    message += table("rails", size, "E").to_string() + " + (n - 1) x ";
    message += table("rails", size, "P").to_string() + " mm long with two or more holes, ";
    message += "up to 4000 mm; " + length + " is not. ";
    message += "Write " + before + value + rest;
    bad(message);
}
fn no_strip(code, size) {
    absent("p.149: a CGR" + size + "T rail has no holes in its top face; a cover strip on it is not modeled. Write " + code.sub_string(0, code.len() - 3));
}
fn mounting_of(tail) {
    if tail.starts_with("R") { return "R"; }
    if tail.starts_with("T") { return "T"; }
    ""
}
fn read_rail(out, code, tail) {
    out.kind = "rail";
    let mounting = mounting_of(tail);
    let number = digits_of(after(tail, 1));
    if mounting == "" || number == "" || number.starts_with("0") || number.len() > 5 { bad("p.133: after the size comes R (mounting from the top) or T (from the bottom) and the rail length in mm"); }
    let start = code.len() - tail.len() + 1;
    tail = after(tail, number.len() + 1);
    if tail.starts_with("E") { absent("p.133: an E special rail has no standard dimensions; it is not modeled"); }
    let accuracy = head(tail, 1);
    let grades = ["C", "H", "P"];
    if !grades.contains(accuracy) { bad("p.133: rail accuracy must be C, H or P"); }
    let ending = suffix(after(tail, 1));
    if ending.seals { bad("p.133: DD is a block seal; a rail code takes +CS only"); }
    if ending.cover && mounting == "T" { no_strip(code, out.size); }
    out.mounting = mounting;
    out.accuracy = accuracy;
    out.cover = ending.cover;
    out.length = rail_length(out.size, number, code.sub_string(0, start), after(code, start + number.len()));
    out
}
fn models_of(family, size) {
    let listed = "";
    let loads = ["CA", "HA", "CC", "HC"];
    for load in loads {
        if type_of(table("blocks", family + size + load, "H")) != "()" {
            if listed != "" { listed += ", "; }
            listed += family + size + load;
        }
    }
    listed
}
fn not_listed(family, size, model, listed) {
    let message = "pp.145-148: " + model + " is not tabulated; the catalog lists ";
    if listed == "" {
        message += "no " + family + " block of size " + size;
    } else {
        message += listed;
    }
    bad(message);
}
fn read_block(out, code, family, tail) {
    let load = head(tail, 2);
    let loads = ["CA", "HA", "CC", "HC"];
    if !loads.contains(load) { bad("p.133: after the size come the load C or H and the mounting A or C"); }
    out.model = family + out.size + load;
    if type_of(table("blocks", out.model, "H")) == "()" {
        let listed = models_of(family, out.size);
        not_listed(family, out.size, out.model, listed);
    }
    tail = after(tail, 2);
    if tail.starts_with("E") { absent("p.133: an E special block has no standard dimensions; it is not modeled"); }
    out.kind = "block";
    let count = digits_of(tail);
    let number = "";
    let start = 0;
    let rest = after(tail, count.len());
    let mounting = mounting_of(rest);
    if count != "" && mounting != "" { number = digits_of(after(rest, 1)); }
    if number != "" && !number.starts_with("0") && number.len() <= 5 {
        out.kind = "assembly";
        out.mounting = mounting;
        let counts = ["1", "2", "3", "4"];
        if !counts.contains(count) { bad("p.133: assemblies are modeled with 1 to 4 blocks per rail"); }
        out.count = parse_int(count);
        start = code.len() - tail.len() + count.len() + 1;
        tail = after(rest, number.len() + 1);
        if tail.starts_with("E") { absent("p.133: an E special rail has no standard dimensions; it is not modeled"); }
    } else if count != "" || tail.starts_with("R") || tail.starts_with("T") {
        bad("p.133: a rail with blocks is the number of blocks, then R or T and the rail length");
    }
    let preload = head(tail, 2);
    let preloads = ["Z0", "ZA", "ZB"];
    if !preloads.contains(preload) { bad("p.133: preload must be Z0, ZA or ZB (ZB on matched sets only)"); }
    tail = after(tail, 2);
    let accuracy = head(tail, 2);
    let matched = ["SP", "UP"];
    if !matched.contains(accuracy) { accuracy = head(tail, 1); }
    let grades = ["SP", "UP", "C", "H", "P"];
    if !grades.contains(accuracy) { bad("p.133: accuracy must be C, H or P (SP and UP on matched sets only)"); }
    tail = after(tail, accuracy.len());
    if out.kind == "block" {
        if preload == "ZB" { bad("p.133: ZB preload is for matched sets only; a block on its own is Z0 or ZA"); }
        if matched.contains(accuracy) { bad("p.133: SP and UP accuracy are for matched sets only; a block on its own is C, H or P"); }
    } else {
        let roman = roman_of(tail);
        if roman == "I" { bad("p.133: a single rail has no numeral, as in the other HIWIN series: leave out the I"); }
        if !canonical_roman(roman) { bad("p.133: matched rails are counted with a Roman numeral of I, V and X, from II"); }
        tail = after(tail, roman.len());
    }
    let ending = suffix(tail);
    if out.kind == "block" && ending.cover && !ending.seals { bad("p.140: the cover strip goes with the high dustproof seals on a block. Write " + code.sub_string(0, code.len() - 3) + "+DD+CS"); }
    if out.kind == "assembly" && ending.cover && out.mounting == "T" { no_strip(code, out.size); }
    out.preload = preload;
    out.accuracy = accuracy;
    out.seals = ending.seals;
    out.cover = ending.cover;
    if out.kind == "assembly" {
        out.length = rail_length(out.size, number, code.sub_string(0, start), after(code, start + number.len()));
    }
    out
}
fn read_code(code) {
    let out = #{ kind: "", size: "", model: "", preload: "", accuracy: "", seals: false, cover: false, mounting: "R", length: 0, count: 1 };
    let family = head(code, 3);
    let families = ["CGH", "CGL", "CGW", "CGR"];
    if !families.contains(family) { bad("p.133: a CG code starts with CGH, CGL, CGW or CGR, then the size"); }
    let tail = after(code, 3);
    let size = digits_of(tail);
    let sizes = ["15", "20", "25", "30", "35", "45"];
    if !sizes.contains(size) { bad("p.133: size must be 15, 20, 25, 30, 35 or 45"); }
    out.size = size;
    tail = after(tail, size.len());
    if family == "CGR" { return read_rail(out, code, tail); }
    read_block(out, code, family, tail)
}
fn put(values, name, value) {
    values[name] = value.to_string();
    values
}
fn length_column(item) {
    if !item.seals { return "L"; }
    if item.cover { "L_DD_CS" } else { "L_DD" }
}
fn length_key(item) { "CG" + item.size + item.model.sub_string(item.model.len() - 2, 1) }
fn rail_values(values, item) {
    let size = item.size;
    values = put(values, "rail_w", num(table("rails", size, "WR")));
    values = put(values, "rail_h", num(table("rails", size, "HR")));
    values
}
fn hole_values(values, item) {
    let size = item.size;
    let pitch = num(table("rails", size, "P"));
    let end = num(table("rails", size, "E"));
    let steps = ((item.length.to_float() - 2.0 * end) / pitch).round();
    values = put(values, "strip_h", num(table("rails", size, "HC")));
    values = put(values, "rail_len", item.length);
    values = put(values, "rail_t", if item.mounting == "T" { 1 } else { 0 });
    values = put(values, "cs", if item.cover { 1 } else { 0 });
    values = put(values, "cb_dia", num(table("rails", size, "D")));
    values = put(values, "cb_depth", num(table("rails", size, "h")));
    values = put(values, "bolt_dia", num(table("rails", size, "d")));
    values = put(values, "tap_s", num(table("rails", size, "thread")));
    values = put(values, "tap_h", num(table("rails", size, "thread_depth")));
    values = put(values, "hole_pitch", pitch);
    values = put(values, "hole_end", end);
    values = put(values, "hole_count", steps.to_int() + 1);
    values
}
fn fit_refusal(item, overall, used) {
    let message = "p.141: " + item.count + " blocks of " + shown(overall);
    message += " mm with a G + 5 mm running gap need " + shown((used * 10.0).round() / 10.0);
    message += " mm; the rail is " + item.length + " mm";
    bad(message);
}
fn block_values(values, item) {
    let model = item.model;
    let size = item.size;
    let family = model.sub_string(0, 3);
    let flange = table("blocks", model, "T1").to_string() != "";
    let overall = num(table("lengths", length_key(item), length_column(item)));
    let side = num(table("blocks", model, "T"));
    values = put(values, "blk_w", num(table("blocks", model, "W")));
    values = put(values, "blk_top", num(table("blocks", model, "H")));
    values = put(values, "blk_bot", num(table("blocks", model, "H1")));
    values = put(values, "body_len", num(table("blocks", model, "L1")));
    values = put(values, "blk_len", overall);
    values = put(values, "ss_len", num(table("lengths", length_key(item), "L")));
    values = put(values, "cap_w", num(table("sizes", size, "cap_w")));
    values = put(values, "cap_top", num(table("sizes", size, "cap_top")));
    values = put(values, "side_t", side);
    values = put(values, "rsh", num(table("shapes", family, "right_step_h")));
    values = put(values, "inset_w", num(table("shapes", family, "inset_w")));
    values = put(values, "chamfer_w", num(table("shapes", family, "chamfer_w")));
    values = put(values, "corner_w", num(table("shapes", family, "corner_w")));
    values = put(values, "gu0", num(table("shapes", family, "groove_u0")));
    values = put(values, "gu1", num(table("shapes", family, "groove_u1")));
    values = put(values, "gu2", num(table("shapes", family, "groove_u2")));
    values = put(values, "gu3", num(table("shapes", family, "groove_u3")));
    values = put(values, "groove_h", num(table("shapes", family, "groove_h")));
    values = put(values, "wing_w", num(table("shapes", family, "wing_w")));
    values = put(values, "wing_h", num(table("shapes", family, "wing_h")));
    values = put(values, "tap_dia", num(table("blocks", model, "nominal_M")));
    let flange_t = side;
    let depth = 0.0;
    let mid_pitch = num(table("blocks", model, "C"));
    if flange {
        flange_t = num(table("blocks", model, "T1"));
        depth = flange_t;
        if table("blocks", model, "C1").to_string() != "" { mid_pitch = num(table("blocks", model, "C1")); }
    } else {
        depth = num(table("blocks", model, "tap_depth"));
    }
    values = put(values, "tap_depth", depth);
    values = put(values, "flange_t", flange_t);
    let center = "CGW" + model.sub_string(3, 2);
    values = put(values, "mid_depth", num(table("center", center, "depth")));
    values = put(values, "pocket_m", num(table("center", center, "pocket_m")));
    values = put(values, "pitch_b", num(table("blocks", model, "B")));
    values = put(values, "pitch_c", num(table("blocks", model, "C")));
    values = put(values, "pitch_mid", mid_pitch);
    values = put(values, "port_c", num(table("blocks", model, "K1")));
    values = put(values, "port_l", num(table("blocks", model, "K2")));
    values = put(values, "port_h", num(table("blocks", model, "H3")));
    values = put(values, "nip_len", num(table("blocks", model, "G")));
    values = put(values, "nip_h", num(table("blocks", model, "H2")));
    let gap = num(table("blocks", model, "G")) + 5.0;
    let used = item.count.to_float() * overall + (item.count - 1).to_float() * gap;
    let start = 0.0;
    if item.kind == "assembly" {
        if used > item.length.to_float() {
            fit_refusal(item, overall, used);
        }
        start = (item.length.to_float() - used) / 2.0;
    }
    values = put(values, "blk_start", start);
    values = put(values, "blk_step", overall + gap);
    values
}
// the block's mounting letter in the configuration name: H (CGH, CGL), or A or C on a flanged CGW
fn block_row(model) {
    if model.sub_string(0, 3) != "CGW" { return "H"; }
    if model.ends_with("C") { return "C"; }
    "A"
}
fn resolve(fields) {
    let prefix = fields.series + fields.size_code + fields.model_code;
    let rest = "";
    if fields.ordering_code != () { rest = fields.ordering_code; }
    let code = (prefix + rest).to_upper();
    let item = read_code(code);
    let values = #{ ordering: code };
    if item.kind != "rail" {
        values = rail_values(values, item);
        values = block_values(values, item);
    }
    if item.kind != "block" {
        if item.kind == "rail" { values = rail_values(values, item); }
        values = hole_values(values, item);
    }
    let wanted = design_name();
    if item.kind != wanted { bad("`" + code + "` is not a CG " + wanted + " ordering code"); }
    let row = "R";
    if item.kind != "rail" {
        row = block_row(item.model);
        if item.kind == "assembly" { row += item.count.to_string(); }
        if item.seals { row += "DD"; } else { row += "SS"; }
    }
    let description = "CG " + item.kind + ", size " + item.size + ". Simplified from catalog G99TE24-2410; not made or endorsed by HIWIN.";
    if item.kind != "rail" && item.model.ends_with("C") {
        description += " The two center-row threads are approximate: their depth is measured from the drawing, not a printed dimension.";
    }
    #{ configuration: row, parameters: values, properties: #{ part_number: code, description: description, preload: item.preload, accuracy: item.accuracy } }
}
fn fields(configuration, parameters) {
    let code = parameters.ordering.to_string();
    let tail = code.sub_string(3);
    let size = digits_of(tail);
    let rest = after(tail, size.len());
    let count = 2;
    if code.starts_with("CGR") { count = 1; }
    #{ series: code.sub_string(0, 3), size_code: size, model_code: head(rest, count), ordering_code: after(rest, count) }
}
fn design_name() { "assembly" }
