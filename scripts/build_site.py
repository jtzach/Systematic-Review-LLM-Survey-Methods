"""Build the portable static website using only the Python standard library."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]

VISUALS = {
    'graphical_abstract.pdf': 'graphical-abstract.pdf',
    'figure1_research_map.svg': 'research-mind-map.svg',
    'figure1_research_map.pdf': 'research-mind-map.pdf',
    'figure2_pipeline_panels.svg': 'behavior-workflow.svg',
    'figure3_conditioning_panels.svg': 'conditioning-methods.svg',
    'figure4_validation_example.svg': 'validation-example.svg',
    'figure4_validation_example.pdf': 'validation-example.pdf',
}

def build(output: Path, require_manuscript: bool = False) -> dict:
    output = output.resolve()
    if not output.is_relative_to(ROOT):
        raise ValueError('Build output must be inside this repository')
    if output == ROOT or output in (ROOT/'site', ROOT/'data', ROOT/'manuscript'):
        raise ValueError('Build output cannot replace a source directory')
    source = ROOT/'site'
    required = [source/'index.html', source/'app.js', source/'engine.mjs', source/'styles.css', ROOT/'data/evidence.json', ROOT/'data/graph.json']
    required.extend([source/'guide.css', *(ROOT/'manuscript'/filename for filename in VISUALS)])
    guide = ROOT/'docs'/'persona-atlas-visual-guide.pdf'
    required.append(guide)
    if require_manuscript:
        required.append(ROOT/'docs/commtr-review.pdf')
    for path in required:
        if not path.is_file():
            raise FileNotFoundError(path)
    output.mkdir(parents=True, exist_ok=True)
    files = {}
    def copy(path: Path, relative: Path):
        destination = output/relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
        files[relative.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    for path in sorted(source.rglob('*')):
        if path.is_file() and not any(p.startswith('.') for p in path.relative_to(source).parts):
            if path.name.endswith(('.test.js', '.test.mjs')) or 'tests' in path.relative_to(source).parts:
                continue
            copy(path, path.relative_to(source))
    for name in ('evidence.json', 'graph.json','catalogue_metadata.json','pilot.json'):
        copy(ROOT/'data'/name, Path('data')/name)
    for source_name, web_name in VISUALS.items():
        copy(ROOT/'manuscript'/source_name, Path('visuals')/web_name)
    copy(guide, Path('downloads')/guide.name)
    manuscript = ROOT/'docs/commtr-review.pdf'
    if manuscript.is_file():
        copy(manuscript, Path('downloads/manuscript.pdf'))
    for name in ('search.pdf','retrieval.md','pilot.md','qualitative-study.md'):
        copy(ROOT/'docs'/name,Path('downloads')/name)
    manifest = {
        'name': 'Persona Atlas',
        'targetJournal': 'Communications in Transportation Research',
        'scientificStatus': 'Working evidence collection; human review and eligibility resolution remain open',
        'sourceSnapshot': '2026-11-10',
        'files': files,
    }
    (output/'build-manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf8')
    return {'output': str(output), 'files': len(files), 'manuscriptAvailable': manuscript.is_file()}

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=ROOT/'dist')
    parser.add_argument('--require-manuscript', action='store_true')
    args = parser.parse_args()
    print(json.dumps(build(args.output, args.require_manuscript)))
