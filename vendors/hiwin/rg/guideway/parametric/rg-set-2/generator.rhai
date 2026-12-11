fn resolve(fields) {
 let code = fields.code.to_upper();
 let row = table("codes", code, "configuration");
 if row == () {
 let why = table("refusals", code, "reason");
 if why != () { refuse("invalid", why.to_string()); }
 refuse("not_modelled", "Code outside the registered sample configurations; S17 p.152-153");
 }
 #{ configuration: row.to_string(), parameters: #{}, properties: #{ part_number: code, description: "HIWIN RG catalogue envelopes; nominal bores; declared GAPs in README" } }
}
fn fields(configuration, parameters) { #{ code: configuration.to_string() } }
