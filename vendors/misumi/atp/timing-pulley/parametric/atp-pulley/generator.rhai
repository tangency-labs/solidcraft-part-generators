// MISUMI H type timing pulleys ATP, ATPA, ATPB, ATPK, ATPN, ATPT, ATPP: MISUMI 2019 US catalog p.1360 and p.1361.
// The toothed body is x = 0 to W; the hub of the B and D shapes is x = W to L. The messages are the checker's (src/catalogue.py).
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    if value == () || value.to_string() == "" {
        let name = tbl;
        name += "/" + key;
        name += "/" + column + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + name);
    }
    value.to_string()
}
fn page() { "2019 US catalog p.1360" }
fn bad(text) { refuse("invalid", text); }
fn no(text) { refuse("not_modelled", text); }

fn digits(text) {
    if text == "" { return false; }
    for c in text.chars() {
        if !"0123456789".contains(c) { return false; }
    }
    true
}
fn whole(text) {                        // 1 to 3 digits without a leading zero
    digits(text) && text.len() <= 3 && !text.starts_with("0")
}
fn length_text(text) {                  // J: 1 or 2 digits, at most one decimal
    let parts = text.split(".");
    if parts.len() == 1 { return whole(text) && text.len() <= 2; }
    if parts.len() != 2 { return false; }
    whole(parts[0]) && parts[0].len() <= 2 && digits(parts[1]) && parts[1].len() == 1
}
fn letter_at(letter) {                  // position of an inch bore letter, -1 when it is none
    let all = "ABCDEFGHJKLMNPQRS";
    for i in 0..all.len() {
        if all.sub_string(i, 1) == letter { return i; }
    }
    -1
}
fn inch_spec(spec) { spec == "HU" }
fn shown(value) {                       // as the checker prints a number
    let text = value.to_string();
    if text.ends_with(".0") { return text.sub_string(0, text.len() - 2); }
    text
}

fn split_spec(text) {
    for spec in ["HU", "PU", "NU", "WB", "H", "P", "N", "C", "V", "F", "Y"] {
        if text.starts_with(spec) {
            let value = text.sub_string(spec.len());
            return [spec, value];
        }
    }
    ["", text]
}

fn check_family(name, kind, teeth, width) {
    if width == "H300" {
        let msg = name;
        msg += ": H300 is not offered as a pulley (";
        msg += page();
        msg += " lists H075, H100, H150 and H200; H300 is only in the dimension table)";
        bad(msg);
    }
    if table("widths", width, "part_w") == () {
        let msg = name;
        msg += ": ";
        msg += width;
        msg += " is not a belt width on ";
        msg += page();
        msg += "; offered: H075, H100, H150, H200";
        bad(msg);
    }
    if table("teeth", "T" + teeth, "od") == () {
        let text = name;
        text += ": ";
        text += teeth;
        text += " teeth is not offered (";
        text += page();
        text += "); offered: ";
        text += "14, 15, 16, 17, 18, 19, 20, 21, 22, 24, 25, 26, 28, 30, 32, 34, 36, 38, 40, 42, 44, 48, 50, 60, 72";
        bad(text);
    }
    let count = teeth.parse_int();
    if count > table("types", kind, "max_teeth") {
        let msg = name;
        msg += ": ";
        msg += kind;
        msg += " is an aluminum type, offered with 14 to 36 teeth; only the steel types ATPT, ATP and ATPP have ";
        msg += teeth;
        msg += " teeth (";
        msg += page();
        msg += ")";
        bad(msg);
    }
    if count > 36 && (width == "H075" || width == "H200") {
        let msg = name;
        msg += ": H075 and H200 are offered up to 36 teeth; ";
        msg += teeth;
        msg += " teeth has H100 and H150 (";
        msg += page();
        msg += ")";
        bad(msg);
    }
}

fn shapes_of(count) {
    if count <= 36 { return "A and B"; }
    if count >= 60 { return "D"; }
    if count == 50 { return "A"; }
    "A and D"
}
fn check_shape(name, count, shape) {
    if shape != "A" && shape != "B" && shape != "D" {
        let msg = name;
        msg += ": ";
        msg += shape;
        msg += " is not a pulley shape on ";
        msg += page();
        msg += "; the page has A, B and D";
        bad(msg);
    }
    if shape == "D" && count == 50 {
        let text = name;
        text += ": the D shape at 50 teeth is not offered: the table prints E (175) under 50 teeth and its note gives ";
        text += "the values in parentheses to 38-48 teeth (";
        text += page();
        text += ")";
        bad(text);
    }
    let not_offered = shape == "B" && count > 36;
    not_offered = not_offered || shape == "D" && count < 38;
    not_offered = not_offered || shape == "A" && count >= 60;
    if not_offered {
        let msg = name;
        msg += ": shape ";
        msg += shape;
        msg += " is not offered for ";
        msg += count;
        msg += " teeth (";
        msg += page();
        msg += "); offered: ";
        msg += shapes_of(count);
        bad(msg);
    }
}

