"""Package the verified public dist/ into a single, self-contained Persona Atlas HTML file.

From the repo root, run python scripts/build_site.py and then python scripts/offline.py.
Only the public build manifest is read. No private study files or PDF collection are scanned.
"""
import base64
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
OUTPUT = ROOT.parent / "output" / "Persona-Atlas-10-pages.html"
TYPES = {
    ".svg": "image/svg+xml",
    ".pdf": "application/pdf",
    ".md": "text/plain;charset=utf-8",
    ".json": "application/json",
    ".png": "image/png",
}
IMPORT = re.compile(r"""^import\s*\{([^}]+)\}\s*from\s*['"]\./([\w.-]+)['"]\s*;""", re.M)
EXPORT = re.compile(r"^export\s+(?=(?:const|let|function|class)\s+([\w$]+))", re.M)
RENDER = re.compile(r"^([ \t]*(?:root|dialog)\.innerHTML\s*=\s*)(.*);[ \t]*$", re.M)

# The app renders markup strings. Substitute URLs before insertion so the browser
# never tries to load images from the directory containing the standalone file.
RUNTIME = r"""
const modules = Object.create(null);
const assetURLs = new Map();
function readBytes(key) {
  if (!Object.hasOwn(assets,key)) throw Error('Missing local asset: '+key);
  return Uint8Array.from(atob(assets[key][1]), c=>c.charCodeAt(0));
}
function localJSON(key) {
  return JSON.parse(new TextDecoder().decode(readBytes(key)));
}
function localURL(key) {
  if (!assetURLs.has(key)) {
    const blob = new Blob([readBytes(key)], {type:assets[key][0]});
    assetURLs.set(key, URL.createObjectURL(blob));
  }
  return assetURLs.get(key);
}
function localMarkup(html) {
  return html.replace(/<(a|img)\b[^>]*>/gi, tag => {
    const link = tag.match(/\s(src|href)="([^"]+)"/);
    if (!link || !Object.hasOwn(assets,link[2])) return tag;
    const [,attr,key] = link;
    tag = tag.replace(link[0], ' '+attr+'="'+localURL(key)+'"');
    if (attr==='href' && (/\sdownload\b/.test(tag) || /\.(json|md)$/.test(key))) {
      const file = key.split('/').pop();
      tag = tag.replace(/\sdownload(?:="[^"]*")?/,'').slice(0,-1)+' download="'+file+'">';
    }
    return tag;
  });
}
"""


def public_files():
    sums = json.loads((DIST / "build-manifest.json").read_text(encoding="utf-8"))["files"]
    files = {}
    for name, digest in sums.items():
        path = (DIST / name).resolve()
        if not path.is_relative_to(DIST.resolve()) or not re.fullmatch(r"[\w./-]+", name):
            raise ValueError(f"Unexpected manifest path {name}")
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != digest:
            raise ValueError(f"Changed file {name}. Run scripts/build_site.py first.")
        files[name] = content
    return files


def bundle(files):
    """Wrap the site's named imports and declaration exports in dependency order."""
    parts, done, visiting = [], set(), set()

    def visit(name):
        if name in done:
            return
        if name in visiting:
            raise ValueError(f"Circular dependency {name}")
        visiting.add(name)

        def resolve(match):
            bindings, module = match.groups()
            visit(module)
            return "const {" + bindings + "} = modules[" + json.dumps(module) + "];"

        code = IMPORT.sub(resolve, files[name].decode("utf-8").replace("\r\n", "\n"))
        exports = EXPORT.findall(code)
        code = EXPORT.sub("", code)
        if re.search(r"^(?:import|export)\b", code, re.M):
            raise ValueError(f"Unsupported module declaration in {name}")
        if name == "app.js":
            code, loads = re.subn(r"^ const load=async file=>.*$",
                                  " const load=async file=>localJSON('data/'+file+'.json');", code, flags=re.M)
            code, renders = RENDER.subn(r"\1localMarkup(\2);", code)
            if loads != 1 or renders != 2 or "fetch(" in code:
                raise ValueError("Check app.js data loading and render calls before packaging.")
        parts.append("modules[" + json.dumps(name) + "] = (()=>{\n" + code +
                     "\nreturn {" + ",".join(exports) + "};\n})();")
        visiting.remove(name)
        done.add(name)

    visit("app.js")
    return "\n".join(parts)


def build():
    files = public_files()
    html = files["index.html"].decode("utf-8")
    icon = files["favicon.svg"]
    mark = re.search(r"<svg\b[^>]*>(.*)</svg>", icon.decode("utf-8"), re.S)[1]
    html = html.replace('<use href="favicon.svg#mark"/>', mark)
    html = html.replace('href="favicon.svg"', 'href="data:image/svg+xml;base64,' +
                        base64.b64encode(icon).decode("ascii") + '"')
    assets = {}
    for name, content in files.items():
        suffix = Path(name).suffix
        if name in ("index.html", "favicon.svg") or suffix in (".js", ".mjs"):
            continue
        if suffix == ".css":
            css = content.decode("utf-8")
            if "</style" in css.lower() or re.search(r"""url\((?!['"]?data:)""", css):
                raise ValueError(f"Check linked assets in {name}")
            html = html.replace(f'<link rel="stylesheet" href="{name}">', f"<style>{css}</style>")
        else:
            assets[name] = [TYPES[suffix], base64.b64encode(content).decode("ascii")]
    script = "const assets = " + json.dumps(assets, sort_keys=True) + ";\n" + RUNTIME + bundle(files)
    if "</script" in script.lower():
        raise ValueError("Inline script contains a closing HTML tag.")
    html = html.replace('<script type="module" src="app.js"></script>',
                        '<script type="module">\n' + script + "\n</script>")
    if '<script type="module">' not in html or '<link rel="stylesheet"' in html or 'href="favicon.svg' in html:
        raise ValueError("Check index.html asset tags before packaging.")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(html.encode("utf-8"))
    print(f"{OUTPUT} ({OUTPUT.stat().st_size:,} bytes, {len(assets)} embedded assets)")


if __name__ == "__main__":
    build()
