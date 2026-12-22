// Registered ; omitted features are declared in the root manifest.
// "SCS" also starts the longer type names (SCSG, SCSM, SCD ...): the digits class of a text field is not enforced when a code is read, so what is
// not a plain number is refused with SolidCraft's own no-match text and the design that owns the type gives the reason.
fn plain_number(text) {
    if text.starts_with("0") { return false; }
    for c in text.split("") {
        if c != "" && !("0123456789".contains(c)) { return false; }
    }
    true
}
fn is_sold(typ, bore, width) {
    if width.starts_with("0") { return false; }
    let key = bore + "-" + width;
    let types = table("sizes", key, "types");
    if types == () { return false; }
    let sold = types.split("|");
    sold.contains(typ)
}
fn missing_hyphen(typ, joined) {     // SCSG68: names SCSG6-8, or every code it can stand for; always refuses
    if !plain_number(joined) { refuse("invalid", "`" + typ + joined + "` is not a MISUMI three-hole counterbored collar ordering code"); }
    let names = ""; let last = "";
    for i in 1..joined.len() {
        let bore = joined.sub_string(0, i); let width = joined.sub_string(i);
        if !is_sold(typ, bore, width) { continue; }
        if last != "" { names += if names == "" { last } else { ", " + last }; }
        last = `${typ}${bore}-${width}`;
    }
    if last == "" { refuse("invalid", "`" + typ + joined + "` is not a MISUMI three-hole counterbored collar ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", `${typ}${joined}: did you mean ${names}${last}?`);
}
fn resolve(fields) {
    let typ = fields.part_type.to_upper();
    if fields.joined != () { missing_hyphen(typ, fields.joined.to_upper()); }
    let bore = fields.bore.to_string();
    let width = fields.width_code.to_string();
    if !plain_number(bore) || !plain_number(width) {
        refuse("invalid", "`" + typ + bore + "-" + width + "` is not a MISUMI three-hole counterbored collar ordering code");
    }
    let key = bore + "-" + width;
    let widths = table("widths", bore, "widths");
    if widths == () { refuse("invalid", "D must be listed in the 2019 US p.337 counterbored table"); }
    if !(widths.to_string().split(", ").contains(width)) {
        refuse("invalid", "B must be one of " + widths.to_string() + " for D" + bore + " (2019 US p.337)");
    }
    if typ == "SSCSG" && key == "12-15" {
        refuse("invalid", "CONFLICT: 2019 US p.337 availability cell is a percent sign, not a dot");
    }
    let types = table("sizes", key, "types");
    if types == () || !(types.to_string().split("|").contains(typ)) {
        refuse("invalid", typ + " is unavailable at D" + bore + "-B" + width + " in the 2019 US p.337 availability columns");
    }
    // shape_revision: the newest shape (docs/designs.md "Shape revisions"); a part saved before it has none and keeps the recipe's 1
    let params = #{ part_type: typ, bore: fields.bore.to_string(), width_code: fields.width_code.to_string(), shape_revision: "2" };
    let props = #{ part_number: typ + key, description: "three-hole counterbored collar: clamp thread, printed edge chamfers modeled. Bore uses the midpoint of printed positive deviations. Not verified by MISUMI." };
    #{ configuration: key.to_string(), parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: parameters.part_type, bore: parameters.bore, width_code: parameters.width_code }
}
