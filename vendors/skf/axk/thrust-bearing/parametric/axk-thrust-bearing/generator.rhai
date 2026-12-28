// Lookup-only reader: all sizes are configuration rows, not computed from an ordering code.
fn part_text(value) {
    if value == () { return ""; }
    value.to_string().to_upper()
}

fn normal_key(fields) {
    let key = fields.series.to_string() + fields.lead.to_string();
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
    refuse("invalid", key + ": no offered size in SKF catalog pp.906-909; only printed designations are accepted");
}

fn summary(name, page) {
    let text = "SKF " + name + ", Rolling bearings (October 2018), catalog p." + page;
    text += ". AXK rollers and cage are one annulus bounded by d, D and Dw (appearance, approximate). Ea and Eb are stored raceway support limits, not modeled steps. AS is a separate 1 mm washer. LS has a printed 45 degree bore corner marked r1 on its back face (x=B), p.907. The outside corner is drawn the same by our choice and is never checked. WS, GS, AXW and assembled stacks are outside scope.";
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
    if key.starts_with("AXK") { series = "AXK"; }
    let size = key.sub_string(series.len());
    let lead = size.sub_string(0, 1);
    #{series: series, lead: lead, size: size.sub_string(1)}
}
