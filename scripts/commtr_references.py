"""Build the COMMTR author–year references from the manuscript's braced BibTeX fields.

Run python scripts/commtr_references.py [--json path/to/citations.json].
The preprints are cited at the version assessed. Formatting does not verify
publication status or justify substituting a later journal article.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import unicodedata

MANUSCRIPT = Path(__file__).resolve().parents[1] / 'manuscript'

# Presentation-only metadata for abbreviated entries in references.bib.
# Keep the original bibliography intact for previous manuscript versions.
ADDITIONS = {
    # https://pubmed.ncbi.nlm.nih.gov/33782057/
    'AI4T_PRISMA': {'extra_authors': 'Isabelle Boutron and Tammy C. Hoffmann and Cynthia D. Mulrow'},
    # https://pubmed.ncbi.nlm.nih.gov/33499930/
    'AI4T_PRISMAS': {'extra_authors': 'Ana Patricia Ayala and David Moher and Matthew J. Page'},
    # https://aclanthology.org/2025.findings-emnlp.1261/
    'AI4T_BC01': {'pages': '23212-23237'},
    # https://doi.org/10.1145/3772318.3790608
    'AI4T_BR06': {'pages': '1-23'},
    # https://link.springer.com/chapter/10.1007/978-3-032-14518-5_20
    'AI4T_REC000567': {'booktitle': 'Software Business. ICSOB 2025. Lecture Notes in Business '
                                   'Information Processing', 'volume': '574', 'pages': '251-266',
                       'doi': '10.1007/978-3-032-14518-5_20'},
    # https://www.finna.fi/Record/aaltodoc.123456789_140141?lng=en-gb
    'AI4T_REC001321': {'venue': 'Master’s thesis. Aalto University, Finland.',
                       'permalink': 'https://urn.fi/URN:NBN:fi:aalto-202510208310'},
}


def cited_entries():
    text = (MANUSCRIPT / 'content.tex').read_text(encoding='utf-8')
    text = re.sub(r'(?m)(?<!\\)%.*$', '', text)
    groups = re.findall(r'\\cite(?:p|t|author|yearpar|year)?\*?(?:\[[^\]]*\]){0,2}\{([^}]+)\}', text)
    keys = {key.strip() for group in groups for key in group.split(',')}
    if not keys:
        raise ValueError('No citations found in content.tex')

    bib = (MANUSCRIPT / 'references.bib').read_text(encoding='utf-8-sig')
    entries = {}
    for block in re.split(r'(?m)^@', bib)[1:]:
        head, _, body = block.partition('\n')
        key = head.split('{', 1)[-1].rstrip(', ').strip()
        if key not in keys:
            continue
        if key in entries:
            raise ValueError(f'Duplicate BibTeX key {key}')
        fields = {}
        for raw in body.splitlines():
            if raw.strip() in ('', '}'):
                continue
            field = re.fullmatch(r'\s*(\w+)\s*=\s*\{(.*)\},?\s*', raw)
            if not field:
                raise ValueError(f'{key}: expected one braced field per line, got {raw!r}')
            name, value = field.groups()
            fields[name] = value.removeprefix('{').removesuffix('}').replace(r'\&', '&')
        for name, value in ADDITIONS.get(key, {}).items():
            fields.setdefault(name, value)
        entries[key] = fields
    missing = keys - entries.keys()
    if missing:
        raise ValueError(f'No references for {sorted(missing)}')
    return entries


def sort_text(text):
    return ''.join(ch for ch in unicodedata.normalize('NFKD', text.casefold())
                   if not unicodedata.combining(ch))


def parse_name(name):
    if ', ' in name:
        last, first = name.split(', ', 1)
    elif name.endswith(' Al Faruque'):
        first, last = name.removesuffix(' Al Faruque'), 'Al Faruque'
    else:
        first, _, last = name.rpartition(' ')
    initials = ''.join('-'.join(part[0].upper() + '.' for part in word.split('-') if part)
                       for word in re.split(r'[\s.]+', first) if word)
    return last, initials


def author_names(entry):
    names = entry['author'].split(' and ')
    more = names[-1] == 'others'
    if more:
        names.pop()
        if len(names) == 3 and 'extra_authors' in entry:
            names.extend(entry['extra_authors'].split(' and '))
    return [parse_name(x) for x in names], more


def venue_and_url(entry):
    if entry.get('howpublished') == 'arXiv preprint':
        identifier = re.search(r'arXiv:(\d{4}\.\d{4,5}(?:v\d+)?)', entry['note'])[1]
        # An unversioned DOI alone can redirect to a different preprint.
        return 'arXiv preprint.', 'https://arxiv.org/abs/' + identifier
    if 'venue' in entry:
        return entry['venue'], entry['permalink']
    if 'journal' in entry:
        venue = entry['journal']
    elif 'booktitle' in entry:
        venue = 'In: ' + entry['booktitle']
    else:
        raise ValueError(f"Check source type for {entry['title']}")
    if entry.get('volume'):
        venue += ' ' + entry['volume']
        if entry.get('number'):
            venue += '(' + entry['number'] + ')'
    if entry.get('pages'):
        venue += ', ' + re.sub(r'-{1,2}', '–', entry['pages'])
    url = 'https://doi.org/' + entry['doi'] if 'doi' in entry else entry['url']
    return venue + '.', url


def formatted(entries):
    authors = {k: author_names(v) for k, v in entries.items()}
    distinct = defaultdict(set)
    for names, _ in authors.values():
        last, initials = names[0]
        distinct[last].add(initials)
    labels = {}
    for key, (names, more) in authors.items():
        last, initials = names[0]
        label = f'{initials} {last}' if len(distinct[last]) > 1 else last
        if len(names) >= 3 or more:
            label += ' et al.'
        elif len(names) == 2:
            label += ' and ' + names[1][0]
        labels[key] = label
    counts = Counter((labels[k], e['year']) for k, e in entries.items())
    seen = Counter()

    def order(k):
        last, initials = authors[k][0][0]
        return (sort_text(last), initials, entries[k]['year'], sort_text(entries[k]['title']), k)

    results = {}
    for key in sorted(entries, key=order):
        entry = entries[key]
        pair = labels[key], entry['year']
        year = entry['year']
        if counts[pair] > 1:
            year += chr(ord('a') + seen[pair])
            seen[pair] += 1
        names, more = authors[key]
        listed = ', '.join(f'{last}, {initials}' if initials else last for last, initials in names[:6])
        if len(names) > 6 or more:
            listed += ', et al.'
        title = entry['title'].replace('--', '–')
        if not title.endswith(('.', '?', '!')):
            title += '.'
        venue, url = venue_and_url(entry)
        results[key] = {
            'cite': labels[key] + ', ' + year,
            'reference': f'{listed}, {year}. {title} {venue} {url}',
        }
    return results


def escape(s):
    return re.sub(r'[&%#_$]', lambda m: '\\' + m[0], s).replace('\u2013', '--').replace('\u2019', "'")


def tex(entries):
    lines = ['% Generated by scripts/commtr_references.py. Revise the metadata at source.',
             r'\begin{thebibliography}{' + str(len(entries)) + '}']
    for key, item in entries.items():
        authors, year = item['cite'].rsplit(', ', 1)
        ref, url = item['reference'].rsplit(' ', 1)
        lines.append(r'\bibitem[' + escape(authors) + '(' + year + ')]{' + key + '}')
        lines.append(escape(ref) + r' \url{' + url + '}')
    return '\n'.join(lines + [r'\end{thebibliography}', ''])


if __name__ == '__main__':
    args = ArgumentParser(description=__doc__)
    args.add_argument('--json', type=Path, help='Also export ordered citation data for Word.')
    opts = args.parse_args()
    refs = formatted(cited_entries())
    (MANUSCRIPT / 'commtr-refs.tex').write_text(tex(refs), encoding='utf-8', newline='\n')
    if opts.json:
        opts.json.parent.mkdir(parents=True, exist_ok=True)
        opts.json.write_text(json.dumps(refs, ensure_ascii=False, indent=2) + '\n',
                             encoding='utf-8', newline='\n')
    print(f'Generated {len(refs)} references.')
