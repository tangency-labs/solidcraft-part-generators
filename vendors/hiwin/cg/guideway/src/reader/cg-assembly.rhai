fn resolve(fields) {
    let part = read_code(fields.series + fields.ordering_code);
    let other = part.kind != "assembly";
    reject(other, "this design accepts rail-with-block codes");
    let params = station_parameters(part, common_parameters(part));
    params = place_blocks(part, params);
    answer(part, part.model, params, "HIWIN CG rail with blocks")
}

// Equal gaps between blocks and rail ends: positions are not catalog values.
fn place_blocks(part, params) {
    let extra = seal_extra(part.model, part.opts);
    let each = tnum("blocks", part.model, "L") + extra;
    let used = part.count * each;
    let gap = (part.length - used) / (part.count + 1.0);
    let copies = part.count;
    if copies < 2 { copies = 2; }
    params.seal_extra = extra.to_string();
    params.block_count = part.count.to_string();
    params.block_gap = gap.to_string();
    params.block_pitch = (each + gap).to_string();
    params.block_copies = copies.to_string();
    params
}
