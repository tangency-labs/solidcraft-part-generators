fn number(value) {
    let text = value.to_string();
    parse_float(text)
}
fn digit_ok(digit) {
    let text = digit.to_string();
    !"0123456789".contains(text)
}
// Stepped and tapped shafts with wrench flats, US printed pages 248 (one end) and 252 (both ends).
fn whole(text) {
    let padded = text.len() > 1 && text.starts_with("0");
    let rule_1 = text == "" || padded;
    if rule_1 { return false; }
    for digit in text.chars() {
        let rule_2 = digit_ok(digit);
        if rule_2 { return false; }
    }
    true
}
fn tnum(tbl, key, column) {
    let label = tbl + "/" + key;
    label += "/" + column;
    let missing = "a table value the reader needs is missing: " + label;
    missing += " has no value";
    let cell = table(tbl, key, column);
    let rule_3 = cell == () || cell.to_string() == "";
    if rule_3 {
        refuse("invalid", missing);
    }
    let receiver_1 = cell.to_string();
    number(receiver_1)
}
fn order_problem(family, rest) {
    let changed = rest.contains("-MD");
    if changed { return undrawn("thread alteration MD is not modeled (US pp.249, 253)"); }
    let order = "L-F-P-M-SC[-LKC]";
    if family == "PH" { order = "L-F-P-M-T-SC[-LKC]"; }
    unread("invalid", "stepped types are ordered " + order + " (US pp.248, 252); F, P, T and SC in 1 mm increments")
}
// The whole number after these letters, "" when the part is written in another way.
fn after(part, letters) {
    if !part.starts_with(letters) { return ""; }
    let count = letters.len();
    let text = part.sub_string(count);
    let good = whole(text);
    if !good { return ""; }
    text
}
// The parts of <size>-<L>-F-P-M[-T]-SC[-<alteration>...]; `sc` stays "" when they are not in this order.
fn split_code(rest) {
    let size = ""; let length = ""; let f = ""; let p = ""; let m = ""; let t = ""; let sc = "";
    let options = [];
    let at = 0;
    for part in rest.split("-") {
        at += 1;
        let done = sc != "";
        if done { options.push(part); continue; }
        if at == 1 { size = part; }
        if at == 2 { length = part; }
        let third = at == 3;
        if third { f = after(part, "F"); }
        let fourth = at == 4;
        if fourth { p = after(part, "P"); }
        let tapped = at == 5 && part.starts_with("M");
        if tapped { m = part.sub_string(1); }
        let good = only(m, "0123456789.");
        let gap = f == "" || p == "";
        if gap { good = false; }
        let sixth = at == 6;
        if sixth { t = after(part, "T"); }
        let place = at == 6;
        if t != "" { place = at == 7; }
        let last = good && place;
        if last { sc = after(part, "SC"); }
    }
    #{ size: size, length: length, f: f, p: p, m: m, t: t, sc: sc, options: options }
}
fn range_problem(row, base, code) {
    let both = row.starts_with("PH");
    let size = code.size;
    let diameter = number(size);
    let receiver_5 = table("types", base, "tolerance");
    let g6 = receiver_5.to_string() == "g6";
    let precision = code.options.len() > 0;
    let step_p = number(code.p);
    let step_f = number(code.f);
    let step_t = 0.0;
    if both { step_t = number(code.t); }
    let sc = number(code.sc);
    let p_min = tnum("step", row, "p_min");
    let rule_22 = g6;
    if rule_22 { p_min = tnum("step", row, "p_min_g6"); }
    let rule_23 = step_p < p_min || step_p > tnum("step", row, "p_max");
    if rule_23 { return invalid("P outside the diameter-specific range (US pp.248, 252)"); }
    let listed = false;
    let receiver_2 = table("step", row, "m_options");
    let receiver_3 = receiver_2.to_string();
    for item in receiver_3.split("|") {
        let rule_4 = item == code.m;
        if rule_4 { listed = true; }
    }
    let unsold = "M" + code.m;
    unsold += " is not in the thread selection for this diameter (US pp.248, 252)";
    if !listed { return invalid(unsold); }
    let tap_m = number(code.m);
    let rule_24 = tap_m + 3.0 > step_p;
    if rule_24 { return invalid("P requires M + 3 <= P (US pp.248, 252)"); }
    let factor = tnum("step", row, "f_factor_h5");
    let times = table("step", row, "f_factor_h5");
    let rule_25 = g6;
    if rule_25 { factor = tnum("step", row, "f_factor_g6"); times = table("step", row, "f_factor_g6"); }
    times = times.to_string();
    let rule_26 = step_f < 2.0 || step_f > factor * step_p;
    if rule_26 { return invalid("F requires 2 <= F <= P x " + times + " (US pp.248, 252)"); }
    let t_bad = step_t < 2.0 || step_t > factor * step_p;
    let rule_27 = both && t_bad;
    if rule_27 { return invalid("T requires 2 <= T <= P x " + times + " (US p.252)"); }

    let scale = 1.0;
    let rule_28 = precision;
    if rule_28 { scale = 10.0; }
    let length = number(code.length);
    let scaled = length * scale;
    let receiver_6 = (scaled - scaled.round());
    let rule_29 = receiver_6.abs() > 0.000001;
    if rule_29 { return invalid("L requires 1 mm increments, or 0.1 mm with LKC (US pp.248, 252)"); }
    let rule_30 = precision && diameter - step_p <= 2.0;
    if rule_30 { return invalid("LKC is not applicable when D - P <= 2 (US pp.249, 253)"); }
    let maximum = tnum("step", row, "l_max");
    let rule_31 = base == "RSFJ";
    if rule_31 {
        let rule_32 = diameter > 30.0;
        if rule_32 { return invalid("RSFPG and RSFPH require D <= 30 (US pp.248, 252)"); }
        let rule_33 = maximum > 500.0;
        if rule_33 { maximum = 500.0; }
    }
    let rule_34 = length < tnum("step", row, "l_min") || length > maximum;
    if rule_34 { return invalid("L outside diameter-specific US stepped shaft range (pp.248, 252)"); }
    let total = length + step_f + step_t;
    let rule_35 = total > tnum("step", row, "y_max");
    if rule_35 { return invalid("total length Y exceeds the printed maximum (US pp.248, 252)"); }
    let tap_n = 0.0;
    let rule_36 = both;
    if rule_36 { tap_n = tap_m; }
    let rule_37 = 2.0 * tap_m + 2.0 * tap_n > total;
    if rule_37 { return invalid("total length Y requires M x 2 per tapped end (US pp.248, 252)"); }
    let rule_38 = both && 2.5 * tap_m + 2.5 * tap_n >= total;
    if rule_38 { return undrawn("tap pilot holes from both ends meet (US p.252); the through bore is not modeled"); }
    let receiver_7 = table("flats", size, "flat_length");
    let flat_length = receiver_7.to_string();
    let rule_39 = sc + number(flat_length) > length;
    if rule_39 { return invalid("SC + l1 must be <= L (US pp.248, 252)"); }
    ()
}
fn reading(typ, rest) {
    let found = unfit(rest);
    if found != () { return found; }
    let base = table("step_types", typ, "base");
    let receiver_4 = table("step_types", typ, "family");
    let family = receiver_4.to_string();
    let code = split_code(rest);
    if code.sc == "" { return order_problem(family, rest); }
    let row = family + code.size;
    let rule_15 = table("step", row, "l_min") == ();
    if rule_15 { return invalid("diameter not listed for stepped shafts (US pp.248, 252)"); }
    let both = family == "PH";
    let rule_16 = both && code.t == "";
    if rule_16 { return invalid("both ends stepped types require T (US p.252)"); }
    let rule_17 = !both && code.t != "";
    if rule_17 { return invalid("one end stepped types have no T (US p.248)"); }
    let precision = false;
    for option in code.options {
        let strange = option != "LKC";
        if strange { return unread("not_modelled", "alteration not modeled for stepped shafts; only LKC (US pp.249, 253)"); }
        if precision { return invalid("duplicate LKC"); }
        precision = true;
    }
    range_problem(row, base.to_string(), code)
}
// ---- A code that lacks one hyphen, the same in the six readers (tests/test_sfj_offered_codes.py compares them). ----
// reading(typ, rest) names the first rule that <typ><rest> breaks, () when the generator makes it. `unknown`: not written as the catalog prints it.
fn invalid(message) { #{ kind: "invalid", message: message, unknown: false } }
fn undrawn(message) { #{ kind: "not_modelled", message: message, unknown: false } }
fn unread(kind, message) { #{ kind: kind, message: message, unknown: true } }
fn only(text, allowed) {
    for letter in text.chars() {
        let one = letter.to_string();
        let good = allowed.contains(one);
        if !good { return false; }
    }
    text != ""
}
fn decimal(text) {
    let count = 0;
    for part in text.split(".") {
        let good = only(part, "0123456789");
        if !good { return false; }
        count += 1;
    }
    count < 3
}
fn piece(rest, wanted) {
    let at = 0;
    for part in rest.split("-") {
        if at == wanted { return part; }
        at += 1;
    }
    ""
}
// What follows <size>-<length>-; a hyphen at the end leaves an empty alteration.
fn after_length(rest) {
    let used = piece(rest, 0) + "-" + piece(rest, 1);
    let count = used.len();
    if rest.len() <= count { return ""; }
    let tail = rest.sub_string(count + 1);
    if tail == "" { return "-"; }
    tail
}
fn unfit(rest) {
    let size = piece(rest, 0);
    let length = piece(rest, 1);
    let fits = only(size, "0123456789") && decimal(length);
    if fits { return (); }
    unread("invalid", "expected TYPEdiameter-length[-LKC]")
}
fn is_code(typ, rest) {
    let length = piece(rest, 1);
    if length.starts_with("0") { return false; }
    reading(typ, rest) == ()
}
// A hyphen stands between the size and L, or after a value or LKC and before a letter.
fn may_part(head, before, next) {
    let closed = only(before, "0123456789C");
    let digit = only(next, "0123456789");
    if digit { return closed && !head.contains("-"); }
    closed && only(next, "ABCDEFGHIJKLMNOPQRSTUVWXYZ")
}
fn suggest(typ, rest) {
    let names = "";
    let last = "";
    let head = "";
    let before = "";
    for letter in rest.chars() {
        let next = letter.to_string();
        let count = head.len();
        let code = head + "-";
        code += rest.sub_string(count);
        let real = may_part(head, before, next) && is_code(typ, code);
        head += next;
        before = next;
        if !real { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = typ + code;
    }
    if last == "" { return false; }
    if names != "" { names += " or "; }
    names += last;
    let message = typ + rest;
    message += ": did you mean " + names;
    message += "?";
    refuse("invalid", message);
}
fn plain(value) {
    let text = value.to_string();
    let point = text.ends_with(".0");
    let count = text.len() - 2;
    if point { return text.sub_string(0, count); }
    text
}
// The last templates: the strict one does not fit, so the code is always refused.
fn joined_rest(fields) {
    let rest = plain(fields.run);
    if fields.tenth != () { rest += "." + plain(fields.tenth); }
    if fields.joined != () { rest += "-" + fields.joined.to_upper(); }
    rest
}
fn joined_problem(typ, rest) {
    let found = reading(typ, rest);
    if found == () { found = unread("invalid", "expected TYPEdiameter-length[-LKC]"); }
    found
}
// ---- End of the missing hyphen. ----
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let joined = fields.run != ();
    if joined {
        let rest = joined_rest(fields);
        let found = joined_problem(typ, rest);
        if found.unknown { suggest(typ, rest); }
        refuse(found.kind, found.message);
    }
    let size = fields.size.to_string();
    let length_text = fields.length.to_string();
    let alt = "NONE";
    let tail = "";
    let stepped = fields.step_f != ();
    let right = fields.step_t != ();
    let t_text = "-T";
    if right { t_text += fields.step_t.to_string(); }
    if stepped {
        tail = "-F" + fields.step_f.to_string();
        tail += "-P" + fields.step_p.to_string();
        tail += "-M" + fields.thread_m.to_upper();
        if right { tail += t_text; }
        tail += "-SC" + fields.sc.to_string();
    }
    if fields.alts != () { alt = fields.alts.to_upper(); tail += "-" + alt; }
    if fields.tail != () { tail += "-" + fields.tail.to_upper(); }
    let pn = typ + size + "-" + length_text + tail;
    let rest = size + "-" + plain(fields.length) + tail;
    let found = reading(typ, rest);
    let broken = found != ();
    if broken {
        if found.unknown { suggest(typ, rest); }
        refuse(found.kind, found.message);
    }
    if !stepped { refuse("invalid", "expected TYPEdiameter-length[-LKC]"); }
    let receiver_4 = table("step_types", typ, "base");
    let base = receiver_4.to_string();
    let both = table("step_types", typ, "family") == "PH";
    let p_text = fields.step_p.to_string();
    let f_text = fields.step_f.to_string();
    let sc_text = fields.sc.to_string();
    let step_t = 0.0;
    if both { step_t = number(fields.step_t); }
    let total = number(length_text) + number(f_text) + step_t;
    let tap_m = number(fields.thread_m);
    let tap_n = 0.0;
    if both { tap_n = tap_m; }
    let receiver_7 = table("flats", size, "flat_length");
    let flat_length = receiver_7.to_string();
    let pilot_l = 2.5 * tap_m;
    let rule_40 = pilot_l > total;
    if rule_40 { pilot_l = total; }
    let pilot_r = 2.5 * tap_n;
    let both_ends = 0;
    let right_length = 1.0;
    let rule_41 = both;
    if rule_41 { both_ends = 1; right_length = step_t; }
    let desc = "MISUMI 2019 US pp.248, 252. Thread is cosmetic on a tap drill bore; chamfers and step relief not modeled. Not made, endorsed or checked by MISUMI.";
    let receiver_8 = table("flats", size, "width");
    let params = #{ part_type: typ, diameter: size, length: length_text, alts: alt, tap_m: tap_m, tap_n: tap_n,
        pilot_l: pilot_l, pilot_r: pilot_r, flats: 1, flat_at: sc_text, flat_width: receiver_8.to_string(),
        flat_length: flat_length, step_d: p_text, step_f: f_text, step_t: right_length, both_ends: both_ends };
    let receiver_9 = table("types", base, "finish");
    let finish = receiver_9.to_string();
    let receiver_10 = table("types", base, "material");
    let material = receiver_10.to_string();
    let props = #{ part_number: pn, finish: finish, material: material, description: desc };
    #{ configuration: size, parameters: params, properties: props }
}
fn number_text(value) {
    let text = value.to_string();
    let rule_42 = text.ends_with(".0");
    if rule_42 { text = text.sub_string(0, text.len() - 2); }
    text
}
fn fields(configuration, parameters) {
    let alt = ();
    let rule_43 = parameters.alts != "NONE";
    if rule_43 { alt = parameters.alts; }
    let second = ();
    let receiver_11 = parameters.both_ends.to_string();
    let rule_44 = number(receiver_11) > 0.0;
    if rule_44 { second = number_text(parameters.step_t); }
    #{ part_type: parameters.part_type, size: parameters.diameter, length: parameters.length,
       step_f: number_text(parameters.step_f), step_p: number_text(parameters.step_d), thread_m: number_text(parameters.tap_m),
       step_t: second, sc: number_text(parameters.flat_at), alts: alt }
}
