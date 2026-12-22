fn number(value) {
    let text = value.to_string();
    parse_float(text)
}
fn digit_ok(digit) {
    let text = digit.to_string();
    !"0123456789".contains(text)
}
// Tapped shafts, US printed pages 204-211: one end (T), one end with wrench flats (C), both ends (W), both ends with wrench flats (Z).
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
// The rule that a thread breaks, or ().
fn thread_problem(text, row, base) {
    let listed = false;
    let receiver_2 = table("tap", row, "m_options");
    let receiver_3 = receiver_2.to_string();
    for item in receiver_3.split("|") {
        let rule_4 = item == text;
        if rule_4 { listed = true; }
    }
    let message = "M" + text;
    message += " is not in the thread selection for " + row;
    message += " (US pp.204-211)";
    let printed = only(text, "0123456789.");
    if !printed { return unread("invalid", message); }
    if !listed { return invalid(message); }
    let receiver_4 = table("types", base, "tolerance");
    let receiver_5 = table("tap", row, "m_g6_only");
    let rule_6 = receiver_4.to_string() == "h5" && receiver_5.to_string() == text;
    if rule_6 {
        return invalid("M" + text + " applies to g6 diameter tolerance only (US p.204 note)");
    }
    ()
}
fn stem_of(typ) {
    let count = typ.len() - 1;
    typ.sub_string(0, count)
}
// What stands after L: the thread after M and after N, "" when absent, and the alterations.
fn thread_of(part, letter) {
    let named = part.starts_with(letter) && part.len() < 10;
    if !named { return ""; }
    let text = part.sub_string(1);
    let good = only(text, "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.");
    if !good { return ""; }
    text
}
fn split_tail(tail) {
    let m = "";
    let n = "";
    let alt = "";
    let at = 0;
    if tail == "" { return #{ m: m, n: n, alt: alt }; }
    for part in tail.split("-") {
        at += 1;
        let used = "";
        let first = at == 1;
        if first { m = thread_of(part, "M"); used = m; }
        let second = at == 2 && m != "";
        if second { n = thread_of(part, "N"); used = n; }
        if used != "" { continue; }
        alt += "-" + part;
    }
    #{ m: m, n: n, alt: alt }
}
fn options_of(alt) {
    if alt == "" { return []; }
    let options = alt.sub_string(1);
    options.split("-")
}
fn sc_of(alt) {
    for option in options_of(alt) {
        let found = option.starts_with("SC");
        if found { return option.sub_string(2); }
    }
    ""
}
fn options_problem(family, alt) {
    let flat = family == "C" || family == "Z";
    let precision = false;
    let sc = false;
    for option in options_of(alt) {
        let exact = option == "LKC";
        let again = exact && precision;
        if again { return invalid("duplicate LKC"); }
        if exact { precision = true; continue; }
        let sc_value = option.sub_string(2);
        let sc_integer = whole(sc_value);
        let own = flat && option.starts_with("SC") && sc_integer;
        let twice = own && sc;
        let late = own && precision;
        if twice { return invalid("duplicate SC"); }
        if late { return invalid("SC comes before LKC (US pp.207, 211)"); }
        if own { sc = true; continue; }
        // pp.205, 207 and 211 offer no WSC.
        let conflict = family == "W" && option.starts_with("WSC");
        if conflict {
            return undrawn("CONFLICT: US pp.203, 209 print WSC+W+l1+2<L but the drawing locates two l1 cuts using WSC and X; WSC not modeled pending source clarification");
        }
        return unread("not_modelled", "alteration not modeled for tapped shafts; only LKC, and SC on wrench flat types (US pp.204-211)");
    }
    let missing = flat && !sc;
    if missing { return invalid("wrench flat types require SC (US pp.206, 210)"); }
    ()
}
fn threads_problem(row, base, family, code) {
    let both = family == "W" || family == "Z";
    let changed = "thread alterations MD, ND, MSC and NSC are not modeled (US pp.205-211)";
    if code.m == "" { return invalid("tapped types need a thread after L, for example -M4 (US pp.204-211)"); }
    let fine_m = code.m.starts_with("D") || code.m.starts_with("SC");
    if fine_m { return undrawn(changed); }
    let lacking = "both ends tapped types require M and N (US pp.208-211)";
    let one = both && code.n == "";
    let printed = only(code.m, "0123456789.");
    if one && printed { return invalid(lacking); }
    if one { return unread("invalid", lacking); }
    let rule_19 = !both && code.n != "";
    if rule_19 { return invalid("one end tapped types take M only (US pp.204-207)"); }
    let fine_n = code.n.starts_with("D") || code.n.starts_with("SC");
    if fine_n { return undrawn(changed); }
    let found = thread_problem(code.m, row, base);
    if both && found == () { found = thread_problem(code.n, row, base); }
    found
}
fn length_problem(typ, size, length, code) {
    let base = stem_of(typ);
    let family = typ.sub_string(base.len());
    let row = family + size;
    let both = family == "W" || family == "Z";
    let flat = family == "C" || family == "Z";
    let tap_m = number(code.m);
    let tap_n = 0.0;
    if both { tap_n = number(code.n); }
    let scale = 1.0;
    let precision = code.alt.contains("-LKC");
    if precision { scale = 10.0; }
    let scaled = length * scale;
    let receiver_6 = (scaled - scaled.round());
    let rule_29 = receiver_6.abs() > 0.000001;
    if rule_29 { return invalid("L requires 1 mm increments, or 0.1 mm with LKC (US pp.204-211)"); }
    let minimum = tnum("tap", row, "l_min");
    let receiver_7 = table("types", base, "tolerance");
    let rule_30 = receiver_7.to_string() == "g6";
    if rule_30 { minimum = tnum("tap", row, "l_min_g6"); }
    let maximum = tnum("tap", row, "l_max");
    let diameter = number(size);
    let rule_31 = base == "RSFJ";
    if rule_31 {
        let rule_32 = diameter > 30.0;
        if rule_32 { return invalid("RSFJ tapped types require D <= 30 (US pp.204-211)"); }
        let rule_33 = maximum > 500.0;
        if rule_33 { maximum = 500.0; }
    }
    let rule_34 = length < minimum || length > maximum;
    if rule_34 { return invalid("L outside diameter-specific US tapped shaft range (pp.204-211)"); }
    let rule_35 = 2.0 * tap_m + 2.0 * tap_n > length;
    if rule_35 { return invalid("L requires M x 2 + N x 2 <= L (US pp.204-211)"); }
    let rule_36 = both && 2.5 * tap_m + 2.5 * tap_n >= length;
    if rule_36 {
        return undrawn("tap pilot holes from both ends meet (US pp.208, 210); the through bore is not modeled");
    }
    if !flat { return (); }
    let sc = sc_of(code.alt);
    let last = number(sc) + tnum("flats", size, "flat_length");
    if last > length { return invalid("SC + l1 must be <= L (US pp.206, 210)"); }
    ()
}
fn reading(typ, rest) {
    let found = unfit(rest);
    if found != () { return found; }
    let base = stem_of(typ);
    let family = typ.sub_string(base.len());
    let size = piece(rest, 0);
    let row = family + size;
    let unlisted = table("tap", row, "l_min") == ();
    if unlisted { return invalid("diameter not listed for this tapped type (US pp.204-211)"); }
    let tail = after_length(rest);
    let code = split_tail(tail);
    found = threads_problem(row, base, family, code);
    if found == () { found = options_problem(family, code.alt); }
    let length = number(piece(rest, 1));
    if found == () { found = length_problem(typ, size, length, code); }
    found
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
    if fields.thread_m != () { tail += "-M" + fields.thread_m.to_upper(); }
    if fields.thread_n != () { tail += "-N" + fields.thread_n.to_upper(); }
    if fields.alts != () { alt = fields.alts.to_upper(); tail += "-" + alt; }
    let pn = typ + size + "-" + length_text + tail;
    let rest = size + "-" + plain(fields.length) + tail;
    let found = reading(typ, rest);
    let broken = found != ();
    if broken {
        if found.unknown { suggest(typ, rest); }
        refuse(found.kind, found.message);
    }
    let base = stem_of(typ);
    let both = typ.ends_with("W") || typ.ends_with("Z");
    let flat = typ.ends_with("C") || typ.ends_with("Z");
    let length = number(length_text);
    let tap_m = number(fields.thread_m.to_upper());
    let tap_n = 0.0;
    if both { tap_n = number(fields.thread_n.to_upper()); }

    let flats = 0;
    let flat_at = "0";
    let flat_width = size;
    let flat_length = "1";
    if flat {
        flats = 1;
        flat_at = sc_of("-" + alt);
        let receiver_8 = table("flats", size, "width");
        flat_width = receiver_8.to_string();
        let receiver_9 = table("flats", size, "flat_length");
        flat_length = receiver_9.to_string();
    }
    let pilot_l = 2.5 * tap_m;
    let rule_39 = pilot_l > length;
    if rule_39 { pilot_l = length; }
    let pilot_r = 2.5 * tap_n;
    let rule_40 = pilot_r > length;
    if rule_40 { pilot_r = length; }
    let desc = "MISUMI 2019 US pp.204-211. Thread is cosmetic on a tap drill bore; end chamfers not modeled. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, diameter: size, length: length_text, alts: alt, tap_m: tap_m, tap_n: tap_n,
        pilot_l: pilot_l, pilot_r: pilot_r, flats: flats, flat_at: flat_at, flat_width: flat_width, flat_length: flat_length };
    let receiver_10 = table("types", base, "finish");
    let finish = receiver_10.to_string();
    let receiver_11 = table("types", base, "material");
    let material = receiver_11.to_string();
    let props = #{ part_number: pn, finish: finish, material: material, description: desc };
    #{ configuration: size, parameters: params, properties: props }
}
fn number_text(value) {
    let text = value.to_string();
    let rule_41 = text.ends_with(".0");
    if rule_41 { text = text.sub_string(0, text.len() - 2); }
    text
}
fn fields(configuration, parameters) {
    let alt = ();
    let rule_42 = parameters.alts != "NONE";
    if rule_42 { alt = parameters.alts; }
    let second = ();
    let receiver_12 = parameters.tap_n.to_string();
    let rule_43 = number(receiver_12) > 0.0;
    if rule_43 { second = number_text(parameters.tap_n); }
    #{ part_type: parameters.part_type, size: parameters.diameter, length: parameters.length,
       thread_m: number_text(parameters.tap_m), thread_n: second, alts: alt }
}
