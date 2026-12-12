fn resolve(fields) {
 let code = fields.code.to_upper();
 let row = table("codes", code, "configuration");
 if row == () {
 // A block has a seven-character stem; sets continue with a block count.
 // Resolve suffixes before selecting the canonical dimensional configuration.
 if code.len() >= 7 {
 let stem = code.sub_string(0, 7);
 let suffix = code.sub_string(7);
 if suffix == "" { suffix = "NONE"; }
 let dust = table("block_suffixes", suffix, "dust");
 if dust != () {
 let canonical = stem;
 if dust.to_string() != "NONE" { canonical += "+" + dust.to_string(); }
 row = table("codes", canonical, "configuration");
 }
 }
 }
 if row == () {
 let why = table("refusals", code, "reason");
 if why != () { refuse("invalid", why.to_string()); }
 refuse("not_modelled", "Code outside the registered sample configurations; S17 p.152-153");
 }
 #{ configuration: row.to_string(), parameters: #{}, properties: #{ part_number: code, description: "HIWIN RG catalog envelopes; nominal bores; declared GAPs in README" } }
}
fn fields(configuration, parameters) { #{ code: configuration.to_string() } }
