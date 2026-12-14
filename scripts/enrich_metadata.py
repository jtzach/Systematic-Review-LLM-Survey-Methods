"""Rebuild the public display layer from its frozen bibliographic facts.

The canonical inputs in catalogue_metadata.json are 'sources', keyed by family
ID. Each is a compact bibliographic observation made on 2026-12-14 from the
public record identified in sourceUrl. No text of a paper is needed. Edit an
observation only after checking the version. Run this script without arguments
to refresh the derived records or with --check to detect drift, without network.
This intentionally does not rewrite the review's dated assessment snapshot.
"""
import argparse
import collections
import html
import json
from pathlib import Path
import re
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data' / 'catalogue_metadata.json'
DATE = '2026-12-14'
PUBLISHERS = {
    'Institute of Electrical and Electronics Engineers (IEEE)': 'IEEE',
    'SAGE Publications': 'SAGE',
    'Elsevier BV': 'Elsevier',
    'Association for Computational Linguistics': 'ACL',
    'Association for the Advancement of Artificial Intelligence (AAAI)': 'AAAI',
    'American Society of Civil Engineers (ASCE)': 'ASCE',
    'International Foundation for Autonomous Agents and Multiagent Systems': 'IFAAMAS',
    'MDPI AG': 'MDPI',
    'ASME International': 'ASME',
    'Instituto Politecnico Nacional/Centro de Investigacion en Computacion': 'IPN / CIC',
    'Springer Science and Business Media LLC': 'Springer Nature',
    'Springer Nature Singapore': 'Springer Nature',
    'Springer Nature Switzerland': 'Springer Nature',
    'Springer Fachmedien Wiesbaden': 'Springer Nature',
}
TYPES = {
    'journal-article': 'journal', 'proceedings-article': 'proceedings',
    'book-chapter': 'chapter', 'posted-content': 'preprint',
    'data-Dataset': 'repository', 'data-Software': 'repository',
    'data-Preprint': 'preprint', 'data-ConferencePaper': 'repository',
}
NOTES = {
    'REC000900': 'The Crossref title changed. DOI and author list match the earlier search record. This excluded report concerns maritime operators.',
    'REC003668': 'DataCite now lists a different title and creator from the search snapshot. Both need checking. This DOI identifies a dataset.',
    'REC000764': 'Author order differs between the assessment bibliography and Crossref. The display follows the registry.',
    'REC001596': 'Two author strings in Crossref may represent one person. They are retained as deposited.',
    'REC002411': 'The available JSAI version has two authors. The IEEE target is a separate version still awaiting assessment.',
    'REC006803': 'The author-hosted manuscript has a placeholder publication DOI. No publisher is assigned.',
    'REC003709': 'The archive labels this item ConferencePaper. A proceedings publisher has not been established.',
    'ROAD10': 'Crossref lists a 2027 issue and no online date. Excluded from year totals until an earlier publication date is verified.',
}
def clean(s):
    return ' '.join(html.unescape(s).split()) if s else None


def publisher(s):
    return PUBLISHERS.get(s, s)


def resolve(row, obs):
    identifier = row['id']
    src = obs['source']
    key = obs.get('doi')
    url = obs['sourceUrl']
    venue = clean(obs.get('container'))
    source_kind = obs['publication']
    kind = TYPES.get(source_kind, source_kind)
    host = obs.get('host')
    date = obs.get('year')
    first = obs.get('first')
    qualifier = obs.get('dateBasis', 'source record')
    pub = obs.get('publisher')
    arxiv = obs.get('arxiv')
    if arxiv:
        numbered = 'v' in arxiv
        assert arxiv in row['sourceUrl'], (identifier, arxiv)
        date = date if numbered else first
        qualifier = 'numbered arXiv version' if numbered else 'initial arXiv posting'
        host = 'arXiv'
        key = '10.48550/arXiv.' + arxiv.split('v')[0]
    elif kind == 'preprint' and key:
        if key.startswith('10.2139/'):
            host = 'SSRN'
        elif key.startswith('10.21203/'):
            host = 'Research Square'
        elif key.startswith('10.64898/'):
            host = 'medRxiv'
    if pub == 'Association for the Advancement of Artificial Intelligence (AAAI)' and venue.startswith('Proceedings of the AAAI'):
        kind = 'proceedings'
    if date and date > int(DATE[:4]):
        date = None
        qualifier = 'future issue only'
    # A DOI registrant for posted content is not its peer-reviewed publisher.
    if kind in ('preprint', 'thesis', 'repository', 'other'):
        pub = None
    if not host:
        host = {'ACL': 'ACL Anthology', 'AAAI': 'AAAI', 'Tsinghua University Press': 'SciOpen',
                'IEEE': 'IEEE Xplore', 'SAGE': 'SAGE Journals', 'ACM': 'ACM Digital Library',
                'Elsevier': 'ScienceDirect', 'Springer Nature': 'Springer Nature'}.get(publisher(pub))
    if not host and row.get('sourceUrl') and urlparse(row['sourceUrl']).hostname != 'doi.org':
        host = urlparse(row['sourceUrl']).hostname
    if not host:
        host = 'DOI resolver' if url.startswith('https://doi.org/') else urlparse(url).hostname
    version = ('arXiv ' + arxiv if arxiv else obs.get('version') or
               {'journal':'Journal article', 'proceedings':'Conference proceedings', 'chapter':'Book chapter',
                'preprint':'Preprint', 'thesis':'Thesis', 'repository':'Repository record'}.get(kind))
    if src == 'DataCite':
        version = 'Archived ' + source_kind[5:].lower().replace('conferencepaper', 'conference paper')
    extra = NOTES.get(identifier)
    provenance = f'{src} • {qualifier}.'
    if extra:
        provenance += ' ' + extra
    linked = obs.get('possiblePublication')
    if linked:
        provenance += ' A publication match awaits full-text comparison and is excluded from publisher counts.'
    return {
        'title': clean(obs['title']), 'authors': [clean(x) for x in obs['authors']],
        'year': date, 'firstYear': first, 'yearBasis': qualifier,
        'publisher': publisher(pub), 'publisherAsRecorded': pub,
        'venue': venue, 'host': host, 'url': url, 'doi': key, 'type': kind,
        'version': version, 'provenance': provenance, 'source': src,
        'possiblePublication': linked,
    }


