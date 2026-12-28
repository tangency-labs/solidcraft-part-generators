// Lookup-only reader: all sizes are configuration rows, not computed from an ordering code.
fn part_text(value) {
    if value == () { return ""; }
    value.to_string().to_upper()
}

fn normal_key(fields) {
    let key = fields.series.to_string() + part_text(fields.shaft);
    key += "X" + part_text(fields.race) + "X";
    key += part_text(fields.size);
    key += part_text(fields.tail) + part_text(fields.extra);
    
    key
}

fn unlisted(key) {
    let n = key.len();
    while n > 0 {
        let stem = key.sub_string(0, n);
        let names = table("sizes", stem, "printed");
        if names != () {
            let message = key + ": unlisted designation or suffix; printed: ";
            message += names.to_string();
            refuse("invalid", message);
        }
        n = n - 1;
    }
    refuse("invalid", key + ": no offered size in SKF catalog pp.660-662; only printed designations are accepted");
}

fn summary(name, page) {
    let text = "SKF " + name + ", Rolling bearings (October 2018), catalog p." + page;
    text += ". The outside raceway is a cylinder F over the full width with square ends. The shallow lead-ins drawn at both ends have no printed size and are omitted, as is the IS1 lubrication hole (appearance, approximate).";
    text += " Appearance details are not checked. Not made, endorsed or checked by SKF.";
    text
}

fn resolve(fields) {
    let key = normal_key(fields);
    let reason = table("refused", key, "reason");
    if reason != () { refuse("invalid", reason.to_string()); }
    if key.starts_with("BK") {
        refuse("invalid", "BK is described on p.585 but has no offered sizes in SKF product table 7.2 (pp.618-623); no closed-end dimensions are supplied");
    }
    let row = table("bearings", key, "row");
    if row == () { unlisted(key); }
    let name = table("bearings", key, "designation").to_string();
    let page = table("bearings", key, "page").to_string();
    let text = summary(name, page);
    let props = #{part_number: name, description: text};
    #{configuration: row.to_string(), parameters: #{ordering_code: key}, properties: props}
}

fn fields(configuration, parameters) {
    let key = parameters.ordering_code.to_string();
    let series = key.sub_string(0, 2);
    let rest = key.sub_string(series.len());
    let pieces = rest.split("X");
    #{series: series, shaft: pieces[0], race: pieces[1], size: pieces[2]}
}
