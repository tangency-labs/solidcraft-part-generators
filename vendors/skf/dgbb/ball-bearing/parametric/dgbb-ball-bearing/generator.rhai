// SKF single row deep groove ball bearings 60, 62 and 63: SKF catalog "Rolling bearings" (2018), one row per printed line.
fn part_text(value) {
    if value == () { return ""; }
    value.to_string().to_upper()
}

fn is_suffix(rest) {
    if rest == "" { return true; }
    if rest.starts_with("2R") || rest.starts_with("2Z") { return true; }
    !"0123456789".contains(rest.sub_string(0, 1))
}

// The longest printed size that the code starts with; what follows it is the suffix.
fn size_of(head) {
    let n = head.len();
    while n > 2 {
        let size = head.sub_string(0, n);
        if table("sizes", size, "page") != () && is_suffix(head.sub_string(n)) { return size; }
        n = n - 1;
    }
    ""
}

fn refuse_size(head, series) {
    let text = head + ": not a size made here of SKF series " + table("series", series, "label").to_string();
    text += " (catalog pp." + table("series", series, "pages").to_string() + "); made: ";
    text += table("series", series, "made").to_string();
    refuse("invalid", text);
}

fn refuse_printed(key, size) {
    let text = table("not_made", key, "designation").to_string() + " (SKF catalog p." + table("not_made", key, "page").to_string();
    text += ") is not made: " + table("not_made", key, "reason").to_string();
    let made = part_made(size);
    if made != "" { text += "; made in this size: " + made; }
    refuse("not_modelled", text);
}

fn refuse_designation(key, size) {
    let made = part_made(size);
    let printed = table("sizes", size, "printed").to_string();
    let text = key + " is no designation the SKF catalog prints; size " + size;
    text += " (p." + table("sizes", size, "page").to_string() + ") is printed as " + printed;
    if made == "" { refuse("invalid", text + "; none of them is made here"); }
    if made != printed { text += "; made here: " + made; }
    refuse("invalid", text);
}

fn part_made(size) {
    let made = table("sizes", size, "made");
    if made == () { return ""; }
    made.to_string()
}

fn summary(name, series, page) {
    let text = "SKF " + name + " " + table("series", series, "name").to_string() + ", catalog p." + page;
    text += ". Printed d, D, B, r, d1 or d2 and D1 or D2; balls, cage, shields and seals simplified.";
    text += " https://www.skf.com Not made, endorsed or checked by SKF.";
    text
}

fn resolve(fields) {
    let series = fields.series.to_string();
    let head = series;
    if fields.slash == true { head += "/"; }
    head += part_text(fields.bore);
    let size = size_of(head);
    if size == "" { refuse_size(head, series); }
    let suffix = head.sub_string(size.len()) + part_text(fields.tail) + part_text(fields.extra);
    let key = size;
    if suffix != "" { key += "-" + suffix; }
    let row = table("bearings", key, "row");
    if row == () {
        if table("not_made", key, "page") != () { refuse_printed(key, size); }
        refuse_designation(key, size);
    }
    let name = table("bearings", key, "designation").to_string();
    let text = summary(name, series, table("bearings", key, "page").to_string());
    let props = #{ part_number: name, description: text };
    #{ configuration: row.to_string(), parameters: #{ ordering_code: key }, properties: props }
}

fn fields(configuration, parameters) {
    let parts = parameters.ordering_code.to_string().split("-");
    let head = parts[0];
    let out = #{ series: head.sub_string(0, 2), slash: false };
    let bore = head.sub_string(2);
    if bore.starts_with("/") {
        out.slash = true;
        bore = bore.sub_string(1);
    }
    out.bore = bore;
    if parts.len() > 1 { out.tail = parts[1]; }
    out
}
