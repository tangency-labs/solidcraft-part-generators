## What changes for a user

Nothing changes in the parts. Eight MISUMI shaft generators now carry a second reading against the 2019 US catalog pages:
FXAA, FXAB, FXAC, FXHA, FXHB, FXKA, FXKB (cantilever shafts) and SFMRPS (shafts for tension).

All size, type and rule values agree with the pages.

## Errors found, not changed here

- `vendors/misumi/fxhb/cantilever-shaft/generator.toml:58`: says the page mentions possible center holes. Pages 928 and 929 print no such note.
- `vendors/misumi/sfmrps/tension-shaft/sources.toml:22` and `:32`: call the red print corrected values and names. Page 896 prints "Add. Spec. Printed in Red", and the L range of D 35 is not red.
- FXAA, FXHA (standard and stepped), FXKA, FXKB and SFMRPS: the refusals of alterations cite p.914, 926, 936 and 896; the alterations are printed on p.915, 927, 937 and 897 (`fn page()` in each `generator.rhai`, `PAGE` or `PAGES` in `src/catalogue.py`).

## Worth a decision

- FXHB20: the t table on p.928 prints t 25 for D 20 with M12. The example on p.929, `FXHB20-17-F25-MA10`, prints no t and works out at 22. The generator follows the table and refuses the example.
- Stepped FXAA, FXAB, FXAC, FXHA and FXHB with W under V and Y 7 to 16: the length of the flats is not printed. The design uses the whole Y; `not_guaranteed` does not say so.
- FXKA and FXKB No. 17 is refused (B 22 with (C) 27.5); `not_guaranteed` does not say so.

## Not tested

No model was built and no test, lint or check was run. The new `review.toml` files have not been through the repository's own checks.
