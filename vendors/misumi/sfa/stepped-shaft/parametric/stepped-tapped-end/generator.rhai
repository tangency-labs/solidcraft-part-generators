// MISUMI US stepped shafts, printed pages 246-255. The three stepped designs share the rules; their tables and last functions differ.
// The rules run in the same order, with the same messages, as in src/shaft.py.
fn number(value) {
    let text = value.to_string();
    parse_float(text)
}
// A whole number as the catalog writes it, without a leading zero.
fn whole(text) {
    let padded = text.len() > 1 && text.starts_with("0");
    if padded { return false; }
    only(text, "0123456789")
}
fn cell(tbl, key, column) {
    let value = table(tbl, key, column);
    value.to_string()
}
// A number from a table; an empty cell is named instead of failing inside SolidCraft.
fn tnum(tbl, key, column) {
    let value = table(tbl, key, column);
    let empty = value == () || value.to_string() == "";
    if empty {
        let label = tbl + "/" + key + "/" + column;
        refuse("invalid", "a table value the reader needs is missing: " + label + " has no value");
    }
    number(value)
}
fn sized(rest) {
    let size = piece(rest, 0);
    let length = piece(rest, 1);
    let zero = size.starts_with("0");
    if zero { return false; }
    only(size, "0123456789") && decimal(length)
}
fn between(least, most, part) {
    let text = " must be " + least + " to " + most;
    text + " for " + part
}
fn off_step(length, scale) {
    let scaled = length * scale;
    let away = scaled - scaled.round();
    away.abs() > 0.000001
}
// The letters after L, in the printed order.
fn order_of(typ) {
    let family = cell("types", typ, "family");
    let order = "FP";
    if family == "G" { order = "FPM"; }
    if family == "H" { order = "FPMT"; }
    if family == "J" { order = "FPT"; }
    if family == "A" { order = "FPMN"; }
    if family == "NA" { order = "FPN"; }
    order
}
fn page_after(page) {
    let next = number(page) + 1.0;
    plain(next)
}
fn usage(typ) {
    let page = cell("types", typ, "page");
    let text = typ + " is ordered as " + typ + "<D>-<L>";
    let order = order_of(typ);
    for letter in order.chars() {
        let one = letter.to_string();
        text += "-" + one;
        text += "<" + one;
        text += ">";
    }
    text += "[-LKC], whole numbers after the letters (US p." + page_after(page);
    text += ")";
    text
}
fn listed(options, value) {
    for item in options.split("|") {
        if item == value { return true; }
    }
    false
}
fn unsold(name, options, on_size) {
    let text = name + " is not listed for D" + on_size + ": ";
    let gap = "";
    for item in options.split("|") {
        text += gap + item;
        gap = ", ";
    }
    text
}
// The values after L by letter, "" for a letter the family does not have; `problem` is () when they are in the printed order.
fn split_code(typ, rest) {
    let code = #{ size: piece(rest, 0), length: piece(rest, 1), f: "0", p: "0", m: "0", t: "0", n: "0", lkc: false, problem: () };
    let order = order_of(typ);
    let count = order.len();
    let page = page_after(cell("types", typ, "page"));
    let wrong = unread("invalid", usage(typ));
    let at = -2;
    for part in rest.split("-") {
        let place = at;
        at += 1;
        if place < 0 { continue; }
        let value = "";
        let letter = "";
        if part != "" { letter = part.sub_string(0, 1); value = part.sub_string(1); }
        let good = whole(value);
        let known = place < count;
        let wanted = "";
        if known { wanted = order.sub_string(place, 1); }
        if known && !(good && letter == wanted) { code.problem = wrong; return code; }
        if known && letter == "F" { code.f = value; }
        if known && letter == "P" { code.p = value; }
        if known && letter == "M" { code.m = value; }
        if known && letter == "T" { code.t = value; }
        if known && letter == "N" { code.n = value; }
        if known { continue; }
        let stray = good && only(letter, "FPMTN");
        if stray { code.problem = wrong; return code; }
        if part != "LKC" {
            let text = "alteration " + part + " is not modeled for " + typ;
            text += "; only LKC (US p." + page + ")";
            code.problem = unread("not_modelled", text);
            return code;
        }
        if code.lkc { code.problem = invalid("duplicate LKC"); return code; }
        code.lkc = true;
    }
    if at < count { code.problem = wrong; }
    code
}
fn reading(typ, rest) {
    let good = sized(rest);
    if !good { return unread("invalid", usage(typ)); }
    let page = cell("types", typ, "page");
    let on_page = " (US p." + page + ")";
    if cell("types", typ, "modeled") != "1" {
        return undrawn(typ + " is a precision type: valid, but not modeled, its grinding undercuts have only upper limits" + on_page);
    }
    let size = piece(rest, 0);
    let known = table("sizes", size, "l_min") != ();
    if !known { return invalid("D" + size + " is not listed for " + typ + on_page); }
    let code = split_code(typ, rest);
    if code.problem != () { return code.problem; }
    let found = step_problem(typ, code, page);
    if found != () { return found; }
    found = length_problem(typ, code, page);
    if found != () { return found; }
    thread_problem(typ, code, page)
}
// P, M, N, F and T against the row of D.
fn step_problem(typ, code, page) {
    let size = code.size;
    let on_page = " (US p." + page + ")";
    let order = order_of(typ);
    let g6 = cell("types", typ, "tolerance") == "g6";
    let least = cell("sizes", size, "p_min");
    let times = cell("sizes", size, "f_factor");
    let low = tnum("sizes", size, "p_min");
    let factor = tnum("sizes", size, "f_factor");
    if g6 {
        least = cell("sizes", size, "p_min_g6");
        times = cell("sizes", size, "f_factor_g6");
        low = tnum("sizes", size, "p_min_g6");
        factor = tnum("sizes", size, "f_factor_g6");
    }
    let most = cell("sizes", size, "p_max");
    let step_p = number(code.p);
    let outside = step_p < low || step_p > tnum("sizes", size, "p_max");
    if outside { return invalid("P" + between(least, most, typ + size) + on_page); }
    let on_size = size + on_page;
    if order.contains("M") {
        let options = cell("sizes", size, "m_options");
        let sold = listed(options, code.m);
        if !sold { return invalid(unsold("M" + code.m, options, on_size)); }
        let wall = number(code.m) + 3.0;
        if wall > step_p { 
            let text = "M" + code.m + " needs P of " + plain(wall);
            return invalid(text + " or more: M + 3 <= P" + on_page);
         }
    }
    if order.contains("N") {
        let options = cell("sizes", size, "n_options");
        let sold = listed(options, code.n);
        if !sold { return invalid(unsold("N" + code.n, options, on_size)); }
        let kept = !g6 && cell("sizes", size, "n_g6_only") == code.n;
        if kept {
            let text = "N" + code.n + " at D" + size;
            return invalid(text + " is for g6 types only" + on_page);
        }
    }
    let top = factor * step_p;
    let allowed = " must be 2 to P x " + times + " = " + plain(top);
    allowed += " for " + typ + size + on_page;
    let step_f = number(code.f);
    let bad_f = step_f < 2.0 || step_f > top;
    if bad_f { return invalid("F" + allowed); }
    let step_t = number(code.t);
    let bad_t = step_t < 2.0 || step_t > top;
    let checked = order.contains("T") && bad_t;
    if checked { return invalid("T" + allowed); }
    ()
}
fn length_problem(typ, code, page) {
    let size = code.size;
    let on_page = " (US p." + page + ")";
    let on_next = " (US p." + page_after(page) + ")";
    let length = number(code.length);
    let scale = 1.0;
    if code.lkc { scale = 10.0; }
    if off_step(length, scale) { return invalid("L takes 1 mm steps, or 0.1 mm steps with LKC" + on_next); }
    let diameter = number(size);
    let slight = code.lkc && diameter - number(code.p) <= 2.0;
    if slight { return invalid("LKC does not apply when D - P is 2 or less" + on_next); }
    let least = cell("sizes", size, "l_min");
    let most = cell("sizes", size, "l_max");
    let high = tnum("sizes", size, "l_max");
    if typ.starts_with("RSF") {
        if diameter > 30.0 { return invalid(typ + " is printed for D of 30 or less" + on_page); }
        if high > 500.0 { most = "500"; high = 500.0; }
    }
    let outside = length < tnum("sizes", size, "l_min") || length > high;
    if outside { return invalid("L" + between(least, most, typ + size) + on_page); }
    let y_max = cell("sizes", size, "y_max");
    let total = overall(code);
    if total > tnum("sizes", size, "y_max") + 0.000001 {
        return invalid("the overall length Y = F + L + T must be " + y_max + " or less for D" + size + on_page);
    }
    ()
}
fn overall(code) {
    number(code.f) + number(code.length) + number(code.t)
}
fn thread_problem(typ, code, page) {
    let on_page = " (US p." + page + ")";
    let family = cell("types", typ, "family");
    let length = number(code.length);
    let total = overall(code);
    let tap_m = number(code.m);
    let tap_n = number(code.n);
    let short = family == "NA" && tap_n * 3.0 > length;
    if short { return invalid("N" + code.n + " needs L of " + plain(tap_n * 3.0) + " or more: N x 3 <= L (US p.254)"); }
    let threads = tap_m + tap_n;
    if code.t != "0" { threads += tap_m; }
    if 2.0 * threads > total { return invalid("the overall length Y must hold every thread at twice its size" + on_page); }
    let bores = 2.5 * threads;
    let close = family == "A" && bores + 8.0 >= total;
    if close {
        return undrawn("not modeled: at M x 2.5 + 4 + N x 2.5 + 4 >= Y the smaller thread may be shorter by an amount that is not printed (US p.254)");
    }
    if bores >= total { return undrawn("not modeled: the tap pilot holes would go through" + on_page); }
    if 2.5 * tap_n >= length {
        return undrawn("not modeled: the pilot hole of N" + code.n + " would run into the step, and the page does not say what is left of it" + on_page);
    }
    ()
}
// ---- A code that lacks one hyphen, the same in every reader here (tests/test_misumi_sfa.py compares them). ----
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
    if found == () { found = unread("invalid", usage(typ)); }
    found
}
// ---- End of the missing hyphen. ----
// ---- End of the shared rules. ----
fn typed_rest(fields) {
    let rest = fields.size.to_string() + "-" + plain(fields.length);
    if fields.step_f != () {
        rest += "-F" + fields.step_f.to_string();
        rest += "-P" + fields.step_p.to_string();
        if fields.thread_m != () { rest += "-M" + fields.thread_m.to_string(); }
        rest += "-N" + fields.thread_n.to_string();
    }
    if fields.alts != () { rest += "-" + fields.alts.to_upper(); }
    if fields.tail != () { rest += "-" + fields.tail.to_upper(); }
    rest
}
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    let joined = fields.run != ();
    let rest = "";
    let found = ();
    if joined { rest = joined_rest(fields); found = joined_problem(typ, rest); }
    if !joined { rest = typed_rest(fields); found = reading(typ, rest); }
    let broken = found != ();
    if broken {
        if found.unknown { suggest(typ, rest); }
        refuse(found.kind, found.message);
    }
    let code = split_code(typ, rest);
    let alts = "NONE";
    if code.lkc { alts = "LKC"; }
    let tap_m = number(code.m);
    let tap_n = number(code.n);
    let params = #{ part_type: typ, diameter: code.size, length: code.length, alts: alts, step_d: code.p, step_f: code.f,
        tap_m: code.m, pilot_l: 2.5 * tap_m,
        tap_n: code.n, pilot_r: 2.5 * tap_n };
    let desc = "MISUMI 2019 US p." + cell("types", typ, "page");
    desc += ". Threads are cosmetic on tap drill bores; chamfers and corner radii are not modeled. Not made, endorsed or checked by MISUMI.";
    let props = #{ part_number: typ + rest, finish: cell("types", typ, "finish"), material: cell("types", typ, "material"), description: desc };
    #{ configuration: code.size, parameters: params, properties: props }
}
fn fields(configuration, parameters) {
    let typ = parameters.part_type;
    let order = order_of(typ);
    let out = #{ part_type: typ, size: plain(parameters.diameter), length: plain(parameters.length), step_f: plain(parameters.step_f),
        step_p: plain(parameters.step_d) };
    if order.contains("M") { out.thread_m = plain(parameters.tap_m); }
    out.thread_n = plain(parameters.tap_n);
    if parameters.alts != "NONE" { out.alts = parameters.alts; }
    out
}
