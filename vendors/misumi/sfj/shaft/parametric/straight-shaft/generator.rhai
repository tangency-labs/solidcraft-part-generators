// ---- The rules of US pp.202-203, the same in the four straight-shaft readers (tests/test_sfj_offered_codes.py compares them). ----
// Every reader applies all of them, so a code no design draws gets one answer, the checker's; the design is chosen after that.
fn number(value) {
    let text = value.to_string();
    parse_float(text)
}
// Numeric lookups name incomplete source rows instead of failing in to_float.
fn tnum(tbl, key, column) {
    let label = tbl + "/" + key;
    label += "/" + column;
    let missing = "a table value the reader needs is missing: " + label;
    missing += " has no value";
    let cell = table(tbl, key, column);
    let absent = cell == ();
    if absent { refuse("invalid", missing); }
    let blank = cell.to_string() == "";
    if blank { refuse("invalid", missing); }
    number(cell)
}
fn digit_ok(digit) {
    let text = digit.to_string();
    "0123456789".contains(text)
}
// A 1 mm step value as the catalog writes it: digits only, no leading zero.
fn whole(text) {
    let padded = text.len() > 1 && text.starts_with("0");
    if text == "" || padded { return false; }
    for digit in text.chars() {
        let good = digit_ok(digit);
        if !good { return false; }
    }
    true
}
// Digits and points after the letters of an alteration, starting with a digit.
fn numeral(text) {
    if text == "" || text.starts_with(".") { return false; }
    for digit in text.chars() {
        let point = digit.to_string();
        let good = digit_ok(digit);
        if point == "." { good = true; }
        if !good { return false; }
    }
    true
}
// The option without its leading letters, "" when it starts with others.
fn after(option, letters) {
    if !option.starts_with(letters) { return ""; }
    let count = letters.len();
    option.sub_string(count)
}
fn letters_of(option) {
    if option == "LKC" { return "LKC"; }
    for letters in ["WFC", "FC", "SC", "A", "E"] {
        let tail = after(option, letters);
        let found = numeral(tail);
        if found { return letters; }
    }
    ""
}
fn options_of(alt) {
    if alt == "" { return []; }
    alt.split("-")
}
// The value ordered with these letters: "" when they are absent, "LKC" for LKC.
fn value_of(alt, letters) {
    for option in options_of(alt) {
        let own = letters_of(option);
        let here = own == letters;
        let tail = after(option, letters);
        if own == "LKC" { tail = "LKC"; }
        if here { return tail; }
    }
    ""
}
fn has(alt, letters) {
    let value = value_of(alt, letters);
    value != ""
}
fn check_size(typ, size, alt) {
    let listed = table("sizes", size, "l_min");
    let unlisted = listed == ();
    if unlisted { refuse("invalid", "diameter not listed on US p.202"); }
    let stocked = typ == "RSFJ" || typ == "ZSFJ";
    if stocked {
        let stock_key = typ + size;
        let row = table("stock", stock_key, "l_min");
        let message = "diameter not listed for " + typ;
        message += " on US p.202";
        let missing = row == ();
        if missing { refuse("invalid", message); }
    }
    let second = alt.sub_string(1, 1);
    let threaded = false;
    if alt.starts_with("M") && second != "" { threaded = digit_ok(second); }
    if threaded { refuse("invalid", "a thread applies to the tapped types only (T, C, W, Z; US pp.204-211)"); }
    let altered = typ == "ZSFJ" && alt != "";
    if altered { refuse("not_modelled", "ZSFJ stocked fixed dimensions only (US p.202); alterations not modeled"); }
}
fn check_options(alt) {
    for option in options_of(alt) {
        let conflict = option.starts_with("WSC");
        if conflict {
            refuse("not_modelled", "CONFLICT: US pp.203, 209 print WSC+W+l1+2<L but the drawing locates two l1 cuts using WSC and X; WSC not modeled pending source clarification");
        }
    }
    let seen = "|";
    for option in options_of(alt) {
        let letters = letters_of(option);
        let unknown = letters == "";
        if unknown {
            refuse("not_modelled", "alteration not modeled; only LKC, SC, FC-A and WFC-A-E are supported (US p.203)");
        }
        let mark = "|" + letters;
        mark += "|";
        let again = seen.contains(mark);
        if again { refuse("invalid", "duplicate alteration"); }
        seen += letters + "|";
        let tail = after(option, letters);
        let uneven = !whole(tail);
        if letters == "LKC" { uneven = false; }
        let message = letters + " requires 1 mm increments (US p.203)";
        if uneven { refuse("invalid", message); }
    }
}
fn check_combination(alt) {
    let sc = has(alt, "SC");
    let fc = has(alt, "FC");
    let wfc = has(alt, "WFC");
    let start = has(alt, "A");
    let end = has(alt, "E");
    let two = wfc || end;
    let one = fc || start;
    if two {
        let complete = wfc && start && end;
        let mixed = fc || sc;
        let wrong = !complete || mixed;
        if wrong {
            refuse("invalid", "WFC requires one length, A and E; FC/SC combination not modeled (US p.203)");
        }
        return true;
    }
    if one {
        let complete = fc && start;
        let wrong = !complete || sc;
        if wrong {
            refuse("invalid", "FC requires one FC length and one A position; SC combination not modeled (US p.203)");
        }
    }
    true
}
fn check_length(typ, size, length, alt) {
    let scale = 1.0;
    let precision = has(alt, "LKC");
    if precision { scale = 10.0; }
    let scaled = length * scale;
    let off = scaled - scaled.round();
    let uneven = off.abs() > 0.000001;
    if uneven { refuse("invalid", "L requires 1 mm increments, or 0.1 mm with LKC (US pp.202–203)"); }
    let stock_key = typ + size;
    let fixed_only = typ == "ZSFJ";
    if fixed_only {
        let cell = table("stock", stock_key, "fixed_lengths");
        let lengths = cell.to_string();
        let missing = true;
        for item in lengths.split("|") {
            let fixed = number(item);
            let same = fixed == length;
            if same { missing = false; }
        }
        if missing { refuse("invalid", "ZSFJ requires a stocked fixed length (US p.202)"); }
    }
    let minimum = tnum("sizes", size, "l_min");
    let maximum = tnum("sizes", size, "l_max");
    let own_range = typ == "RSFJ" || typ == "ZSFJ";
    if own_range {
        minimum = tnum("stock", stock_key, "l_min");
        maximum = tnum("stock", stock_key, "l_max");
    }
    let outside = length < minimum || length > maximum;
    if outside {
        refuse("invalid", "L outside diameter-specific US p.202 range");
    }
}
fn check_wrench_flats(size, length, alt) {
    let sc = value_of(alt, "SC");
    if sc == "" { return true; }
    let small = table("flats", size, "width") == ();
    if small { refuse("invalid", "SC requires D>=6 (US p.203)"); }
    let last = number(sc) + tnum("flats", size, "flat_length");
    if last > length { refuse("invalid", "SC + l1 must be <= L (US p.203)"); }
    true
}
fn check_set_flat(size, length, alt) {
    let fc = value_of(alt, "FC");
    if fc == "" { return true; }
    let cut = number(fc);
    let widest = 3.0 * number(size);
    let size_bad = cut <= 0.0 || cut > widest;
    if size_bad { refuse("invalid", "FC must be positive and <= 3xD (US p.203)"); }
    let twice = 2.0 * cut;
    let too_long = twice > widest && twice > length;
    if too_long { refuse("invalid", "when 1.5xD < FC, FC must be <= L/2 (US p.203)"); }
    let from_end = value_of(alt, "A");
    let start = number(from_end);
    let last = start + cut;
    let bad = start == 1.0 || last > length;
    if bad { refuse("invalid", "A must be 0 or >=2, and A+FC <= L (US p.203)"); }
    true
}
fn check_two_set_flats(size, length, alt) {
    let wfc = value_of(alt, "WFC");
    if wfc == "" { return true; }
    let cut = number(wfc);
    let widest = 3.0 * number(size);
    let size_bad = cut <= 0.0 || cut > widest;
    if size_bad { refuse("invalid", "WFC must be positive and <= 3xD (US p.203)"); }
    let twice = 2.0 * cut;
    let both = 2.0 * twice;
    let too_long = twice > widest && both > length;
    if too_long { refuse("invalid", "when 1.5xD < WFC, 2WFC must be <= L/2 (US p.203)"); }
    let from_left = value_of(alt, "A");
    let from_right = value_of(alt, "E");
    let start = number(from_left);
    let end = number(from_right);
    let used = start + twice + end;
    let close = used + 2.0 >= length;
    let bad = start == 1.0 || end == 1.0 || close;
    if bad {
        refuse("invalid", "A and E must be 0 or >=2; machined areas require >2 mm separation (US p.203)");
    }
    true
}
fn check_straight(typ, size, length, alt) {
    check_size(typ, size, alt);
    check_options(alt);
    check_combination(alt);
    check_length(typ, size, length, alt);
    check_wrench_flats(size, length, alt);
    check_set_flat(size, length, alt);
    check_two_set_flats(size, length, alt);
}
// ---- End of the shared rules. ----
fn refuse_economy(prefix, rest) {
    let code = prefix + rest.to_upper();
    let message = "not sold on MISUMI US (2019 US catalog)";
    let standard = table("refusals", code, "standard");
    let named = standard != () && standard.to_string() != "NONE";
    if named {
        message += "; US standard code: ";
        message += standard.to_string();
    }
    refuse("invalid", message);
}
fn resolve(fields) {
    // Economy codes and the catalog's other shaft types reach a refusal that says why.
    if fields.economy != () { refuse_economy("E-", fields.economy); }
    if fields.economy_c != () { refuse_economy("C-", fields.economy_c); }
    let undrawn = fields.other_type != ();
    if undrawn {
        let kind = fields.other_type.to_upper();
        let page = table("unmodelled", kind, "page");
        let known = page != ();
        if known { refuse("not_modelled", "valid type, not modeled"); }
    }
    let typ = fields.part_type.to_upper();
    let size = fields.size.to_string();
    let alt = "";
    let ordered = fields.alts != ();
    if ordered { alt = fields.alts.to_upper(); }
    let length = number(fields.length);
    check_straight(typ, size, length, alt);
    let flats = value_of(alt, "SC") + value_of(alt, "A");
    if flats != "" { refuse("not_modelled", "another design of this generator draws this code; this one has no flats"); }
    let alts = "NONE";
    let pn = typ + size + "-" + fields.length.to_string();
    if ordered { alts = alt; pn += "-" + alt; }
    let material = table("types", typ, "material");
    let finish = table("types", typ, "finish");
    let desc = "MISUMI 2019 US pp.202–203. End chamfers not modeled. Not made, endorsed or checked by MISUMI.";
    let params = #{ part_type: typ, diameter: fields.size, length: fields.length, alts: alts };
    let props = #{ part_number: pn, finish: finish.to_string(), material: material.to_string(), description: desc };
    #{ configuration: size.to_string(), parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    let alt = ();
    let ordered = parameters.alts != "NONE";
    if ordered { alt = parameters.alts; }
    #{ part_type: parameters.part_type, size: parameters.diameter, length: parameters.length, alts: alt }
}
