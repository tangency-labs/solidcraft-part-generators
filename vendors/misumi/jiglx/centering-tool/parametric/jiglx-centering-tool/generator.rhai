// JIGLX motor adapter centering tools: MISUMI 2019 US catalog pp.528, 532, 536 and 540, one row per printed code.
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
fn plain(text) {                        // digits, and at most points after the first digit
    if text == "" || text.starts_with(".") { return false; }
    for c in text.split("") { if c != "" && !("0123456789.".contains(c)) { return false; } }
    true
}
// Why the catalog does not offer the code, or "" when it does. The checker gives the same words (src/catalogue.py).
fn problem(series, head) {
    let name = "JIGLX" + series + "-" + head;
    let heads = table("lists", "s" + series, "items");
    if heads == () {
        let text = name + ": JIGLX" + series;
        text += " is not listed (2019 US catalog pp.528-540); listed: ";
        return text + spelled(table("lists", "series", "items"));
    }
    if !listed(heads, head) {
        let text = name + ": D " + head + " mm is not offered for JIGLX";
        text += series + " " + table("lists", "s" + series, "note");
        return text + "; listed: " + spelled(heads);
    }
    ""
}
fn missing_head(series) {
    let text = "JIGLX" + series + ": the diameter D is missing ";
    text += table("lists", "s" + series, "note");
    text += "; listed for JIGLX" + series + ": ";
    refuse("invalid", text + spelled(table("lists", "s" + series, "items")));
}
fn is_code(rest) {                      // rest: <series>-<D>, exactly as printed
    let parts = rest.split("-");
    if parts.len() != 2 { return false; }
    if !plain(parts[0]) || !plain(parts[1]) { return false; }
    problem(parts[0], parts[1]) == ""
}
fn suggest(rest) {                      // names every real code with one more hyphen; always refuses
    if listed(table("lists", "series", "items"), rest) { missing_head(rest); }
    let names = "";
    let last = "";
    for i in 1..rest.len() {
        let code = rest.sub_string(0, i);
        code += "-" + rest.sub_string(i);
        if !is_code(code) { continue; }
        if names != "" { names += ", "; }
        names += last;
        last = "JIGLX" + code;
    }
    if last == "" { refuse("invalid", "`JIGLX" + rest + "` is not a MISUMI JIGLX motor adapter centering tool ordering code"); }
    if names != "" { names += " or "; }
    refuse("invalid", "JIGLX" + rest + ": did you mean " + names + last + "?");
}
fn digits(text) {                       // a text field takes letters too
    for c in text.split("") {
        if c != "" && !"0123456789".contains(c) { return false; }
    }
    true
}
fn resolve(fields) {
    if fields.joined != () { suggest(fields.joined.to_upper()); }
    let series = fields.series.to_string();
    let head = fields.d_code.to_string();
    if !plain(head) || !digits(series) { suggest(series + "-" + head); }
    let wrong = problem(series, head);
    if wrong != "" { refuse("invalid", wrong); }

    let size = series + "-" + head;
    let desc = "MISUMI JIGLX" + size + " centering tool for motor adapter plates of LX";
    desc += series + " actuators (" + table("adapters", size, "adapters");
    desc += ") " + table("lists", "s" + series, "note") + ".";
    desc += " https://us.misumi-ec.com/ Not made, endorsed or checked by MISUMI.";
    let params = #{ series: series, d_code: head };
    let props = #{ part_number: "JIGLX" + size, material: "5056 aluminum alloy, white anodized", description: desc };
    #{ configuration: size, parameters: params, properties: props }
}

fn fields(configuration, parameters) {
    #{ part_type: "JIGLX", series: parameters.series, d_code: parameters.d_code }
}
