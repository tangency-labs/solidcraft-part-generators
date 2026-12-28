// Sealed -2CS5/VT143 rows refuse as "sealed version, not modeled" via the refused table.
// Exact whitelist from the cited SKF product table. No numeric table conversions.
fn text(value) {
    if value == () { return ""; }
    value.to_string().to_upper()
}
fn summary(name, page) {
    let out = "SKF " + name + ", catalog p." + page;
    out += ". Printed fit envelope; internals omitted; shoulder sizes approximate.";
    out += " Not made, endorsed or checked by SKF.";
    out
}
fn refusal(key, size) {
    let why = table("refused", key, "reason");
    if why != () { refuse("not_modelled", why.to_string()); }
    let offered = table("sizes", size, "offered");
    if offered == () {
        let msg = key + ": not a printed size of SKF spherical roller bearings 222 and 223";
        refuse("invalid", msg + "; use a designation from the cited product table");
    }
    let msg = key + ": not a printed designation; offered for " + size + ": ";
    msg += offered.to_string();
    msg += "; unlisted clearance, heat treatment and grease suffixes are refused";
    refuse("invalid", msg);
}
fn resolve(fields) {
    let size = text(fields.series) + text(fields.bore);
    if fields.reduced != () { size += "/" + text(fields.reduced); }
    let key = text(fields.series) + text(fields.bore) + text(fields.reduced);
    key += text(fields.head) + text(fields.tail);
    key += text(fields.more_head) + text(fields.more_tail);
    let name = table("bearings", key, "designation");
    if name == () { refusal(key, size); }
    let page = table("bearings", key, "page").to_string();
    let description = summary(name.to_string(), page);
    let props = #{ part_number: name.to_string(), description: description };
    #{ configuration: key, parameters: #{ ordering_code: key }, properties: props }
}
fn fields(configuration, parameters) {
    let code = parameters.ordering_code.to_string();
    let count = 3;
    let out = #{ series: code.sub_string(0, count), bore: code.sub_string(count, 2) };
    let offset = count + 2;
    if code.sub_string(offset, 2) == "20" { out.reduced = "20"; offset = offset + 2; }
    if code.len() > offset { out.head = code.sub_string(offset, 1); }
    offset = offset + 1;
    if code.len() > offset { out.tail = code.sub_string(offset); }
    out
}
