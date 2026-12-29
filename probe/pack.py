"""All generator packages of this commit as the parts-library zip lays them out: OUT/Generators/<id>/."""
import sys
from concurrent.futures import ThreadPoolExecutor
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime import model, provenance, registry
loader = SourceFileLoader("workshop", str(ROOT / "tools/workshop"))
ws = module_from_spec(spec_from_loader("workshop", loader)); loader.exec_module(ws)
out = Path(sys.argv[1])
work = [(g, p.parent) for g in registry.generators() if provenance.badge(g)[0] for p in sorted(g.dir.glob("parametric/*/generator.toml"))]
def one(item):
    g, folder = item
    model.build_design(folder)
    m, files = ws.package_files(g, folder)
    for name, data in files.items():
        to = out / "Generators" / m["id"] / name
        to.parent.mkdir(parents=True, exist_ok=True)
        to.write_bytes(data)
    return sum(map(len, files.values())), len(files)
with ThreadPoolExecutor(4) as pool:
    sizes = list(pool.map(one, work))
print(f"packages {len(sizes)}  files {sum(n for _, n in sizes)}  unpacked {sum(s for s, _ in sizes)/1e6:.1f} MB")
