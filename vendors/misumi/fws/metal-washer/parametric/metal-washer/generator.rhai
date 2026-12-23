// MISUMI configurable metal washers: 2019 US catalog pp.2310 and 2311 (edition with the added specifications).
// Sizes are compared in tenths of a millimeter. The checker gives the same words (src/catalogue.py).
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn zeros(text) {
    for c in text.split("") { if c != "" && c != "0" { return false; } }
    true
}
fn size(text) {                         // tenths of a size written as 15, 15.5 or 50.0, else -1
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) || parts[0].len() > 3 { return -1; }
    let tenths = 10 * parse_int(parts[0]);
    if parts.len() == 1 { return tenths; }
    if !digits(parts[1]) || !zeros(parts[1].sub_string(1)) { return -1; }
    tenths + parse_int(parts[1].sub_string(0, 1))
}
fn shown(tenths) {
    let text = (tenths / 10).to_string();
    let tenth = tenths - 10 * (tenths / 10);
    if tenth != 0 { text += "." + tenth.to_string(); }
    text
}
fn written(text) {
    let value = size(text);
    if value < 0 { return text; }
    shown(value)
}
fn limit(key) { table("limits", key, "tenths").to_int() }
fn entries(key) { table("lists", key, "items").to_string().split("|") }
fn field(entry, index) { parse_int(entry.split(":")[index]) }
fn on_grid(value, entry) {
    let low = field(entry, 0);
    let high = field(entry, 1);
    let step = field(entry, 2);
    if value < low || value > high { return false; }
    step == 0 || (value - low) % step == 0
}
fn band(d) {
    for entry in entries("d") { if d >= 0 && on_grid(d, entry) { return entry; } }
    ""
}
fn bore_offered(v) {
    for entry in entries("v") { if v >= 0 && on_grid(v, entry) { return true; } }
    false
}
fn step_value(key, d) {                 // the second field of the first entry whose first field is at least d
    for entry in entries(key) { if d <= field(entry, 0) { return field(entry, 1); } }
    0
}
fn key_entry(v) {
    for entry in entries("keyway") { if v <= field(entry, 0) { return entry; } }
    ""
}
fn split_after(token, kind) {
    let rest = "";
    if token.len() > kind.len() { rest = token.sub_string(kind.len()); }
    [kind, rest]
}
fn split_token(token) {                 // [kind, value text]; kind "" when it is not printed
    for kind in ["WSC", "WCC", "WCV", "WVE", "VKC", "DKC", "HKC", "KC", "SC", "CC", "CV"] {
        if token.starts_with(kind) {
            return split_after(token, kind);
        }
    }
    ["", token]
}
fn is_one_of(kind, list) {
    for item in list { if item == kind { return true; } }
    false
}
fn d_text(name, texts) {
    name + ": D " + texts[0] + " is not offered: 4 to 20 in 0.5 steps, or 21 to 100 in 1 mm steps (2019 US catalog p.2310)"
}
fn d_problem(typ, d, name, texts) {
    if band(d) == "" { return d_text(name, texts); }
    let most = table("types", typ, "d_max").to_int();
    if d <= most { return ""; }
    if typ == "FWSAA" {
        return name + ": FWSAA is offered only up to D 60 (the footnote prints it as FWASSA) (2019 US catalog p.2311)";
    }
    name + ": " + typ + " is offered only up to D " + shown(most) + " (2019 US catalog p.2310-2311)"
}
fn v_problem(typ, d, v, name, texts) {
    if !bore_offered(v) {
        return name + ": V " + texts[1] + " is not offered: 0 (no hole), 2, 2.6, or 3 to 90 in 0.5 steps (2019 US catalog p.2310)";
    }
    let class = table("types", typ, "wall").to_string();
    if class == "none" {
        if v < d { return ""; }
        return name + ": V " + shown(v) + " is not smaller than D " + shown(d) + " (2019 US catalog p.2311)";
    }
    let less = step_value("wall-" + class, d);
    if v == 0 || v <= d - less { return ""; }
    let note = "";
    if class == "al" { note = " in 2017 aluminum"; }
    let text = name + ": V " + shown(v) + " leaves too little wall: D " + shown(d);
    text + note + " takes V up to " + shown(d - less) + " (2019 US catalog p.2310)"
}
fn t_problem(typ, d, t, name, texts) {
    let entry = band(d);
    let low = field(entry, 3);
    let high = field(entry, 4);
    if t < low || t > high {
        let text = name + ": T " + texts[2] + " is not offered: D " + shown(d);
        return text + " takes T " + shown(low) + " to " + shown(high) + " in 0.1 steps (2019 US catalog p.2310)";
    }
    let least = table("types", typ, "t_min").to_int();
    if t >= least { return ""; }
    let text = name + ": T " + shown(t) + " is below " + shown(least);
    text + ", the least printed for " + table("types", typ, "material").to_string() + " (2019 US catalog p.2310)"
}
fn flat_problem(kind, value, d, v) {
    if d <= limit("flat_d_over") { return kind + " is not available for D 4 to 8"; }
    if value < 0 || value % 10 != 0 { return kind + " goes in 1 mm steps"; }
    if kind == "SC" {
        if 2 * value < v + 2 * limit("sc_over_half_v") { return "SC must be V/2+2 or more"; }
        if 2 * value >= d { return "SC " + shown(value) + " does not cut the outer diameter: it must be under D/2"; }
        return "";
    }
    if value < v + limit("wsc_over_v") { return "WSC must be V+4 or more"; }
    if value >= d { return "WSC " + shown(value) + " does not cut the outer diameter: it must be under D"; }
    ""
}
fn key_problem(d, v) {
    if d > limit("kc_d_max") { return "KC is not available for D 61 to 100"; }
    if v < limit("kc_v_min") { return "KC needs V 8 or more"; }
    let entry = key_entry(v);
    if entry == "" { return "KC is printed up to V 44"; }
    let need = field(entry, 3);
    if d - v < need { return "KC needs D-V " + shown(need) + " or more for V " + shown(v); }
    ""
}
fn tolerance_problem(typ, kind, d, v, t) {
    if typ == "FWSSAB" { return kind + " is not applicable for FWSSAB"; }
    if kind == "VKC" && (d < limit("vkc_d_min") || v < limit("vkc_v_min")) { return "VKC needs D 6 or more and V 3 or more"; }
    if d < limit("od_d_min") { return kind + " needs D 6 or more"; }
    let need = step_value("gap", d);
    if d - v < need { return kind + " needs D-V " + shown(need) + " or more for D " + shown(d); }
    if kind != "VKC" && d >= limit("od_thick_d") && t < limit("od_thick_t") { return kind + " needs T 1.5 or more when D is 43 or more"; }
    ""
}
fn chamfer_problem(kind, value, d, v, t) {
    if d > limit("chamfer_d_max") { return kind + " is printed for D 20 or less"; }
    let step = limit("chamfer_step");
    if value < step || value % step != 0 { return kind + " goes in 0.5 mm steps"; }
    if kind.ends_with("CV") && v == 0 { return kind + " chamfers the hole, and V is 0"; }
    let sides = 1;
    if kind.starts_with("W") { sides = 2; }
    if t - sides * value < limit("chamfer_left") { return kind + shown(value) + " leaves T-" + shown(sides * value) + " under 5"; }
    let less = limit("chamfer_large_wall");
    if d <= limit("chamfer_small_d") { less = limit("chamfer_small_wall"); }
    if 2 * value >= d - v - 2 * less { return kind + shown(value) + " is too large: it must be under (D-V)/2-" + shown(less); }
    ""
}
fn bore_problem(value, d, v) {
    if v == 0 { return "WVE changes the hole, and V is 0"; }
    if value < 0 { return "WVE goes in 0.1 mm steps"; }
    if value <= limit("wve_over") { return "WVE must be over 13"; }
    if value >= d { return "WVE " + shown(value) + " is not smaller than D " + shown(d); }
    ""
}
fn example(kind) {
    if kind == "WVE" { return "15.2"; }
    if is_one_of(kind, ["CC", "WCC", "CV", "WCV"]) { return "1"; }
    "10"
}
fn one_problem(typ, token, d, v, t) {
    let parts = split_token(token);
    let kind = parts[0];
    let text = parts[1];
    if kind == "" { return "alteration " + token + " is not printed; printed: KC, SC, WSC, VKC, DKC, HKC, CC, WCC, CV, WCV, WVE"; }
    if !is_one_of(kind, ["SC", "WSC", "CC", "WCC", "CV", "WCV", "WVE"]) {
        if text != "" { return kind + " takes no value"; }
        if kind == "KC" { return key_problem(d, v); }
        return tolerance_problem(typ, kind, d, v, t);
    }
    if text == "" { return kind + " needs a value, such as " + kind + example(kind); }
    let value = size(text);
    if kind.ends_with("SC") { return flat_problem(kind, value, d, v); }
    if kind == "WVE" { return bore_problem(value, d, v); }
    chamfer_problem(kind, value, d, v, t)
}
fn pair_problem(a, b) {
    let x = split_token(a)[0];
    let y = split_token(b)[0];
    if x == "" || y == "" { return ""; }
    if x == y { return x + " is written twice"; }
    let outer = ["CC", "WCC"];
    let inner = ["CV", "WCV"];
    if (is_one_of(x, outer) && is_one_of(y, inner)) || (is_one_of(y, outer) && is_one_of(x, inner)) {
        return "CC/WCC and CV/WCV cannot be used together";
    }
    if (x == "VKC" && y == "WVE") || (y == "VKC" && x == "WVE") { return "WVE cannot be used with VKC"; }
    if (x == "DKC" && y == "HKC") || (y == "DKC" && x == "HKC") { return "DKC and HKC both set the O.D. tolerance"; }
    let tolerance = ["VKC", "DKC", "HKC"];
    if is_one_of(x, tolerance) || is_one_of(y, tolerance) { return ""; }
    "the combination of " + a + " and " + b + " is not modeled"
}
fn hole_drawn(v, tokens) {
    for token in tokens {
        let parts = split_token(token);
        if parts[0] == "WVE" && size(parts[1]) > 0 { return size(parts[1]); }
    }
    v
}
fn token_written(token) {
    let parts = split_token(token);
    if parts[0] == "" || parts[1] == "" { return token; }
    parts[0] + written(parts[1])
}
fn base_problem(typ, texts, name) {
    let d = size(texts[0]);
    let wrong = d_problem(typ, d, name, texts);
    if wrong != "" { return wrong; }
    wrong = v_problem(typ, d, size(texts[1]), name, texts);
    if wrong != "" { return wrong; }
    t_problem(typ, d, size(texts[2]), name, texts)
}
fn problem(typ, texts, tokens, name) {
    let wrong = base_problem(typ, texts, name);
    if wrong != "" { return wrong; }
    if tokens.len() == 2 {
        wrong = pair_problem(tokens[0], tokens[1]);
        if wrong != "" { return name + ": " + wrong + " (2019 US catalog p.2311)"; }
    }
    for token in tokens {
        let hole = size(texts[1]);
        if is_one_of(split_token(token)[0], ["VKC", "DKC", "HKC"]) { hole = hole_drawn(hole, tokens); }
        wrong = one_problem(typ, token, size(texts[0]), hole, size(texts[2]));
        if wrong != "" { return name + ": " + wrong + " (2019 US catalog p.2311)"; }
    }
    ""
}
fn not_a_code() {
    refuse("invalid", "not a MISUMI metal washer ordering code; write it as FWS-D10-V5-T2: the type, then D, V and T (2019 US catalog p.2310)");
}
fn shaped(text) {                       // the text of D, V or T: digits and dots
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789.".contains(c)) { return false; } }
    true
}
fn plain(token) {                       // the text of an alteration: letters, digits and dots
    if token == "" { return false; }
    for c in token.split("") { if c != "" && !("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.".contains(c)) { return false; } }
    true
}
fn tokens_of(fields) {
    let tokens = [];
    if fields.alt != () { tokens.push(fields.alt.to_string().to_upper()); }
    if fields.alt2 != () { tokens.push(fields.alt2.to_string().to_upper()); }
    for token in tokens { if !plain(token) { not_a_code(); } }
    tokens
}
fn form(tokens, v) {                    // the configuration row and the values its features are drawn with
    let out = #{ shape: "", value: 0, bore: v, key_b: 30, key_t: 20 };
    for token in tokens {
        let parts = split_token(token);
        if parts[0] == "WVE" { out.bore = size(parts[1]); continue; }
        if is_one_of(parts[0], ["VKC", "DKC", "HKC"]) { continue; }
        out.shape = parts[0];
        if parts[1] != "" { out.value = size(parts[1]); }
        if parts[0] == "KC" {
            let entry = key_entry(v);
            out.key_b = field(entry, 1);
            out.key_t = field(entry, 2);
        }
    }
    out
}
fn resolve(fields) {
    if fields.joined != () { not_a_code(); }
    let typ = fields.part_type.to_string();
    let texts = [fields.d_code.to_string(), fields.v_code.to_string(), fields.t_code.to_string()];
    for text in texts { if !shaped(text) { not_a_code(); } }
    let tokens = tokens_of(fields);
    let number = typ + "-D" + written(texts[0]) + "-V" + written(texts[1]) + "-T" + written(texts[2]);
    for token in tokens { number += "-" + token_written(token); }
    let wrong = problem(typ, texts, tokens, number);
    if wrong != "" { refuse("invalid", wrong); }

    let d = size(texts[0]);
    let v = size(texts[1]);
    let made = form(tokens, v);
    let row = "solid";
    let bore = d / 20.0;
    if made.bore > 0 { row = "bored"; bore = made.bore / 10.0; }
    if made.shape != "" { row += "-" + made.shape; }
    let chamfer = 0.5;
    let flat = d / 40.0;
    if made.shape.ends_with("CC") || made.shape.ends_with("CV") { chamfer = made.value / 10.0; }
    if made.shape == "SC" { flat = made.value / 10.0; }
    if made.shape == "WSC" { flat = made.value / 20.0; }
    let desc = "MISUMI " + number + " metal washer, 2019 US catalog pp.2310-2311. D and V are drawn at their nominal values; V0 has no hole.";
    desc += " The edge chamfers printed only as a largest value (C0.2 or C0.5 or less) are not drawn.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let alt = "NONE";
    let alt2 = "NONE";
    if tokens.len() > 0 { alt = token_written(tokens[0]); }
    if tokens.len() > 1 { alt2 = token_written(tokens[1]); }
    let params = #{ part_type: typ, d_code: written(texts[0]), v_code: written(texts[1]), t_code: written(texts[2]), alt_code: alt, alt2_code: alt2,
        outer: d / 10.0, bore: bore, thick: size(texts[2]) / 10.0, chamfer: chamfer, flat: flat, key_b: made.key_b / 10.0, key_t: made.key_t / 10.0 };
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: desc };
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let alt = ();
    let alt2 = ();
    if parameters.alt_code != "NONE" { alt = parameters.alt_code; }
    if parameters.alt2_code != "NONE" { alt2 = parameters.alt2_code; }
    #{ part_type: parameters.part_type, d_code: parameters.d_code, v_code: parameters.v_code, t_code: parameters.t_code, alt: alt, alt2: alt2 }
}
