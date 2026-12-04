"""'Enriched' reviewer version: trainee co-authors and Google Scholar citation badges, added
automatically.  python xml2html_cv.py --input MyCCV.xml --style enriched [--scholar page.html]
[--trainee-corrections corrections.txt]

Works on a copy of the parsed CCV data, then the normal reviewer style is built from it:
  * trainee co-authors: author names are matched to the Student/Postdoctoral Supervision list
    and marked "(*)", shown as a superscript *;
  * citation badges: each paper is matched by title to a Google Scholar profile page that the
    user saved from their own browser (no web access here), and gets the citation term for its
    count, so the usual badges appear.
Both steps also return report rows (written as CSV) so a person can check every match.
Settings: ENRICHED_* in ccv_config.py.
"""

import copy
import csv
import difflib
import html
import re
import unicodedata
from html.parser import HTMLParser

import ccv_config as cfg
from ccv_data import as_list, publication_labels, text
from style_reviewer import tidy_authors

MARK = '(*)'                    # trainee mark inside an author list (as typed in the CCV)


def _plain(value):
    """Lower case, no accents, hyphens/dots/apostrophes as spaces: 'Jo-ann Lu' -> 'jo ann lu'."""
    s = unicodedata.normalize('NFKD', text(value))
    s = ''.join(c for c in s if not unicodedata.combining(c)).lower()
    return ' '.join(re.sub(r"[^a-z0-9]+", ' ', s).split())


# --- Trainee co-authors -------------------------------------------------------------

class Trainee:
    def __init__(self, name):
        self.name = name
        words = _plain(re.sub(r'\([^)]*\)', ' ', name)).split()   # 'Hal (Hank) Yu'
        self.first = words[0] if words else ''
        # surname candidates: last word, and for 3+ words also the one before (double surnames)
        self.surnames = set(words[-1:]) | (set(words[-2:-1]) if len(words) >= 3 else set())
        # given-name spellings that count as the full name: 'jo', 'joann' for 'Jo-ann Lu'
        self.given = {''.join(words[:k]) for k in range(1, len(words))}


def load_corrections(path):
    """Read the optional corrections file. Lines (# starts a comment):
        Jane Doe = Janet Doe        the author written 'Jane Doe' is trainee 'Janet Doe'
        not J9: J Roe                in paper J9, 'J Roe' is not a trainee
        never: Alex Sample           never mark an author written 'Alex Sample'
    """
    alias, never, not_in = {}, set(), set()
    if not path:
        return alias, never, not_in
    with open(path, encoding='utf-8-sig') as f:
        for n, raw in enumerate(f, 1):
            line = raw.split('#', 1)[0].strip()
            if not line:
                continue
            m = re.match(r'(?i)never\s*:\s*(.+)$', line)
            if m:
                never.add(_plain(m.group(1)))
                continue
            m = re.match(r'(?i)not\s+([A-Za-z]{0,3}\d+\.?)\s*:\s*(.+)$', line)
            if m:
                not_in.add((m.group(1).rstrip('.').upper(), _plain(m.group(2))))
                continue
            if '=' in line:
                author, trainee = (x.strip() for x in line.split('=', 1))
                alias[_plain(author)] = trainee
                continue
            raise ValueError(f'{path}, line {n}: cannot read "{line}" '
                             '(expected "Author = Trainee", "not J9: Author" or "never: Author")')
    return alias, never, not_in


def _split_authors(authors):
    """['A Smith', ', ', 'B Jones(*)', ...]: names and separators, so the string can be rebuilt."""
    return re.split(r'(\s*[,;]\s*(?:and\s+|&\s*)?|\s+and\s+|\s*&\s*)', authors)


def _match(author, by_surname, common):
    """(trainee, rule) for one printed author name, or (None, '').
    'Jo-ann Lu', 'Joann Lu', 'Lu, Jo-ann' -> full name;  'J. Lu', 'Lu J', 'Lu JA' -> initial."""
    words = _plain(author).split()
    if len(words) < 2:
        return None, ''
    for sn in [w for w in words if w in by_surname]:
        given = [w for w in words if w != sn]
        people = by_surname[sn]
        # 1. full name: the given name(s) as written match a trainee with this surname
        for t in people:
            if set(given) & t.given or ''.join(given) in t.given:
                return t, 'full name'
        # 2. initials only (no other spelled-out given name), first initial matches
        if given and all(len(w) <= 2 and w.isalpha() for w in given):
            fits = [t for t in people if t.first[:1] == given[0][0]]
            if fits:
                if len({t.name for t in fits}) == 1 and sn not in common:
                    return fits[0], 'initial + surname'
                return fits[0], 'initial + surname (needs review)'
    return None, ''


