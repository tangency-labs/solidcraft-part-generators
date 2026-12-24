// MISUMI metal washers KWS of shape B: MISUMI 2019 US catalog p.2320. Sizes are compared in tenths of a millimeter.
fn tnum(tbl, row, col) {                // a number of a table; a missing one is refused by name
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    value.to_float()
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn tenths(text) {                       // tenths of a size written as 15 or 15.5, else -1
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) || parts[0].len() > 4 { return -1; }
    if parts[0].len() > 1 && parts[0].starts_with("0") { return -1; }
    let value = 10 * parse_int(parts[0]);
    if parts.len() == 1 { return value; }
    if !digits(parts[1]) || parts[1].len() != 1 { return -1; }
    value + parse_int(parts[1])
}
fn rem(a, b) { a - b * (a / b) }
fn shown(value) {
    let text = (value / 10).to_string();
    let tenth = rem(value, 10);
    if tenth != 0 { text += "." + tenth.to_string(); }
    text
}
fn one_decimal(value) {
    let text = (value / 10).to_string();
    text += "." + rem(value, 10).to_string();
    text
}
fn items(key) { table("lists", key, "items").to_string().split("|") }
fn has(list, wanted) {
    for item in list { if item == wanted { return true; } }
    false
}
fn spelled(list) {
    let text = "";
    for item in list {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn bad(text) { #{ error: text, loose: false } }
fn not_a_code(text) {
    let message = "`" + text + "` is not a MISUMI spacers, collars and washers ordering code";
    #{ error: message, loose: true }
}
fn on_grid(value, key) {
    if value < tnum("ranges", key, "lo").to_int() || value > tnum("ranges", key, "hi").to_int() { return false; }
    rem(value - tnum("ranges", key, "lo").to_int(), tnum("ranges", key, "step").to_int()) == 0
}
fn half(value) {                        // half of a length in tenths, written in millimeters
    if rem(value, 2) == 0 { return shown(value / 2); }
    let cents = rem(value, 20) * 5;
    let text = (value / 20).to_string() + ".";
    if cents < 10 { text += "0"; }
    text + cents.to_string()
}
fn neighbors(value, key) {
    let low = tnum("ranges", key, "lo").to_int();
    if value < low { return shown(low); }
    if value > tnum("ranges", key, "hi").to_int() { return shown(tnum("ranges", key, "hi").to_int()); }
    let below = value - rem(value - low, tnum("ranges", key, "step").to_int());
    shown(below) + " or " + shown(below + tnum("ranges", key, "step").to_int())
}
fn rule_b(d, v, x) {
    if 2 * x < v + 40 { return "shape B needs X at least V/2+2 = " + shown((v + 40) / 2) + " mm"; }
    if 2 * x > d - 20 { return "shape B needs X at most D/2-1 = " + half(d - 20) + " mm"; }
    ""
}
fn rule_c(d, v, x) {
    if x < v + 40 { return "shape C needs X at least V+4 = " + shown(v + 40) + " mm"; }
    if x > d - 20 { return "shape C needs X at most D-2 = " + shown(d - 20) + " mm"; }
    ""
}
fn rule_d(d, v, x) {
    if x < v + 20 { return "shape D needs X at least V+2 = " + shown(v + 20) + " mm"; }
    if x > d - v - 30 { return "shape D needs X at most D-V-3 = " + shown(d - v - 30) + " mm"; }
    ""
}
fn shape_problem(shape, d, v, x) {      // the printed rule of the shape that D, V and X (tenths) break, or ""
    if shape == "A" && d - v < 60 {
        let text = "shape A needs (D-V)/2 of at least 3, so V at most " + shown(d - 60);
        return text + " mm for D " + shown(d);
    }
    if shape == "B" { return rule_b(d, v, x); }
    if shape == "C" { return rule_c(d, v, x); }
    if (shape == "D" || shape == "E") && 2 * v > d - 80 {
        return "shape " + shape + " needs V at most D/2-4 = " + half(d - 80) + " mm";
    }
    if shape == "D" { return rule_d(d, v, x); }
    if shape == "E" && 2 * x > d - v - 30 { return "shape E needs X at most (D-V)/2-1.5 = " + half(d - v - 30) + " mm"; }
    ""
}
fn written_form(shape) {
    if shape == "A" { return "D<D>-V<V>-T<T>"; }
    "D<D>-V<V>-X<X>-T<T>"
}
fn value_problem(d, v, x, t, has_x, text) {
    let p = " (2019 US catalog p.2320)";
    let key = "kws_D_low";
    if d >= tnum("ranges", "kws_D_high", "lo").to_int() { key = "kws_D_high"; }
    if !on_grid(d, key) {
        let near = "20.5 or 21";
        if d <= 205 || d >= 210 { near = neighbors(d, key); }
        let message = text + ": D " + shown(d) + " is not offered: 10.0 to 20.5 in 0.5 mm steps, or 21 to 50 in 1 mm steps; ";
        return message + "order " + near + p;
    }
    if !on_grid(v, "kws_V") {
        let message = text + ": V " + shown(v) + " is not offered: 3 to 30 in 1 mm steps; order " + neighbors(v, "kws_V");
        return message + p;
    }
    if has_x && !on_grid(x, "kws_X") { return text + ": X " + shown(x) + " is outside the printed 4.0 to 48.0 mm" + p; }
    if !on_grid(t, "kws_T") { return text + ": T " + shown(t) + " is outside the printed 3.0 to 10.0 mm" + p; }
    ""
}
fn letters_of(parts, count) {
    let text = "";
    for i in 1..count + 1 {
        if parts[i] == "" { text += "?"; } else { text += parts[i].sub_string(0, 1); }
    }
    text
}
fn form_problem(typ, shape, parts, count, hard, text) {
    let p = " (2019 US catalog p.2320)";
    let letters = "DVXT";
    if shape == "A" { letters = "DVT"; }
    let got = letters_of(parts, count);
    if shape == "A" && got == "DVXT" {
        let without = typ + "-A-" + parts[1] + "-" + parts[2] + "-" + parts[4];
        if hard { without += "-HH"; }
        return text + ": shape A has no X" + p + "; order " + without;
    }
    if got != letters {
        let message = text + ": shape " + shape + " is written ";
        message += typ + "-" + shape + "-";
        message += written_form(shape) + p;
        return message;
    }
    ""
}
fn sizes(parts, count, text) {          // #{ error, d, v, x, t } in tenths
    let out = #{ error: "", d: 0, v: 0, x: 0, t: 0 };
    for i in 1..count + 1 {
        let letter = parts[i].sub_string(0, 1);
        let value = tenths(parts[i].sub_string(1));
        if value < 0 {
            out.error = text + ": " + letter + " is not a number in 0.1 mm steps at most (2019 US catalog p.2320)";
            return out;
        }
        if letter == "D" { out.d = value; }
        if letter == "V" { out.v = value; }
        if letter == "X" { out.x = value; }
        if letter == "T" { out.t = value; }
    }
    out
}
fn alteration_problem(typ, shape, hard, text) {
    let p = " (2019 US catalog p.2320)";
    if hard && typ != "KWSB" && typ != "KWSC" { return text + ": HH is offered for KWSB and KWSC only" + p; }
    if hard && shape != "A" { return text + ": HH hardens the washer of shape A only" + p; }
    ""
}
fn written_rest(shape, d, v, x, t, hard) {
    let rest = "-" + shape + "-D";
    if d <= 205 { rest += one_decimal(d); } else { rest += (d / 10).to_string(); }
    rest += "-V" + (v / 10).to_string();
    if shape != "A" { rest += "-X" + one_decimal(x); }
    rest += "-T" + one_decimal(t);
    if hard { rest += "-HH"; }
    rest
}
fn read_kws(typ, parts, text) {
    if parts.len() == 0 || parts[0] == "" { return not_a_code(text); }
    let shape = parts[0];
    let p = " (2019 US catalog p.2320)";
    if !has(items("shapes"), shape) {
        let message = text + ": shape " + shape + " is not listed" + p + "; listed: ";
        return bad(message + spelled(items("shapes")));
    }
    let count = parts.len() - 1;
    let hard = count > 0 && parts[count] == "HH";
    if hard { count = count - 1; }
    let wrong = form_problem(typ, shape, parts, count, hard, text);
    if wrong != "" { return bad(wrong); }
    let s = sizes(parts, count, text);
    if s.error != "" { return bad(s.error); }
    wrong = value_problem(s.d, s.v, s.x, s.t, shape != "A", text);
    if wrong != "" { return bad(wrong); }
    wrong = alteration_problem(typ, shape, hard, text);
    if wrong != "" { return bad(wrong); }
    let broken = shape_problem(shape, s.d, s.v, s.x);
    if broken != "" { return bad(text + ": " + broken + p); }
    let rest = written_rest(shape, s.d, s.v, s.x, s.t, hard);
    #{ error: "", row: shape, rest: rest, d: s.d, v: s.v, x: s.x, t: s.t, hard: hard }
}
fn middle(upper, lower) {
    (tnum("drawing", upper, "value") + tnum("drawing", lower, "value")) / 2.0
}
// Reads the code without refusing: #{ error, loose } or the row and the values. The checker gives the same words (src/catalogue.py).
fn read(code) {
    let typ = "";
    for name in items("types") {
        if code.starts_with(name) { typ = name; break; }
    }
    if typ == "" { return not_a_code(code); }
    let tail = code.sub_string(typ.len());
    if tail.starts_with("-") { tail = tail.sub_string(1); }
    let text = typ + tail;
    if tail != "" { text = typ + "-" + tail; }
    let parts = tail.split("-");
    let family = table("types", typ, "family");
    read_kws(typ, parts, text)
}
fn starts_zero(text) {                  // a part that begins with 0 and a further digit: never suggested
    for part in text.split("-") {
        if part.len() > 1 && part.starts_with("0") && digits(part.sub_string(1, 1)) { return true; }
    }
    false
}
fn suggest(code) {                      // the codes that one more hyphen makes of `code`, written out, or ""
    let names = "";
    let last = "";
    for i in 1..code.len() {
        if code.sub_string(i - 1, 1) == "-" || code.sub_string(i, 1) == "-" { continue; }
        let candidate = code.sub_string(0, i) + "-" + code.sub_string(i);
        if starts_zero(candidate) || read(candidate).error != "" { continue; }
        if last != "" {
            if names != "" { names += ", "; }
            names += last;
        }
        last = candidate;
    }
    if last == "" { return ""; }
    if names != "" { names += " or "; }
    code + ": did you mean " + names + last + "?"
}
fn checked(code) {
    let part = read(code);
    if part.error == "" { return part; }
    if part.loose {
        let near = suggest(code);
        if near != "" { refuse("invalid", near); }
    }
    refuse("invalid", part.error);
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let part = checked(typ + fields.rest.to_string().to_upper());
    let number = typ + part.rest;
    let material = table("types", typ, "material");
    let surface = table("types", typ, "surface");
    if part.row != "B" { refuse("invalid", "`" + number + "` is not a MISUMI spacers, collars and washers ordering code"); }
    let outer = part.d.to_float() / 10.0 + middle("kws_D_upper", "kws_D_lower");
    let hole = part.v.to_float() / 10.0 + middle("kws_V_upper", "kws_V_lower");
    let params = #{ part_type: typ, code_rest: part.rest, outer_d: outer, hole_d: hole, thickness: part.t.to_float() / 10.0, x_size: part.x.to_float() / 10.0 };
    let desc = "MISUMI " + number + " metal washer of shape B, 2019 US catalog p.2320.";
    desc += " The edges are drawn sharp (the page prints C0.5 or less).";
    if part.hard { desc += " HH: hardened to 45 to 50 HRC; no change of shape."; }
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: number, material: material, surface: surface, description: desc };
    #{ configuration: part.row, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, rest: parameters.code_rest }
}
