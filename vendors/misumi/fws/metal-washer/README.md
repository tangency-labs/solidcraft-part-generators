# MISUMI configurable metal washers

`misumi.fws.metal-washer` 0.1.0: the FWS (standard grade) and FWAS (precision grade) washers and their material and finish forms, from the MISUMI FA
catalog 2019 US, pp.2310 and 2311. Every data row in `data/` cites it. Not made, endorsed or checked by MISUMI.

## Codes

`<type>-D<D>-V<V>-T<T>`, then at most two alterations, for example `FWSSC-D71-V50.0-T10.0` or `FWASS-D20-V10-T5-VKC`.

| Field | Values |
| --- | --- |
| type | standard: FWS, FWSSC, FWSSB, FWSSM, FWSSR, FWSA, FWSSA, FWSSAB, FWSBB, FWSSS, FWSSSR, FWSUS; precision: FWAS, FWASC, FWASB, FWASM, FWASR, FWSAA, FWASA, FWASS, FWASSR, FWASU |
| D | 4 to 20 in 0.5 steps, 21 to 100 in 1 mm steps; up to 30 for FWSUS and FWASU, up to 60 for FWSAA, FWASA, FWASS and FWASSR |
| V | 0 (no hole), 2, 2.6, or 3 to 90 in 0.5 steps; standard grade inside the printed wall conditions, precision grade under D |
| T | 1 to 10 in 0.1 steps, 5 to 10 above D 60; at least 2 for aluminum, 316 stainless and brass |
| alteration | KC, SC, WSC, VKC, DKC, HKC, CC, WCC, CV, WCV, WVE, each inside its printed conditions |

Two alterations are accepted when one is VKC, DKC or HKC (they change a tolerance only), except VKC with WVE (printed) and DKC with HKC
(both set the O.D.). Two shape alterations are not modeled. p.2311 prints no wall condition for the precision grade and no upper limit for
WVE: only a hole smaller than D is required.

## What is modeled

The washer lies on z = 0, axis along Z. The SC flat is toward -X, the KC keyway toward +Y, a single CC or CV chamfer on the face at
z = T. The unsized edge chamfers of the plain washer and every tolerance are not drawn.
