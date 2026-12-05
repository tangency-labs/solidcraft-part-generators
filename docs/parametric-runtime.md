# Parametric runtime

Every parametric harness uses `runtime/parametric/`. Generator folders retain geometry construction, catalogue mapping, fixtures and entry points; CLI execution, Rhai calls, measurement adapters and faithfulness conversion live in the shared package. `runtime/fieldtemplate.py` and `runtime/rhai-run` are unchanged.

`ci.sh` first runs the original build and proof and converts its results. Its final `python3 -m runtime.parametric.links GENERATOR OUTDIR` call inspects `solidcraft-cli commands` once per process. If `component.set_link_parameters` is absent, the existing faithfulness file is left byte-for-byte unchanged by this final step. No version-number heuristic enables link checks.

On a supporting build the link proof inserts the fixture code's resolved configuration and parameter map into an empty assembly, measures it against that code built directly by Python, then changes the returned component id with `merge: true` and compares against the second code built directly. HIWIN reference builds disable appearance, screws, caps and the base plate, as its original harness does. The source `.sc` is never edited by these tests.

The third command attempts the fixture's invalid value. Since the draft specifies the refusal semantics but no fixed error string, the row uses `direct={"refused": true}` and preserves the verbatim CLI refusal under `changed.message`. `changed.refused` is true only if the command refuses and its message names the parameter and a rule/restriction. Acceptance, unrelated topology errors and unknown commands fail. `tools/parametric-verdict` recognizes this sentinel; numeric tolerances, spec counts and rejection-message equality retain their existing rules. A failed link proof records a failing rebuild row.

## CI

The workflow runs every parametric generator on each SolidCraft release in `matrix.sc_ver`, downloaded from the official
`tangency-labs/solidcraft` releases. Pull requests run only the generators they touch (all of them when `runtime/` or `tools/`
changes); with no parametric generators the matrix is skipped.

## API

The following list includes the retained orchestration adapters, so existing calling conventions are explicit.

### runtime/parametric/__init__.py

- `cli(cmds, src=None, save=None, name='step', workdir=None, error_style='legacy')`: Adapter preserving the existing harness calling convention.
- `rhai(pkg, fn, *args)`: Adapter preserving the existing harness calling convention.
- `measure(sc_path, out_dir, tag, threads=True, include_threads=True)`: Adapter preserving the existing harness calling convention.
- `subst(o, old, new)`: The spec check names the body after the code (the Python build does); the inserted body keeps the model's own name:
- `spec_check(mod, part, host_sc, out, body, code)`: Run `mod.check(part, host_sc, out)` with every body reference renamed from `code` to `body`.
- `supports_link_parameters()`: Inspect the JSON command catalogue once per harness process.

### runtime/parametric/absolute.py

- `summarize(m)`: retain absolute bounds and per-body names for guideway spec checks.
- `c(command, **params)`: Adapter preserving the existing harness calling convention.
- `AbsoluteHarness.__init__(self, out)`: Retained harness operation using the shared runtime.
- `AbsoluteHarness.run(self, cmds, name, base=None, save=None, allow_fail=False)`: solidcraft-cli run on `base` (a design) with these commands; -> (results or None, error or None)
- `AbsoluteHarness.measure(self, path, name)`: Retained harness operation using the shared runtime.
- `fmt(m)`: Adapter preserving the existing harness calling convention.
- `same(a, b, tol=1e-06)`: Adapter preserving the existing harness calling convention.

### runtime/parametric/build.py

- `cell(v)`: Adapter preserving the existing harness calling convention.
- `run(cli, cmds, workdir, src=None, save=None)`: Adapter preserving the existing harness calling convention.
- `build_model(spec: Spec, pkg: Path, cli: str)`: Adapter preserving the existing harness calling convention.

### runtime/parametric/guideway.py

- `run(cmds, name, base=None, save=None)`: Shared guideway proof operation; series and plans are supplied by its vendor entry point.
- `measure(path, name)`: Shared guideway proof operation; series and plans are supplied by its vendor entry point.
- `clean(m)`: Shared guideway proof operation; series and plans are supplied by its vendor entry point.
- `python_part(code, tag)`: Shared guideway proof operation; series and plans are supplied by its vendor entry point.
- `instance(parsed, code, tag, extra=None)`: The parametric part at a configuration row and parameter values: 0.50.0 has no free parameters on insert_design, so the values are
- `param_check(s, path, tag)`: Shared guideway proof operation; series and plans are supplied by its vendor entry point.
- `python_check(s, path)`: Shared guideway proof operation; series and plans are supplied by its vendor entry point.
- `do_code(line)`: one line of codes.txt -> the report row
- `do_rebuild(plan)`: Shared guideway proof operation; series and plans are supplied by its vendor entry point.
- `probes()`: what 0.50.0 does with a link: insert a row at its defaults, a free parameter on insert, set_link_parameters, parameters.change in the assembly
- `limits()`: where the model's range rules apply on 0.50.0
- `main(S, plans, par, out)`: Shared guideway proof operation; series and plans are supplied by its vendor entry point.

