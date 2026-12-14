"""Offline checks for edition-aware website metadata, independent of the review outputs."""
import json
from pathlib import Path
import re
import sys
import unittest
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / 'scripts'))
from enrich_metadata import build

def read(name):
    return json.loads((ROOT / 'data' / name).read_text(encoding='utf-8'))

EVIDENCE = read('evidence.json')
FROZEN = read('catalogue_metadata.json')
RECORDS = FROZEN['records']


class BibliographicTests(unittest.TestCase):
    def test_exact_record_coverage(self):
        self.assertEqual(len(RECORDS),181)
        self.assertEqual(set(RECORDS),{r['id'] for r in EVIDENCE['records']})
        self.assertEqual(FROZEN,build(EVIDENCE,FROZEN['sources']))

    def test_provenance_and_privacy(self):
        unique = set()
        for i,r in RECORDS.items():
            self.assertTrue(r['authors'] and all(s.strip() for s in r['authors']),i)
            self.assertTrue(r['title'] and r['source'] and r['provenance'],i)
            self.assertEqual(urlparse(r['url']).scheme,'https',i)
            self.assertNotIn(r['url'],unique,i)
            unique.add(r['url'])
            self.assertTrue(r['year'] is None or 2023 <= r['year'] <= 2026,i)
            for name in ('abstract','pdf','email','raw_text','raw_file'):
                self.assertNotIn(name,FROZEN['sources'][i])
        text = json.dumps(FROZEN,ensure_ascii=False)
        self.assertNotRegex(text,r'(?i)file:///|[a-z]:\\\\|[?&](?:code|key|token|password)=|[\w.]+@[\w.]+\.\w+')

    def test_source_links_and_edition_years(self):
        for row in EVIDENCE['records']:
            i = row['id']
            m = RECORDS[i]
            if row.get('year') is not None:
                self.assertEqual(m['year'],row['year'],i)
            if 'arxiv' in str(row.get('sourceUrl')).lower():
                key = re.search(r'\d{4}\.\d{4,5}(?:v\d+)?',row['sourceUrl']).group()
                self.assertEqual(m['url'],'https://arxiv.org/abs/'+key,i)
                self.assertEqual(m['host'],'arXiv')
                self.assertEqual(m['type'],'preprint')
                if 'v' not in key:
                    self.assertEqual(m['year'],m['firstYear'],i)
            if row.get('doi') and m['source']=='Crossref':
                self.assertEqual(m['doi'].lower(),re.sub(r'v1\.full$','',row['doi'].lower()),i)
        self.assertIsNone(RECORDS['ROAD10']['year'])
        self.assertEqual(RECORDS['ROOT02']['year'],2026)
        self.assertEqual(RECORDS['ROOT02']['firstYear'],2023)
        self.assertEqual(RECORDS['TRAVEL01']['publisher'],'Tsinghua University Press')
        self.assertEqual(RECORDS['TRAVEL01']['authors'],['Ioannis Tzachristas','Santhanakrishnan Narayanan','Constantinos Antoniou'])

    def test_publisher_counts_are_exclusive(self):
        stats = FROZEN['stats']
        self.assertEqual(sum(stats['byType'].values()),181)
        self.assertEqual(sum(stats['byPublisher'].values()),181)
        self.assertEqual(stats['withPublisher'],68)
        self.assertEqual(stats['withYear'],180)
        self.assertEqual(stats['withCandidatePublication'],14)
        for i,r in RECORDS.items():
            if r['type'] in {'preprint','repository','other','thesis'}:
                self.assertIsNone(r['publisher'],i)
            if r['possiblePublication']:
                self.assertIsNone(r['publisher'],i)
                self.assertNotEqual(r['doi'].lower(),r['possiblePublication']['doi'].lower(),i)
                self.assertIn('pending',r['possiblePublication']['status'])
        self.assertEqual(RECORDS['REC003668']['type'],'repository')
        self.assertEqual(RECORDS['REC000801']['host'],'arXiv')
        self.assertTrue(RECORDS['REC000801']['possiblePublication']['doi'].startswith('10.1145/'))

    def test_changes_to_older_records_are_marked(self):
        for i in ('REC000900','REC003668','REC000764','REC001596','REC002411'):
            self.assertGreater(len(RECORDS[i]['provenance']),75,i)
        self.assertEqual(len(RECORDS['REC002411']['authors']),2)
        self.assertEqual(RECORDS['REC002411']['host'],'J-STAGE')


if __name__ == '__main__':
    unittest.main()