def counts(rows, field):
    return dict(sorted(collections.Counter((r[field] or 'unassigned') for r in rows.values()).items(),
                       key=lambda item: (-item[1], str(item[0]))))


def build(evidence, sources):
    rows = {r['id']: r for r in evidence['records']}
    assert rows.keys() == sources.keys(), sorted(rows.keys() ^ sources.keys())
    records = {i: resolve(r, sources[i]) for i, r in rows.items()}
    for key, r in records.items():
        assert r['url'].startswith('https://') and r['title'] and r['authors'], key
        assert r['type'] in {'journal','proceedings','chapter','thesis','preprint','repository','other'}
        assert not r['publisher'] or r['type'] in {'journal','proceedings','chapter'}
        if r['type'] == 'preprint':
            assert not r['publisher'] and r['host']
        if r['doi']:
            assert re.fullmatch(r'10\.\d{4,9}/\S+',r['doi'])
    stats = {
        'total': len(records),
        'withAuthors': sum(bool(r['authors']) for r in records.values()),
        'withYear': sum(bool(r['year']) for r in records.values()),
        'withPublisher': sum(bool(r['publisher']) for r in records.values()),
        'withCandidatePublication': sum(bool(r['possiblePublication']) for r in records.values()),
        'byType': counts(records,'type'), 'byPublisher': counts(records,'publisher'),
    }
    return {
        'metadata': {
            'checked': DATE, 'evidenceCutoff':evidence['metadata']['sourceCutoff'],
            'unit': 'One working catalogue record per report family. The same study may have multiple records.',
            'scope': 'Publication metadata supplements the frozen assessment without changing any eligibility decision. Human review is pending.',
            'publishers': 'Only journals, proceedings and chapters with identified publishers contribute. Labels group Springer Nature imprints and use common abbreviations. See publisherAsRecorded for registry labels. Preprint services and repositories are separate.',
            'years': 'Numbered arXiv versions use the revision year, while unnumbered links use first posting. Other records use registered publication or repository dates. A future issue without an online date is undated.',
            'authors': 'Author or depositor names are retained as listed by the cited record. Name variants and homonyms have not been disambiguated.',
            'versions': 'Possible later publications come from the limited reference audit of 34 arXiv citations. They are not independent studies and do not replace assessed preprints.',
            'provenance': 'Source facts are keyed by catalogue ID. Crossref and DataCite metadata use exact DOIs. arXiv metadata uses source IDs. Other records identify their primary or institutional sources. Hosting services follow the record or publisher platform.',
        },
        'stats':stats, 'records':records, 'sources':sources,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    evidence = json.loads((ROOT/'data/evidence.json').read_text(encoding='utf-8'))
    frozen = json.loads(OUT.read_text(encoding='utf-8'))
    built = build(evidence, frozen['sources'])
    if args.check:
        if built != frozen:
            raise SystemExit('Bibliographic labels are stale. Run scripts/enrich_metadata.py')
    else:
        OUT.write_text(json.dumps(built, ensure_ascii=False, indent=2)+'\n', encoding='utf-8', newline='\n')
    print(json.dumps(built['stats'], ensure_ascii=False))


if __name__ == '__main__':
    main()