### runtime/parametric/harness.py

- `measure(sc_path, out_dir, tag)`: Adapter preserving the existing harness calling convention.
- `Harness.__init__(self, gen_dir, pkg_dir, model, support_from, extra_refusals, rebuild, blocked, check_module='check', extra_valid=())`: Retained harness operation using the shared runtime.
- `Harness.rhai(self, fn, *args)`: Retained harness operation using the shared runtime.
- `Harness.resolve(self, code)`: code -> (('ok', result) | ('refused', kind, message), fields)
- `Harness.python_message(self, code)`: Retained harness operation using the shared runtime.
- `Harness.python_part(self, code, out)`: Retained harness operation using the shared runtime.
- `Harness.rows_summary(self, R)`: Retained harness operation using the shared runtime.
- `Harness.insert(self, code, res, out, tag)`: a host design inserting the package model with the row Rhai chose; the component is named after the code
- `Harness.spec_check(self, support, host_sc, out, body, tag)`: Retained harness operation using the shared runtime.
- `Harness.run(self, outdir, only=None)`: Retained harness operation using the shared runtime.
- `Harness.templates_index(self, code)`: Retained harness operation using the shared runtime.
- `faithfulness(results, gen_id, blocked, path)`: Adapter preserving the existing harness calling convention.
- `table_row(pkg, name, key)`: a row of the package's tables/<name>.csv with the cells typed as the Python generator types data/*.csv (empty is None)
- `with_description(cls, description, **kw)`: a Support of the generator (its dataclass) whose description is the text Rhai made
- `main(h: Harness, gen_id: str, blocked, argv=None)`: Adapter preserving the existing harness calling convention.
- `report_md(results)`: results.json -> the markdown tables of a generator's parametric README (python | parametric | spec check | equal?)

### runtime/parametric/links.py

- `resolve(package, code)`: Resolve a fixture through the same field templates and Rhai as the harness.
- `direct(generator, code, work, tag, options=None)`: Build and measure the reference code directly with the Python generator.
- `link_rows(generator, package, model, fixture, work)`: Insert overrides, edit that saved link, and require a parameter-naming refusal.
- `check_links(generator_dir, outdir)`: Append optional link rows to faithfulness.json; unsupported builds keep it unchanged.

### runtime/parametric/package.py

- `Package.__init__(self, folder, no_match=None, no_match_reason="invalid", typed_code_field=None)`: Retained harness operation using the shared runtime.
- `Package.rhai(self, fn, arg)`: Retained harness operation using the shared runtime.
- `Package.parse(self, code)`: -> {ok, parameters, configuration, template, fields, provenance} or {ok: False, reason, message}
- `Package.code(self, fields, index=0)`: Retained harness operation using the shared runtime.

### runtime/parametric/process.py

- `run_build(cmds, src=None, save=None, workdir=None, detailed=False, executable=None)`: Adapter preserving the existing harness calling convention.
- `drop_default(source, target, workdir, executable)`: Try removing the seeded Default row, retaining the original design on refusal.

### runtime/parametric/results.py

- `dependencies(blocked)`: Describe draft-provided link features separately from thread follow-ups.
- `measurement(value, absolute=False)`: Normalize a measurement, retaining HIWIN's absolute bounds and MISUMI's extents.
- `spec(value)`: Format the existing passed/total spec count.
- `convert(results, gid, blocked, layout='standard')`: Convert a results dictionary without changing its row order or numeric values.
- `convert_hiwin(directory, gid="hiwin.mg.rail-set", blocked=None, guideway=False)`: Convert HIWIN report.json and rebuild.json with their original absolute bounding boxes.
- `write_faithfulness(source, target, gid, blocked, layout='standard')`: Read results and write the common verdict schema; performs no CLI calls.

## Local verification

`python tools/test-parametric-runtime` exercises capability gating and caching, byte preservation on unsupported builds, returned component ids, merge maps, refusal validation, existing verdict comparisons, fixture code validity and HIWIN absolute bounds. It never invokes SolidCraft. Tests that need the real Rhai host run when `RHAI_RUN` is set (or `rhai-run` is on PATH) and are skipped otherwise; the adoption-builder test checks every command stream offline and skips only its Rhai thread fixtures. All six committed results files also convert and pass the verdict tool with their numeric rows unchanged. SolidCraft execution, real link measurements, draft refusal text and CI artifact download remain for CI.

Some generators commit no package manifest: their `build.py` writes it at CI time (`misumi.ls.lead-screw`, `misumi.cylinder.*`), or `ci.sh` builds one package per topology under `OUTDIR/packages` and passes that folder to `runtime.parametric.native_parse` (`misumi.sprocket.roller-chain`, codes routed to the package whose folder name is their longest prefix). `runtime.parametric.ci_packages` builds those manifests offline, without SolidCraft, for `tools/test-parametric-runtime` and `tools/test-parametric-resolve`.
