// MISUMI large bore Oldham couplings: 2019 US catalog pp.1110 and 1111. The checker reads the codes the
// same way (src/catalogue.py).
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
fn listed(items, wanted) {
    let found = false;
    for item in items.to_string().split("|") {
        if item == wanted { found = true; }
    }
    found
}
fn spelled(items) {
    let text = "";
    for item in items.to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn digits(text) {
    if text == "" { return false; }
    for c in text.split("") { if c != "" && !("0123456789".contains(c)) { return false; } }
    true
}
fn page_text(page) { "(2019 US catalog p." + page.to_string() + ")" }
fn not_a_code(text) {
    refuse("invalid", "`" + text + "` is not a MISUMI large bore Oldham couplings ordering code");
}
fn bore_text(token, prefix) {           // the number of a bore token without its prefix, or () when it is not one
    let text = token;
    if token.starts_with(prefix) { text = token.sub_string(3); }
    let parts = text.split(".");
    if parts.len() > 2 || !digits(parts[0]) || parts[0].len() > 2 || parts[0].starts_with("0") { return (); }
    if parts.len() == 1 { return parts[0]; }
    if !digits(parts[1]) || parts[1].len() != 1 { return (); }
    if parts[1] == "0" { return parts[0]; }
    parts[0] + "." + parts[1]
}
// [message, value, written]: the message is "" for a bore the page offers.
fn no_bore(message) { [message, 0.0, ""] }
fn not_listed(name, typ, size, key, text, prefix, on_range) {
    let bores = table("sizes", key, "bores");
    let side = prefix.sub_string(0, 1);
    let wrong = name + ": " + side + " bore " + text + " mm";
    wrong += " is not a listed bore of " + typ + size;
    let page = page_text(table("sizes", key, "page"));
    wrong += " " + page;
    wrong += "; listed: ";
    let names = spelled(bores);
    wrong += names;
    if !on_range { return no_bore(wrong); }
    let step = table("sizes", key, "step");
    let lo = table("sizes", key, "ldc_min");
    let hi = table("sizes", key, "ldc_max");
    wrong += "; a bore in " + step + " mm steps";
    wrong += " from " + lo + " to " + hi;
    wrong += " is ordered as " + prefix + text;
    no_bore(wrong)
}
fn out_of_range(name, typ, size, key, token, prefix) {
    let step = table("sizes", key, "step");
    let lo = table("sizes", key, "ldc_min");
    let hi = table("sizes", key, "ldc_max");
    let page = page_text(table("sizes", key, "page"));
    let wrong = name + ": " + token + ": " + prefix;
    wrong += " takes " + lo + " to " + hi;
    wrong += " mm in " + step + " mm steps";
    wrong += " for " + typ + size;
    wrong += " " + page;
    no_bore(wrong)
}
fn bore(name, typ, size, token, prefix) {
    let family = table("types", typ, "family");
    let key = family.to_string() + size;
    let step = table("sizes", key, "step").to_string();
    let text = bore_text(token, prefix);
    if text == () {
        let page = page_text(table("sizes", key, "page"));
        let wrong = name + ": " + token;
        wrong += " is not a bore; write a listed bore, or ";
        wrong += prefix + " and a size in " + step;
        wrong += " mm steps " + page;
        return no_bore(wrong);
    }
    let value = parse_float(text);
    let lo = parse_float(cell("sizes", key, "ldc_min"));
    let hi = parse_float(cell("sizes", key, "ldc_max"));
    let on_step = step == "0.1" || !text.contains(".");
    let on_range = on_step && value >= lo && value <= hi;
    if token.starts_with(prefix) {
        if on_range { return ["", value, prefix + text]; }
        return out_of_range(name, typ, size, key, token, prefix);
    }
    let bores = table("sizes", key, "bores");
    if listed(bores, text) { return ["", value, text]; }
    not_listed(name, typ, size, key, text, prefix, on_range)
}
fn alt_kind(token) {                    // KLH, KRH, LK or RK with a width of one or two digits, or ""
    for kind in ["KLH", "KRH", "LK", "RK"] {
        if !token.starts_with(kind) { continue; }
        let width = token.sub_string(kind.len());
        if digits(width) && width.len() <= 2 { return kind; }
    }
    ""
}
// Why an alteration token cannot be ordered here, or ""
fn alt_reason(name, typ, page, token, prefixed, have) {
    let kind = alt_kind(token);
    let wrong = name + ": " + token;
    if kind == "" {
        wrong += " is not a printed alteration; printed here: KLH, KRH, LK and RK ";
        return wrong + page;
    }
    if kind == "LK" || kind == "RK" {
        if typ != "MFJ" && typ != "MFJC" {
            wrong += " adds a keyway to a standard bore, for MFJ and MFJC only ";
            return wrong + page_text("1110");
        }
        if have[kind] != "" || (kind == "LK" && have["RK"] != "") {
            wrong = name + ": write each of LK and RK once, LK first ";
            return wrong + page;
        }
        return "";
    }
    let keyed = table("types", typ, "keyed").to_string();
    let side = "d2";
    if kind == "KLH" { side = "d1"; }
    if keyed == "no" {
        wrong += " changes the width of an existing keyway, for keyed bores only ";
        return wrong + page;
    }
    if keyed != "yes" && keyed != side {
        wrong += " changes the width of the " + side;
        wrong += " keyway; " + typ;
        wrong += " has none on " + side;
        return wrong + " " + page;
    }
    if prefixed {
        wrong += " cannot be combined with LDC or RDC ";
        return wrong + page;
    }
    if have[kind] != "" || (kind == "KLH" && have["KRH"] != "") {
        wrong = name + ": write each of KLH and KRH once, KLH first ";
        return wrong + page;
    }
    ""
}
fn band_row(text) {                     // the keyway row of a bore
    let value = parse_float(text);
    for band in ["17", "22", "30", "38"] {
        if value <= parse_float(cell("keyways", band, "d_max")) { return band; }
    }
    refuse("invalid", "no keyway row for a bore of " + value.to_string() + " mm");
}
fn short_number(value) {                // 5.0 -> 5
    let text = value.to_string();
    if text.ends_with(".0") { return text.sub_string(0, text.len() - 2); }
    text
}
fn width_reason(name, token, kind, value, page) {
    let printed = ();
    let side = "d2";
    if kind == "KLH" || kind == "LK" { side = "d1"; }
    if kind == "LK" || kind == "RK" {
        printed = short_number(table("keyways", band_row(value), "b"));
    } else {
        printed = table("klh", value, "b");
        if printed == () {
            let wrong = name + ": " + token;
            wrong += " is printed for a 22 or 30 mm bore only; ";
            wrong += side + " is " + value;
            wrong += " mm " + page;
            return wrong;
        }
    }
    let width = token.sub_string(kind.len());
    if width == printed.to_string() { return ""; }
    let wrong = name + ": the printed keyway width for a " + value;
    wrong += " mm bore is " + printed;
    wrong += "; did you mean " + kind;
    wrong += printed.to_string() + "?";
    wrong
}
// [message, widths by kind: KLH, KRH, LK, RK ("" when not ordered)]
fn alterations(name, typ, page, alts, v1, v2, prefixed) {
    let have = #{ KLH: "", KRH: "", LK: "", RK: "" };
    if alts == "" { return ["", have]; }
    for token in alts.split("-") {
        let wrong = alt_reason(name, typ, page, token, prefixed, have);
        if wrong != "" { return [wrong, have]; }
        let kind = alt_kind(token);
        let value = v2;
        if kind == "KLH" || kind == "LK" { value = v1; }
        wrong = width_reason(name, token, kind, value, page);
        if wrong != "" { return [wrong, have]; }
        have[kind] = token.sub_string(kind.len());
    }
    ["", have]
}
fn nothing(message) { [message, 0.0, "", 0.0, "", ()] }
fn no_size(name, typ, size, family, offered) {
    let page = page_text(table("families", family, "page"));
    let wrong = name + ": D " + size;
    wrong += " is not offered for " + typ;
    wrong += " " + page;
    wrong += "; offered: ";
    let names = spelled(offered);
    wrong += names;
    nothing(wrong)
}
fn swapped(name, typ, size, page, plain_order, first, second) {
    let wrong = name + ": d1 must not exceed d2 " + page;
    if plain_order {
        wrong += "; did you mean " + typ + size;
        wrong += "-" + second + "-" + first;
        wrong += "?";
    }
    nothing(wrong)
}
fn after(written, prefix) {             // LDC19.5 -> 19.5
    if written.starts_with(prefix) { return written.sub_string(3); }
    written
}
// Why the page does not offer the code, or what it stands for: [message, d1, written d1, d2, written d2, keyway widths]
fn read_parts(typ, size, first, second, alts) {
    let name = typ + size + "-" + first + "-" + second;
    if alts != "" { name += "-" + alts; }
    let family = table("types", typ, "family").to_string();
    let offered = table("families", family, "offered");
    if !listed(offered, size) { return no_size(name, typ, size, family, offered); }
    let page = page_text(table("sizes", family + size, "page"));
    let one = bore(name, typ, size, first, "LDC");
    if one[0] != "" { return nothing(one[0]); }
    let two = bore(name, typ, size, second, "RDC");
    if two[0] != "" { return nothing(two[0]); }
    let prefixed = one[2].starts_with("L") || two[2].starts_with("R");
    if one[1] > two[1] {
        let plain_order = alts == "" && !prefixed;
        return swapped(name, typ, size, page, plain_order, one[2], two[2]);
    }
    let low = after(one[2], "LDC");
    let high = after(two[2], "RDC");
    let wider = alterations(name, typ, page, alts, low, high, prefixed);
    [wider[0], one[1], one[2], two[1], two[2], wider[1]]
}
fn shaped(size, first, second) {
    if !digits(size) || size.len() > 3 { return false; }
    if first == "" || first.len() > 8 { return false; }
    second != "" && second.len() <= 8
}
fn is_code(typ, rest) {                 // rest: <D>-<d1>-<d2>[-<alterations>]
    let parts = rest.split("-");
    if parts.len() < 3 { return false; }
    let alts = "";
    for i in 3..parts.len() {
        if parts[i] == "" { return false; }
        if alts != "" { alts += "-"; }
        alts += parts[i];
    }
    if alts.len() > 16 || !shaped(parts[0], parts[1], parts[2]) { return false; }
    read_parts(typ, parts[0], parts[1], parts[2], alts)[0] == ""
}
fn after_separator(rest) {            // one separator between the type and D is not part of the code
    if rest.len() < 2 { return rest; }
    let first = rest.sub_string(0, 1);
    if first != "-" && first != "." { return rest; }
    let next = rest.sub_string(1, 1);
    if next == "-" || next == "." { return rest; }
    rest.sub_string(1)
}
fn empty_part(alts) {                   // KLH8--KRH10 or a trailing hyphen
    if alts == "" { return false; }
    for part in alts.split("-") {
        if part == "" { return true; }
    }
    false
}
fn tidy(whole) {                        // the type and the rest without the one separator between them
    for typ in ["MFJCGWK", "MFJGWK", "MFJCLK", "MFJCRK", "MFJCWK", "MFJWK", "MFJC", "MFJ"] {
        if !whole.starts_with(typ) { continue; }
        return typ + after_separator(whole.sub_string(typ.len()));
    }
    whole
}
fn not_modeled(other) {                 // always refuses
    let page = page_text(table("other_types", other, "page"));
    let text = other + ": not modeled; this generator reads couplings, not the spacer on its own ";
    refuse("not_modelled", text + page);
}
fn suggest(typ, rest) {                 // the code lacks a hyphen: names every real code with one more; always refuses
    let whole = typ + rest;
    for other in ["MFJS"] {
        if whole.starts_with(other) { not_modeled(other); }
    }
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(typ, code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { not_a_code(tidy(typ + rest)); }
    if names != "" { names += " or "; }
    refuse("invalid", typ + rest + ": did you mean " + names + last + "?");
}
fn keyway(text, wider) {                // [b, t] of a bore, or of the wider keyway KLH or KRH orders
    let value = parse_float(text);
    if wider != "" { return [parse_float(wider), parse_float(cell("klh", text, "t"))]; }
    for band in ["17", "22", "30", "38"] {
        if value <= parse_float(cell("keyways", band, "d_max")) {
            return [parse_float(cell("keyways", band, "b")), parse_float(cell("keyways", band, "t"))];
        }
    }
    refuse("invalid", "no keyway row for a bore of " + value.to_string() + " mm");
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    if fields.joined != () { suggest(typ, after_separator(fields.joined.to_string().to_upper())); }
    let size = fields.size_code.to_string();
    let first = fields.d1_code.to_string().to_upper();
    let second = fields.d2_code.to_string().to_upper();
    let alts = "";
    if fields.alts != () { alts = fields.alts.to_string().to_upper(); }
    if !shaped(size, first, second) {
        let rest = size + "-" + first + "-" + second;
        if alts != "" { rest += "-" + alts; }
        suggest(typ, rest);
    }
    if empty_part(alts) || alts.len() > 16 {
        let rest = size + "-" + first + "-" + second;
        not_a_code(typ + rest + "-" + alts);
    }
    let got = read_parts(typ, size, first, second, alts);
    if got[0] != "" { refuse("invalid", got[0]); }
    let number = typ + size + "-" + got[2] + "-" + got[4];
    let shown = "NONE";
    if alts != "" { number += "-" + alts; shown = alts; }
    let params = #{ part_type: typ, size_code: size, d1_code: got[2], d2_code: got[4], alts_code: shown, d1: got[1], d2: got[3] };
    let desc = "MISUMI " + number + " Oldham coupling, 2019 US catalog pp.1110-1111. Hubs: " + table("types", typ, "hub").to_string();
    desc += ", spacer: " + table("types", typ, "spacer").to_string() + ". Sizes the page does not print (hub tongues, clamp slit and screw bores) are scaled from the drawing (approximate);";
    desc += " threads are plain cylinders at M. https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: number, hub_material: table("types", typ, "hub"), spacer_material: table("types", typ, "spacer"), description: desc };
    let keyed = table("types", typ, "keyed").to_string();
    let widths = got[5];
    let sides = "";
    if keyed == "yes" || keyed == "d1" || widths.LK != "" {
        let one = keyway(after(got[2], "LDC"), widths.KLH);
        params.b1 = one[0];
        params.t1 = one[1];
        sides += "1";
    }
    if keyed == "yes" || keyed == "d2" || widths.RK != "" {
        let two = keyway(after(got[4], "RDC"), widths.KRH);
        params.b2 = two[0];
        params.t2 = two[1];
        sides += "2";
    }
    let row = size;                     // MFJ and MFJC..K: one row per D and keyed sides; MFJWK and MFJGWK per type
    if typ == "MFJWK" || typ == "MFJGWK" { row = typ + size; }
    else if typ != "MFJCGWK" && sides != "" { row += "-K" + sides; }
    #{ configuration: row, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    let alts = ();
    if parameters.alts_code != "NONE" { alts = parameters.alts_code; }
    #{ part_type: parameters.part_type, size_code: parameters.size_code, d1_code: parameters.d1_code, d2_code: parameters.d2_code, alts: alts }
}
