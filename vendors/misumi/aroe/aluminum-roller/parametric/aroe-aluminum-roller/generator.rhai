// MISUMI AROE aluminum rollers: the ordering code of 2019 US p.1156, checked against the printed ranges.
fn tnum(tbl, row, col) {
    let value = table(tbl, row, col);
    if value == () {
        let cell = tbl;
        cell += "/" + row;
        cell += "/" + col + " has no value";
        refuse("invalid", "a table value the reader needs is missing: " + cell);
    }
    if type_of(value) == "string" { return parse_int(value); }
    value.to_int()
}
fn page_text(page) { "(2019 US catalog p." + page.to_string() + ")" }
fn listed_sizes() {
    let text = "";
    for item in table("lists", "sizes", "items").to_string().split("|") {
        if text != "" { text += ", "; }
        text += item;
    }
    text
}
fn spell(typ, size, length, bore, seat, through) {
    let code = typ + size;
    code += "-" + length;
    code += "-" + bore;
    code += "-B" + seat;
    code += "-P" + through;
    code
}
// Why the catalog does not offer the sizes, or "" when it does. The checker gives the same words (src/catalogue.py).
fn range_fault(letter, value) {
    let low = tnum("ranges", letter, "low");
    let high = tnum("ranges", letter, "high");
    let given = parse_int(value);
    if given >= low && given <= high { return ""; }
    let text = letter + " " + value;
    text += " mm is outside the printed range " + low.to_string();
    text += " to " + high.to_string();
    text + " mm " + page_text(table("ranges", letter, "page"))
}
fn limit_fault(letter, value, whole) {      // d is at most D - 5, P at most d - 2
    let less = tnum("ranges", letter, "less");
    let most = parse_int(whole) - less;
    if parse_int(value) <= most { return ""; }
    let of_letter = table("ranges", letter, "of").to_string();
    let text = letter + " " + value;
    text += " mm is too large for " + of_letter;
    text += " " + whole + " mm: ";
    text += letter + " is at most " + of_letter;
    text += " - " + less.to_string();
    text += ", " + most.to_string();
    text + " mm " + page_text(table("ranges", letter, "page"))
}
fn fault_of(typ, size, length, bore, seat, through) {
    if table("sizes", size) == () {
        let text = "D " + size + " mm is not listed ";
        text += page_text(table("types", typ, "page"));
        return text + "; listed: " + listed_sizes();
    }
    let fault = range_fault("L", length);
    if fault == "" { fault = range_fault("d", bore); }
    if fault == "" { fault = limit_fault("d", bore, size); }
    if fault == "" { fault = range_fault("B", seat); }
    if fault == "" { fault = range_fault("P", through); }
    if fault == "" { fault = limit_fault("P", through, bore); }
    fault
}
fn meant(run, typ, size, length, bore, seat, through) {     // a letter or a hyphen is missing; always refuses
    if fault_of(typ, size, length, bore, seat, through) != "" {
        refuse("invalid", "`" + run + "` is not a MISUMI AROE aluminum rollers ordering code");
    }
    refuse("invalid", run + ": did you mean " + spell(typ, size, length, bore, seat, through) + "?");
}
fn describe(typ, number) {
    let desc = "MISUMI " + number + " aluminum roller, 2019 US catalog p.";
    desc += table("types", typ, "page").to_string();
    desc += ". D, L, d, B and P are drawn at their nominal values, with sharp edges.";
    desc + " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI."
}
fn resolve(fields) {
    let typ = fields.part_type.to_string();
    let size = fields.size.to_string();
    let length = fields.length_mm.to_string();
    let bore = fields.bore.to_string();
    let start = typ + size + "-" + length + "-" + bore;
    if fields.plain_b != () {
        let b = fields.plain_b.to_string();
        let p = fields.plain_p.to_string();
        meant(start + "-" + b + "-" + p, typ, size, length, bore, b, p);
    }
    if fields.loose_b != () {
        let b = fields.loose_b.to_string();
        let p = fields.loose_p.to_string();
        meant(start + "B" + b + "P" + p, typ, size, length, bore, b, p);
    }
    let seat = fields.seat.to_string();
    let through = fields.through.to_string();
    let number = spell(typ, size, length, bore, seat, through);
    let fault = fault_of(typ, size, length, bore, seat, through);
    if fault != "" { refuse("invalid", number + ": " + fault); }
    let codes = #{ part_type: typ, size_code: size, length_code: length, bore_code: bore, seat_code: seat, through_code: through };
    let params = codes;
    params.length = parse_float(length);
    params.seat_d = parse_float(bore);
    params.seat_l = parse_float(seat);
    params.through_d = parse_float(through);
    let props = #{ part_number: number, material: table("types", typ, "material"), surface: table("types", typ, "surface"), description: describe(typ, number) };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, size: parse_int(parameters.size_code), length_mm: parse_int(parameters.length_code), bore: parse_int(parameters.bore_code), seat: parse_int(parameters.seat_code), through: parse_int(parameters.through_code) }
}