def mark_trainees(sections, corrections=None):
    """Mark trainee co-authors '(*)' in a copy of the sections. Returns (sections, report rows)."""
    s = copy.deepcopy(sections)
    alias, never, not_in = load_corrections(corrections)
    names = {}
    for item in as_list(s.get('Student/Postdoctoral Supervision')):
        n = re.sub(r'\s*\(\*\)\s*$', '', text(item.get('Student Name')))
        if len(_plain(n).split()) >= 2:
            names.setdefault(_plain(n), Trainee(n))          # one entry per person
    trainees = list(names.values())
    by_surname = {}
    for t in trainees:
        for sn in t.surnames:
            by_surname.setdefault(sn, []).append(t)
    common = {_plain(x) for x in cfg.ENRICHED_COMMON_SURNAMES}
    owner = _owner_words(s)
    rows = []
    pubs = s.get('Publications') or {}
    for cat in pubs:
        items = as_list(pubs.get(cat))
        for label, p in zip(publication_labels(cat, len(items)), items):
            label = label.rstrip('.')
            pieces = _split_authors(tidy_authors(p.get('Authors')))
            for i in range(0, len(pieces), 2):              # even = names, odd = separators
                printed = pieces[i]
                had_mark = MARK in printed
                bare = printed.replace(MARK, '').replace('*', '').strip()
                key = _plain(bare)
                if not key or set(key.split()) == owner:
                    continue
                if key in never or (label.upper(), key) in not_in:
                    trainee, rule, status = None, 'correction (not a trainee)', 'not marked'
                    if had_mark:
                        rows.append(_row(cat, label, bare, '', rule, status))
                    pieces[i] = printed.replace(MARK, '')
                    continue
                if key in alias:
                    trainee, rule = alias[key], 'correction (same person)'
                else:
                    t, rule = _match(bare, by_surname, common)
                    trainee = t.name if t else ''
                if had_mark:                     # typed in the CCV: always kept
                    rule = 'marked (*) in the CCV' + (f'; automatic: {rule}' if rule else '')
                if not (trainee or had_mark):
                    continue
                status = 'needs review' if 'needs review' in rule and not had_mark else 'marked'
                if status == 'marked' and not had_mark:
                    pieces[i] = printed.rstrip() + MARK + printed[len(printed.rstrip()):]
                rows.append(_row(cat, label, bare, trainee, rule, status))
            p['Authors'] = ''.join(pieces)
    s['_trainee_marks'] = True
    return s, rows


def _owner_words(s):
    ident = (s.get('Personal Information') or {}).get('Identification') or {}
    return set(_plain(f"{text(ident.get('First Name'))} {text(ident.get('Family Name'))}").split())


def _row(cat, label, author, trainee, rule, status):
    return {'paper': label, 'category': cat, 'author as printed': author,
            'trainee (supervision list)': trainee, 'rule': rule, 'status': status}


# --- Google Scholar citation counts -----------------------------------------------------

