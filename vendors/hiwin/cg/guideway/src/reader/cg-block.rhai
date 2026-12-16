fn resolve(fields) {
    let part = read_code(fields.series + fields.ordering_code);
    let other = part.kind != "block";
    reject(other, "this design accepts block-only codes");
    let params = common_parameters(part);
    params.seal_extra = seal_extra(part.model, part.opts).to_string();
    params.block_count = "1";
    params.block_gap = "0";
    answer(part, part.model, params, "HIWIN CG block")
}
