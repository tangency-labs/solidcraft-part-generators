// MISUMI panel rails, rail connectors, sheet holders, slide spacer and sliding door extrusions: 2019 US catalog p.2910-2911 and p.2981.
// The checker reads the codes on its own (src/catalogue.py) and gives the same words.
fn text_of(row, col) {
    let value = table("profiles", row, col);
    if value == () { return ""; }
    value.to_string()
}
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    if type_of(value) == "string" { return parse_float(value); }
    value.to_float()
}
fn page_of(key) { "(2019 US catalog p." + text_of(key, "page") + ")" }
fn whole(value) {                       // 1000.0 -> "1000", 1000.5 -> "1000.5"
    let text = value.to_string();
    if text.ends_with(".0") { return text.sub_string(0, text.len() - 2); }
    text
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn length_ok(length, half) {            // digits, at most one decimal: 0, or 5 where half millimeters are offered
    let parts = length.split(".");
    if parts.len() > 2 || !digits(parts[0]) { return false; }
    if parts[0].starts_with("0") || parts[0].len() > 6 { return false; }
    if parts.len() == 1 { return true; }
    if parts[1].len() != 1 { return false; }
    parts[1] == "0" || (half && parts[1] == "5")
}
fn joined_from(parts, first) {
    let text = "";
    for i in first..parts.len() {
        if i > first { text += "-"; }
        text += parts[i];
    }
    text
}
fn split_rest(rest) {
    if rest == "" { return []; }
    rest.split("-")
}
fn fixed_problem(key, rest, name) {     // HRLSP: one length, no length in the code
    if rest == "" { return ""; }
    if rest == "SET" {
        return name + ": HRLSP-SET is a set of 30 pieces, not one part; insert HRLSP " + page_of(key);
    }
    let text = name + ": HRLSP is sold " + whole(tnum("profiles", key, "length_fixed"));
    text + " mm long only; did you mean HRLSP " + page_of(key) + "?"
}
fn size_problem(key, parts, name) {     // the door extrusions carry 2020 or 3030 in the part number
    let size = text_of(key, "size");
    if parts.len() > 0 && parts[0] == size { return ""; }
    let first = 0;
    if parts.len() > 0 && (parts[0] == "2020" || parts[0] == "3030") { first = 1; }
    let tail = joined_from(parts, first);
    if tail == "" { tail = "1000"; }
    let typ = text_of(key, "type");
    let text = name + ": the part number is " + typ + "; did you mean ";
    text + typ + "-" + tail + " " + page_of(key) + "?"
}
fn alteration_problem(key, alts, name) {
    if alts.len() == 0 { return ""; }
    let joined = joined_from(alts, 0);
    if text_of(key, "tap") == "" {
        let text = name + ": " + joined + " is not offered; end tapping is printed for HFHRF and HFHRT only";
        return text + " (2019 US catalog p.2981)";
    }
    if joined == "LTP-RTP" || joined == "RTP-LTP" {
        return name + ": tapping on both ends is ordered as TPW (2019 US catalog p.2981)";
    }
    if alts.len() != 1 || (joined != "LTP" && joined != "RTP" && joined != "TPW") {
        return name + ": alteration " + joined + " is not printed; printed: LTP, RTP, TPW (2019 US catalog p.2981)";
    }
    ""
}
fn length_problem(key, length, name) {
    let half = tnum("profiles", key, "length_step") == 0.5;
    if !length_ok(length, half) {
        let steps = "1";
        if half { steps = "0.5"; }
        return name + ": L " + length + " is not a length in " + steps + " mm steps " + page_of(key);
    }
    let value = parse_float(length);
    let low = tnum("profiles", key, "length_min");
    let high = tnum("profiles", key, "length_max");
    if value < low || value > high {
        let text = name + ": L " + length + " mm is outside the printed range ";
        return text + whole(low) + " to " + whole(high) + " mm " + page_of(key);
    }
    ""
}
// Why the catalog does not offer the code, or "" when it does.
fn problem(key, rest) {
    let name = key;
    if rest != "" { name += "-" + rest; }
    if text_of(key, "length_fixed") != "" { return fixed_problem(key, rest, name); }
    let parts = split_rest(rest);
    if text_of(key, "size") != "" {
        let wrong = size_problem(key, parts, name);
        if wrong != "" { return wrong; }
        parts.remove(0);
    }
    if parts.len() == 0 {
        let text = name + ": a length L in mm is missing, such as " + text_of(key, "type");
        return text + "-1000 " + page_of(key);
    }
    let wrong = length_problem(key, parts[0], name);
    if wrong != "" { return wrong; }
    parts.remove(0);
    alteration_problem(key, parts, name)
}
fn suggest(key, tail) {                 // the hyphen after the type is missing: always refuses
    if problem(key, tail) == "" { refuse("invalid", key + tail + ": did you mean " + key + "-" + tail + "?"); }
    refuse("invalid", "`" + key + tail + "` is not a MISUMI panel rails and sheet holders ordering code");
}
fn resolve(fields) {
    let key = fields.part_type.to_string().to_upper();
    if fields.joined != () { suggest(key, fields.joined.to_upper()); }
    let rest = "";
    if fields.rest != () { rest = fields.rest.to_upper(); }
    let wrong = problem(key, rest);
    if wrong != "" { refuse("invalid", wrong); }

    let parts = split_rest(rest);
    if text_of(key, "size") != "" { parts.remove(0); }
    let number = text_of(key, "type");
    let length = 0.0;
    let alt = "";
    if text_of(key, "length_fixed") != "" {
        length = tnum("profiles", key, "length_fixed");
    } else {
        length = parse_float(parts[0]);
        number += "-" + whole(length);
        if parts.len() > 1 { alt = parts[1]; number += "-" + alt; }
    }
    let tap_l = 0;
    let tap_r = 0;
    if alt == "LTP" || alt == "TPW" { tap_l = 1; }
    if alt == "RTP" || alt == "TPW" { tap_r = 1; }
    let desc = "MISUMI " + number + ", " + text_of(key, "name") + ", 2019 US catalog p." + text_of(key, "page");
    desc += ". Unprinted lips, barbs and core details are read from the drawing and not guaranteed.";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ kind: tnum("profiles", key, "kind").to_int(), length: length, tap_l: tap_l, tap_r: tap_r };
    let props = #{ part_number: number, material: text_of(key, "material"), surface: text_of(key, "surface"), description: desc };
    #{ configuration: key, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let key = table("kinds", parameters.kind.to_int().to_string(), "profile").to_string();
    let rest = "";
    if text_of(key, "length_fixed") == "" {
        rest = whole(parameters.length.to_float());
        if text_of(key, "size") != "" { rest = text_of(key, "size") + "-" + rest; }
        let l = parameters.tap_l.to_int();
        let r = parameters.tap_r.to_int();
        if l == 1 && r == 1 { rest += "-TPW"; }
        else if l == 1 { rest += "-LTP"; }
        else if r == 1 { rest += "-RTP"; }
    }
    if rest == "" { return #{ part_type: key }; }
    #{ part_type: key, rest: rest }
}