fn check_spec(name, spec, shape) {
    if spec == "NU" || spec == "C" {
        no(name + ": the keyed bore " + spec + " is not modeled: its keyway dimensions are on p.1338, not on p.1360");
    }
    if spec == "PU" {
        no(name + ": the tapped inch bore PU is not modeled: the tapped hole table on p.1360 is headed P / N / C and prints no thread size for an inch bore");
    }
    if spec == "" { bad(name + ": unknown shaft bore specification (" + page() + "); offered here: H, HU, P, N, V, F, Y, WB"); }
    if spec == "V" && shape == "D" { bad(name + ": the V bore is not available for the D shape (" + page() + ")"); }
    if spec == "F" && shape != "B" { bad(name + ": the F bore is for the B shape only (" + page() + ")"); }
    if (spec == "Y" || spec == "WB") && shape != "A" { bad(name + ": the " + spec + " bore is for the A shape only (" + page() + ")"); }
}

fn form(spec) {
    if spec == "H" { return "H<d>"; }
    if spec == "HU" { return "HU<letter>"; }
    if spec == "P" { return "P<d>"; }
    if spec == "N" { return "N<d>"; }
    if spec == "V" || spec == "F" { return spec + "<d>-Z<Z>-J<J>"; }
    spec + "<d>-Q<Q>-R<R>-S<S>-T<T>"
}
fn grammar(name, head, spec) { bad(name + ": not written as the catalog orders it; expected " + head + form(spec)); }

fn letters_of(spec) {
    if spec == "V" || spec == "F" { return "ZJ"; }
    if spec == "Y" || spec == "WB" { return "QRST"; }
    ""
}
fn value_ok(spec, value) {
    if inch_spec(spec) { return value.len() == 1 && letter_at(value) >= 0; }
    whole(value)
}
fn alteration(token) {
    for start in ["KC90", "QSC", "QFC", "QTC", "ZTC", "ZFC", "ZSC", "SRG", "BTC", "NFC", "RFC", "LFC", "TPC", "SLH", "KSC", "KTC", "KFC", "BC", "FC"] {
        if token.starts_with(start) { return true; }
    }
    false
}
fn read_extras(name, head, spec, parts) {       // parts[0] is the bore; returns the numbers after it by their letters
    let letters = letters_of(spec);
    if parts.len() - 1 < letters.len() { grammar(name, head, spec); }
    let found = #{};
    for i in 0..letters.len() {
        let letter = letters.sub_string(i, 1);
        let token = parts[i + 1];
        if token.len() < 2 || !token.starts_with(letter) { grammar(name, head, spec); }
        let text = token.sub_string(1);
        let good = if letter == "J" { length_text(text) } else { whole(text) };
        if !good { grammar(name, head, spec); }
        found[letter] = text.parse_float();
    }
    for i in letters.len() + 1..parts.len() {
        if alteration(parts[i]) { no(name + ": the alteration " + parts[i] + " is not modeled here"); }
        grammar(name, head, spec);
    }
    found
}

fn bore_mm(spec, value) {
    if inch_spec(spec) { return table("inch", value, "mm"); }
    value.parse_float()
}
fn column(spec, side) {
    if spec == "Y" || spec == "WB" { return "y_d"; }
    if spec == "V" || spec == "F" { return "v_d_" + side; }
    spec.to_lower() + "_" + side
}
fn near_bore(spec, value, low, high, head) {
    if inch_spec(spec) {
        let pick = if letter_at(value) < letter_at(low) { low } else { high };
        return "; did you mean " + head + spec + pick + "?";
    }
    if spec != "H" && spec != "P" && spec != "N" { return ""; }
    let top = high.parse_int();
    if spec == "P" && top > 65 { top = 65; }
    if spec == "N" && top > 50 { top = 50; }
    let pick = if value.parse_int() < low.parse_int() { low.parse_int() } else { top };
    "; did you mean " + head + spec + pick + "?"
}
fn check_bore(name, head, teeth, shape, spec, value) {
    let side = if shape == "A" { "a" } else { "b" };
    let ends = cell("teeth", "T" + teeth, column(spec, side)).split(":");
    let low = ends[0];
    let high = ends[1];
    let inside = if inch_spec(spec) {
        letter_at(value) >= letter_at(low) && letter_at(value) <= letter_at(high)
    } else {
        value.parse_int() >= low.parse_int() && value.parse_int() <= high.parse_int()
    };
    if !inside {
        let text = name;
        text += ": bore ";
        text += value;
        text += " is outside ";
        text += low;
        text += " to ";
        text += high;
        text += " for ";
        text += teeth;
        text += " teeth, ";
        text += shape;
        text += " shape, ";
        text += spec;
        text += " (";
        text += page();
        text += ")";
        text += near_bore(spec, value, low, high, head);
        bad(text);
    }
}

