// Printed block envelopes; clearance section is appearance, approximate.
fn resolve(fields) {
    if (fields.block_type == "H" && fields.flange != "A") || (fields.block_type == "W" && fields.flange != "C") {
        refuse("invalid", "pp.129–130 require square QWH-CA or flange QWW-CC");
    }
    let model_code = "QW" + fields.block_type + fields.size.to_string() + "C" + fields.flange;
    let params = #{};
    for column in ["block_width", "block_length", "assembly_height", "block_base"] {
        params[column] = table("blocks", model_code, column).to_string();
    }
    for column in ["rail_width", "rail_height"] {
        params[column] = table("rails", fields.size.to_string(), column).to_string();
    }
    let pn = model_code + fields.preload + fields.accuracy;
    #{configuration: model_code, parameters: params, properties: #{part_number: pn, description: "HIWIN QW printed block envelope; rectangular rail clearance (appearance, approximate). Mounting holes, flange steps, raceways, seals and end caps are not modeled. Remaining dimensions and mass are declared GAPs; awaits CI."}}
}
fn fields(configuration, parameters) {
    #{}
}