class _ScholarPage(HTMLParser):
    """Rows of a saved Google Scholar profile page: title, authors, venue, cited by, year."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows, self.row, self.field, self.grays = [], None, None, 0

    def handle_starttag(self, tag, attrs):
        cls = dict(attrs).get('class') or ''
        if tag == 'tr' and 'gsc_a_tr' in cls.split():
            self.row, self.grays = {'title': '', 'authors': '', 'venue': '', 'cites': '',
                                    'year': ''}, 0
        elif self.row is not None:
            if tag == 'a' and 'gsc_a_at' in cls.split():
                self.field = 'title'
            elif tag == 'div' and 'gs_gray' in cls.split():
                self.field = 'authors' if self.grays == 0 else 'venue'
                self.grays += 1
            elif tag == 'a' and 'gsc_a_ac' in cls.split():
                self.field = 'cites'
            elif tag == 'span' and 'gsc_a_h' in cls.split():
                self.field = 'year'

    def handle_endtag(self, tag):
        if tag in ('a', 'div', 'span'):
            self.field = None if tag != 'span' or self.field == 'year' else self.field
        if tag == 'tr' and self.row is not None:
            self.rows.append(self.row)
            self.row = None

    def handle_data(self, data):
        if self.row is not None and self.field:
            self.row[self.field] += data


def read_scholar(path):
    """[{'title', 'authors', 'venue', 'cites' (int), 'year'}] from a saved Scholar profile page."""
    with open(path, 'rb') as f:
        raw = f.read()
    page = _ScholarPage()
    page.feed(raw.decode('utf-8', errors='replace'))
    rows = []
    for r in page.rows:
        r = {k: html.unescape(' '.join(v.split())) for k, v in r.items()}
        r['venue'] = re.sub(r',\s*\d{4}$', '', r['venue'])
        r['cites'] = int(r['cites']) if r['cites'].isdigit() else 0
        if r['title']:
            rows.append(r)
    if not rows:
        raise ValueError(f'{path}: no publications found. Save the Google Scholar profile page '
                         '(after clicking "Show more" until all are listed) as "Web page, complete".')
    return rows


def _title_of(p):
    for f in ('Article Title', 'Publication Title', 'Chapter Title', 'Entry Title', 'Report Title'):
        if text(p.get(f)):
            return text(p.get(f))
    return ''


def _key(title):
    return _plain(title).replace(' ', '')


def _similar(k, p, by_key, keys, owner):
    """Best Scholar row for a CCV paper whose title is not identical, checking the 5 closest:
    very similar title and year within 1; or fairly similar title, year within 1 and a shared
    co-author (other than the CV owner)."""
    year = text(p.get('Year'))[:4]
    ccv_authors = {w for w in set(_plain(p.get('Authors')).split()) - owner if len(w) > 2}

    def shared(r):
        return bool({_plain(a).split()[-1] for a in r['authors'].split(',') if _plain(a)}
                    - owner & ccv_authors)

    def year_fits(r):
        return not (year.isdigit() and r['year'][:4].isdigit()) or \
            abs(int(year) - int(r['year'][:4])) <= 1

    for cand in difflib.get_close_matches(k, keys, n=5, cutoff=cfg.ENRICHED_TITLE_SIMILARITY_LOW):
        r = by_key[cand]
        very = difflib.SequenceMatcher(None, k, cand).ratio() >= cfg.ENRICHED_TITLE_SIMILARITY
        if very and year_fits(r):
            return r, 'similar title'
        if shared(r) and (very or year_fits(r)):    # Scholar years can differ (reprints)
            return r, 'similar title, shared co-author'
    if len(k) >= 25:                                 # CCV title shortened: start of Scholar title
        for cand in keys:
            if cand.startswith(k) and year_fits(by_key[cand]) and shared(by_key[cand]):
                return by_key[cand], 'shortened title, shared co-author'
    return None, ''


def add_scholar_citations(sections, scholar_rows, source_note=''):
    """Give each CCV paper the citation badge term for its Scholar count (CCV citation terms
    are replaced; 'Best Paper' is kept). Returns (sections, report rows)."""
    s = copy.deepcopy(sections)
    by_key = {}
    for r in scholar_rows:
        by_key.setdefault(_key(r['title']), r)
    keys = list(by_key)
    owner = _owner_words(s)
    citation_terms = [t for _, t in cfg.ENRICHED_CITATION_BADGES]
    used, rows = set(), []
    pubs = s.get('Publications') or {}
    for cat in pubs:
        items = as_list(pubs.get(cat))
        for label, p in zip(publication_labels(cat, len(items)), items):
            title = _title_of(p)
            k = _key(title)
            hit, how = by_key.get(k), 'same title'
            if not hit and len(k) >= 12:
                hit, how = _similar(k, p, by_key, keys, owner)
            field = cfg.REVIEWER_BADGE_FIELD
            kept = text(p.get(field))
            for t in citation_terms:                         # Scholar replaces typed counts
                kept = re.sub(re.escape(t), '', kept, flags=re.I)
            term = ''
            if hit:
                used.add(_key(hit['title']))
                term = next((t for n, t in cfg.ENRICHED_CITATION_BADGES if hit['cites'] > n), '')
            p[field] = '; '.join(x for x in (term, kept.strip(' ;,')) if x)
            rows.append({'paper': label.rstrip('.'), 'category': cat, 'CCV title': title,
                         'Scholar title': hit['title'] if hit else '',
                         'cited by': hit['cites'] if hit else '', 'match': how if hit else 'not found',
                         'badge': term})
    for r in scholar_rows:
        if _key(r['title']) not in used:
            rows.append({'paper': '', 'category': 'only in Google Scholar', 'CCV title': '',
                         'Scholar title': r['title'], 'cited by': r['cites'],
                         'match': 'no CCV paper', 'badge': ''})
    s['_citation_source'] = source_note
    return s, rows


TRAINEE_COLUMNS = list(_row('', '', '', '', '', ''))


def enrich(sections, corrections=None, scholar=None, saved=''):
    """Both steps, as the command line and the web page run them. scholar: path of the saved
    Scholar page (or None); saved: the date it was saved, for the badge key.
    Returns (sections, trainee report rows, Scholar report rows or None, summary lines)."""
    data, trainees = mark_trainees(sections, corrections)
    lines = [f"Trainee co-authors: {sum(r['status'] == 'marked' for r in trainees)} marked, "
             f"{sum(r['status'] == 'needs review' for r in trainees)} to review (not marked)"]
    cites = None
    if scholar:
        note = 'citation counts from Google Scholar' + (f', saved {saved}' if saved else '')
        data, cites = add_scholar_citations(data, read_scholar(scholar), note)
        found = sum(r['match'].startswith(('same', 'similar', 'shortened')) for r in cites)
        ccv = sum(r['category'] != 'only in Google Scholar' for r in cites)
        lines.append(f'Google Scholar: {found} of {ccv} CCV papers found, '
                     f'{sum(bool(r["badge"]) for r in cites)} badges')
    else:
        lines.append('No Google Scholar page given: citation badges come only from terms '
                     'typed in the CCV.')
    return data, trainees, cites, lines


def write_report(rows, path, columns=None):
    """CSV report (opens in Excel); written with its header even when there are no rows."""
    with open(path, 'w', newline='', encoding='utf-8-sig') as f:     # BOM: Excel reads UTF-8
        w = csv.DictWriter(f, fieldnames=columns or list(rows[0]))
        w.writeheader()
        w.writerows(rows)