fn thread_row(bore) {                   // the thread size key, "" where the table prints none
    for key in ["M4", "M5", "M6", "M8", "M10"] {
        if bore >= table("threads", key, "d_from") && bore <= table("threads", key, "d_to") { return key; }
    }
    ""
}
fn check_thread(name, head, bore) {
    if thread_row(bore) == "" {
        let near = "P65";
        let text = name + ": no tapped hole size is printed for a " + shown(bore) + " mm bore ";
        text += "(the table gives 12, 13-17, 18-30, 31-46 and 47-65, p.1360); did you mean " + head + near + "?";
        bad(text);
    }
}

fn check_keyway(name, head, value) {
    let bore = value.parse_int();
    if bore >= 51 && bore <= 54 {
        bad(name + ": N bores of 51 to 54 mm cannot be manufactured (" + page() + "); did you mean " + head + "N50?");
    }
    if table("keyways", value, "b") == () {
        let text = name + ": no keyway size is printed for a " + value + " mm bore ";
        text += "(the New JIS table, European catalog p.1498, ends at 50N); did you mean " + head + "N50?";
        bad(text);
    }
}

fn check_stepped(name, teeth, spec, shape, bore, found, w, overall) {
    let side = if shape == "A" { "a" } else { "b" };
    let ends = cell("teeth", "T" + teeth, "v_z_" + side).split(":");
    let z = found["Z"];
    let j = found["J"];
    if z < ends[0].parse_float() || z > ends[1].parse_float() {
        let msg = name;
        msg += ": Z";
        msg += shown(z);
        msg += " is outside ";
        msg += ends[0];
        msg += " to ";
        msg += ends[1];
        msg += " for ";
        msg += teeth;
        msg += " teeth, ";
        msg += shape;
        msg += " shape (";
        msg += page();
        msg += ")";
        bad(msg);
    }
    if spec == "F" && z <= bore {
        let msg = name;
        msg += ": Z";
        msg += shown(z);
        msg += " is not larger than d";
        msg += shown(bore);
        msg += ", so there is no step (";
        msg += page();
        msg += ")";
        bad(msg);
    }
    if spec == "V" && z - bore < 2.0 {
        let msg = name;
        msg += ": Z - d must be at least 2 (";
        msg += page();
        msg += ")";
        bad(msg);
    }
    let limit = if shape == "A" { w - 3.0 } else { overall - 3.0 };
    if j < 3.0 || j > limit {
        let letter = if shape == "A" { "W" } else { "L" };
        let msg = name;
        msg += ": J must be from 3.0 to ";
        msg += shown(limit);
        msg += " mm, ";
        msg += letter;
        msg += " - 3.0 (";
        msg += page();
        msg += ")";
        bad(msg);
    }
}

fn check_step(name, large, a, small, b) {
    if a - b < 2.0 {
        let msg = name;
        msg += ": ";
        msg += large;
        msg += " - ";
        msg += small;
        msg += " must be at least 2 (";
        msg += page();
        msg += ")";
        bad(msg);
    }
}
fn check_both(name, teeth, spec, bore, found, w) {
    let ends = cell("teeth", "T" + teeth, "y_qr").split(":");
    for letter in ["Q", "R"] {
        let v = found[letter];
        if v < ends[0].parse_float() || v > ends[1].parse_float() {
            let msg = name;
            msg += ": ";
            msg += letter;
            msg += shown(v);
            msg += " is outside ";
            msg += ends[0];
            msg += " to ";
            msg += ends[1];
            msg += " for ";
            msg += teeth;
            msg += " teeth (";
            msg += page();
            msg += ")";
            bad(msg);
        }
    }
    if spec == "Y" { check_step(name, "Q", found["Q"], "d", bore); }
    if spec == "WB" { check_step(name, "Q", found["Q"], "R", found["R"]); }
    check_step(name, "R", found["R"], "d", bore);
    for letter in ["S", "T"] {
        if found[letter] < 3.0 || found[letter] > 28.0 {
            let msg = name;
            msg += ": ";
            msg += letter;
            msg += " must be from 3 to 28 mm (";
            msg += page();
            msg += ")";
            bad(msg);
        }
    }
    if found["S"] + found["T"] > w - 3.0 {
        let msg = name;
        msg += ": S + T must be at most ";
        msg += shown(w - 3.0);
        msg += " mm, W - 3 (";
        msg += page();
        msg += ")";
        bad(msg);
    }
}

