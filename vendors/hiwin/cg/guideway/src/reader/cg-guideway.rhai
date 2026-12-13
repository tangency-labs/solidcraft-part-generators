fn resolve(fields) {
    let part = read_code(fields.code);
    let other = part.kind != "rail";
    reject(other, "this design accepts rail-only codes");
    let params = station_parameters(part, common_parameters(part));
    answer(part, "CGR" + part.size, params, "HIWIN CG rail")
}