fn steps(spec, found) {                 // the counterbores as recipe parameters; a step that is not there keeps a harmless size
    let p = #{ near_on: 0, near2_on: 0, far_on: 0, near_d: 1.0, near_h: 1.0, near2_d: 1.0, near2_h: 1.0, far_d: 1.0, far_h: 1.0 };
    if spec == "V" { p.near_on = 1; p.near_d = found["Z"]; p.near_h = found["J"]; }
    if spec == "F" { p.far_on = 1; p.far_d = found["Z"]; p.far_h = found["J"]; }
    if spec == "Y" || spec == "WB" { p.near_on = 1; p.near_d = found["Q"]; p.near_h = found["S"]; }
    if spec == "Y" { p.far_on = 1; p.far_d = found["R"]; p.far_h = found["T"]; }
    if spec == "WB" { p.near2_on = 1; p.near2_d = found["R"]; p.near2_h = found["S"] + found["T"]; }
    p
}

fn screws(p, spec, shape, bore, od, hub_d, w, overall) {
    p.screw = 0;
    p.screw_x = w / 2.0;
    p.screw_reach = od / 2.0;
    if spec != "P" && spec != "PU" && spec != "N" { return p; }
    let key = thread_row(bore);
    p.screw = table("threads", key, "size");
    if shape != "A" { p.screw_reach = hub_d / 2.0; }
    if shape == "B" { p.screw_x = overall - 8.0; }
    if shape == "D" { p.screw_x = overall - 15.0; }
    p
}

fn hub_length(width, count) {
    if count <= 36 { return table("widths", width, "l_14_36"); }
    if count == 72 { return table("widths", width, "l_72"); }
    table("widths", width, "l_38_60")
}

fn describe(kind, teeth, width, shape, spec, value, bore) {
    let text = "MISUMI " + kind + " H type timing pulley (12.7 mm pitch), " + teeth + " teeth, belt " + table("widths", width, "belt_mm") + " mm, " + shape + " shape, ";
    text += spec + " bore " + value + " (" + shown(bore) + " mm), P.D. " + table("teeth", "T" + teeth, "pd") + " mm, 2019 US catalog p.1360. ";
    text += "The teeth are not drawn: a plain cylinder at the O.D. (appearance, approximate). https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    text
}

fn resolve(fields) {
    let kind = fields.kind.to_string().to_upper();
    let teeth = fields.teeth.to_string();
    let width = fields.width.to_string().to_upper();
    let shape = fields.shape.to_string().to_upper();
    let rest = fields.rest.to_string().to_upper();
    let head = kind + teeth + width + "-" + shape + "-";
    let name = head + rest;
    check_family(name, kind, teeth, width);
    let count = teeth.parse_int();
    check_shape(name, count, shape);
    let parts = rest.split("-");
    let both = split_spec(parts[0]);
    let spec = both[0];
    let value = both[1];
    check_spec(name, spec, shape);
    if !value_ok(spec, value) { grammar(name, head, spec); }
    let found = read_extras(name, head, spec, parts);
    check_bore(name, head, teeth, shape, spec, value);
    let bore = bore_mm(spec, value);
    let w = parse_float(cell("widths", width, "part_w"));
    let overall = w;
    if shape != "A" { overall = hub_length(width, count).to_float(); }
    if spec == "N" { check_keyway(name, head, value); }
    if spec == "P" || spec == "N" { check_thread(name, head, bore); }
    if spec == "V" || spec == "F" { check_stepped(name, teeth, spec, shape, bore, found, w, overall); }
    if spec == "Y" || spec == "WB" { check_both(name, teeth, spec, bore, found, w); }
    let p = screws(steps(spec, found), spec, shape, bore, parse_float(cell("teeth", "T" + teeth, "od")), parse_float(cell("teeth", "T" + teeth, "hub_d")), w, overall);
    p.bore = bore;
    p.key_on = 0;
    p.key_b = 6.0;
    p.key_t = 2.8;
    if spec == "N" {
        p.key_on = 1;
        p.key_b = parse_float(cell("keyways", value, "b"));
        p.key_t = parse_float(cell("keyways", value, "t"));
    }
    p.overall = overall;
    p.flanged = if shape == "D" { 0 } else { 1 };
    p.hub = if shape == "B" { 1 } else { 0 };
    let props = #{ part_number: name, material: table("types", kind, "material"), surface: table("types", kind, "surface"), description: describe(kind, teeth, width, shape, spec, value, bore) };
    #{ configuration: "T" + teeth + width, parameters: p, properties: props }
}

fn fields(configuration, parameters) {
    #{ kind: "ATP", teeth: "18", width: "H150", shape: "A", rest: "H20" }
}
