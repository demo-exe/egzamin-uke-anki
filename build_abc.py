#!/usr/bin/env python3
"""Build "Egzamin UKE kat.1" Anki decks from bank_w3.json + media/ (no other inputs).
Usage: build_abc.py full|exam OUTPUT.apkg
  full = bank questions + alphabet extras (ICAO, PL); exam = bank questions only.
bank_w3.json: {"pytania": {"IV.26": {q, a:[3], odp:index, nota, guid, tags, img?}},
               "alfabet_icao": {"A": {word, guid}},
               "alfabet_pl": {"A": {word, guid, wariant?}}}
Guids are stable so re-imports update existing cards in place."""
import json, sqlite3, sys, zipfile, html, os, time

MODEL_ID = 1607392320111
DECK_BASE = 'Egzamin UKE kat.1'
CRT = 1411124400            # collection epoch; keep stable across builds
NOTE_BASE = 1785419474635   # deterministic note/card ids (Anki matches by guid)

# study order: easiest first, technika last; numbering assigned per mode
ORDER = ['pojecia', 'icao', 'pl', 'II', 'III', 'IV', 'I']
DECKS = {
    'pojecia': (2059402007, 'Pojęcia i skróty'),
    'icao': (2059402005, 'Alfabet fonetyczny (ICAO)'),
    'pl':   (2059402006, 'Alfabet fonetyczny (PL)'),
    'II':   (2059402002, 'BHP'),
    'III':  (2059402003, 'Procedury operatorskie'),
    'IV':   (2059402004, 'Przepisy'),
    'I':    (2059402001, 'Technika'),
}

QFMT = '''{{Front}}
{{#Opcje}}
<div id="opts-data" style="display:none">{{Opcje}}</div>
<ol id="opts" class="opts" type="A"></ol>
<script>
(function(){
  var el = document.getElementById('opts-data');
  if (!el) return;
  var opts = el.textContent.split('|');
  var s = opts.join('|') + new Date().toDateString();
  var seed = 2166136261;
  for (var i = 0; i < s.length; i++) { seed ^= s.charCodeAt(i); seed = Math.imul(seed, 16777619); }
  seed = seed >>> 0;
  function rnd() {
    seed = Math.imul(seed ^ (seed >>> 15), seed | 1);
    seed ^= seed + Math.imul(seed ^ (seed >>> 7), seed | 61);
    return ((seed ^ (seed >>> 14)) >>> 0) / 4294967296;
  }
  for (var i = opts.length - 1; i > 0; i--) {
    var j = Math.floor(rnd() * (i + 1));
    var t = opts[i]; opts[i] = opts[j]; opts[j] = t;
  }
  var ol = document.getElementById('opts');
  ol.innerHTML = '';
  for (var i = 0; i < opts.length; i++) {
    var li = document.createElement('li');
    li.textContent = opts[i];
    ol.appendChild(li);
  }
})();
</script>
{{/Opcje}}'''

AFMT = '''{{FrontSide}}<hr id=answer>{{^Opcje}}{{Back}}{{/Opcje}}{{#Nota}}<div class=nota>{{Nota}}</div>{{/Nota}}<div class=src>{{Zrodlo}}</div>
{{#Opcje}}
<div id="answer-data" style="display:none">{{Back}}</div>
<script>
(function(){
  function norm(s) { return s.replace(/\\s+/g, ' ').trim().replace(/\\.$/, '').toLowerCase(); }
  var ans = norm(document.getElementById('answer-data').textContent);
  var lis = document.querySelectorAll('#opts li');
  for (var i = 0; i < lis.length; i++)
    if (norm(lis[i].textContent) === ans) lis[i].className = 'correct';
})();
</script>
{{/Opcje}}'''

CSS = '''.card { font-family: sans-serif; font-size: 20px; text-align: left;
color: black; background-color: white; padding: 12px; }
img { max-width: 100%; }
.nota { font-size: 15px; color: #555; margin-top: 0.8em; border-left: 3px solid #ccc; padding-left: 8px; }
.src { font-size: 12px; color: #888; margin-top: 1em; }
.opts { margin: 0.8em 0 0 0; padding-left: 2em; }
.opts li { margin: 0.35em 0; }
.opts li.correct { color: #1a7d1a; font-weight: bold; }
'''

SCHEMA = '''
CREATE TABLE col (id integer primary key, crt integer not null, mod integer not null,
 scm integer not null, ver integer not null, dty integer not null, usn integer not null,
 ls integer not null, conf text not null, models text not null, decks text not null,
 dconf text not null, tags text not null);
CREATE TABLE notes (id integer primary key, guid text not null, mid integer not null,
 mod integer not null, usn integer not null, tags text not null, flds text not null,
 sfld text not null, csum integer not null, flags integer not null, data text not null);
CREATE TABLE cards (id integer primary key, nid integer not null, did integer not null,
 ord integer not null, mod integer not null, usn integer not null, type integer not null,
 queue integer not null, due integer not null, ivl integer not null, factor integer not null,
 reps integer not null, lapses integer not null, left integer not null, odue integer not null,
 odid integer not null, flags integer not null, data text not null);
CREATE TABLE revlog (id integer primary key, cid integer not null, usn integer not null,
 ease integer not null, ivl integer not null, lastIvl integer not null, factor integer not null,
 time integer not null, type integer not null);
CREATE TABLE graves (usn integer not null, oid integer not null, type integer not null);
CREATE INDEX ix_notes_usn on notes (usn);
CREATE INDEX ix_cards_usn on cards (usn);
CREATE INDEX ix_revlog_usn on revlog (usn);
CREATE INDEX ix_cards_nid on cards (nid);
CREATE INDEX ix_cards_sched on cards (did, queue, due);
CREATE INDEX ix_revlog_cid on revlog (cid);
CREATE INDEX ix_notes_csum on notes (csum);
'''

DCONF = {'1': {'autoplay': True, 'id': 1, 'maxTaken': 60, 'mod': 0, 'name': 'Default',
               'replayq': True, 'timer': 0, 'usn': 0,
               'lapse': {'delays': [10], 'leechAction': 0, 'leechFails': 8, 'minInt': 1, 'mult': 0},
               'new': {'bury': True, 'delays': [1, 10], 'initialFactor': 2500, 'ints': [1, 4, 7],
                       'order': 1, 'perDay': 20, 'separate': True},
               'rev': {'bury': True, 'ease4': 1.3, 'fuzz': 0.05, 'ivlFct': 1, 'maxIvl': 36500,
                       'minSpace': 1, 'perDay': 100}}}

CONF = {'activeDecks': [1], 'addToCur': True, 'collapseTime': 1200, 'curDeck': 1,
        'curModel': str(MODEL_ID), 'dueCounts': True, 'estTimes': True, 'newBury': True,
        'newSpread': 0, 'nextPos': 1, 'sortBackwards': False, 'sortType': 'noteFld', 'timeLim': 0}


def deck_entry(did, name, now):
    return {'id': did, 'name': name, 'conf': 1, 'mod': now, 'usn': -1, 'desc': '',
            'dyn': 0, 'collapsed': False, 'extendNew': 10, 'extendRev': 50,
            'newToday': [0, 0], 'revToday': [0, 0], 'lrnToday': [0, 0], 'timeToday': [0, 0]}


def model_json(now):
    fld = {'font': 'Arial', 'media': [], 'rtl': False, 'size': 20, 'sticky': False}
    return {'id': MODEL_ID, 'name': 'Egzamin UKE pytanie', 'type': 0, 'mod': now, 'usn': -1,
            'sortf': 0, 'did': DECKS['I'][0], 'css': CSS, 'tags': [], 'vers': [],
            'latexsvg': False, 'req': [[0, 'all', [0]]],
            'latexPre': '\\documentclass[12pt]{article}\n\\special{papersize=3in,5in}\n'
                        '\\usepackage[utf8]{inputenc}\n\\usepackage{amssymb,amsmath}\n'
                        '\\pagestyle{empty}\n\\setlength{\\parindent}{0in}\n\\begin{document}\n',
            'latexPost': '\\end{document}',
            'flds': [dict(fld, name=n, ord=i) for i, n in
                     enumerate(['Front', 'Back', 'Nota', 'Zrodlo', 'Opcje'])],
            'tmpls': [{'name': 'Card 1', 'ord': 0, 'qfmt': QFMT, 'afmt': AFMT,
                       'bqfmt': '', 'bafmt': '', 'bfont': '', 'bsize': 0, 'did': None}]}


def esc(s):
    return html.escape(s, quote=False)


def main(mode, out):
    assert mode in ('full', 'exam'), mode
    bank = json.load(open('bank_w3.json'))
    now = int(time.time())

    dbpath = 'collection.anki2.tmp'
    if os.path.exists(dbpath):
        os.remove(dbpath)
    db = sqlite3.connect(dbpath)
    db.executescript(SCHEMA)

    use = ORDER if mode == 'full' else [k for k in ORDER if k in ('I', 'II', 'III', 'IV')]
    decks = {'1': deck_entry(1, 'Default', now)}
    for i, key in enumerate(use, 1):
        did, sub = DECKS[key]
        decks[str(did)] = deck_entry(did, f'{DECK_BASE}::{i}-{sub}', now)
    db.execute('insert into col values (1,?,?,?,11,0,0,0,?,?,?,?,?)',
               (CRT, now * 1000, now * 1000, json.dumps(CONF),
                json.dumps({str(MODEL_ID): model_json(now)}),
                json.dumps(decks), json.dumps(DCONF), '{}'))

    def rows(key):
        if key == 'pojecia':
            for e in bank['pojecia']:
                front = esc(e['front'])
                if 'img' in e:
                    front += f'<br><img src="{e["img"]}">'
                yield (e['guid'], front, esc(e['back']).replace('\n', '<br>'),
                       esc(e['nota']), 'pojęcia', '', ' pojecia ')
        elif key == 'icao':
            for letter, e in sorted(bank['alfabet_icao'].items()):
                yield (e['guid'], f'Literowanie (ICAO): <b>{letter}</b>', esc(e['word']),
                       '', 'alfabet ICAO', '', ' literowanie ')
        elif key == 'pl':
            for letter, e in sorted(bank['alfabet_pl'].items()):
                nota = f'spotykany wariant: {e["wariant"]}' if 'wariant' in e else ''
                yield (e['guid'], f'Literowanie (PL): <b>{letter}</b>', esc(e['word']),
                       nota, 'literowanie polskie (zwyczajowe)', '', ' literowanie ')
        else:
            items = [(src, e) for src, e in bank['pytania'].items()
                     if src.split('.')[0] == key]
            for src, e in sorted(items, key=lambda x: int(x[0].split('.')[1])):
                front = esc(e['q'])
                if 'img' in e:
                    front += f'<br><img src="{e["img"]}">'
                yield (e['guid'], front, esc(e['a'][e['odp']]), esc(e['nota']), src,
                       '|'.join(esc(x) for x in e['a']), f' {e["tags"]} ')

    seq = 0
    for key in use:
        did = DECKS[key][0]
        for due, (guid, front, back, nota, src, opcje, tags) in enumerate(rows(key)):
            nid, cid = NOTE_BASE + 2 * seq, NOTE_BASE + 2 * seq + 1
            seq += 1
            flds = '\x1f'.join([front, back, nota, src, opcje])
            db.execute('insert into notes values (?,?,?,?,-1,?,?,?,0,0,?)',
                       (nid, guid, MODEL_ID, now, tags, flds, front, ''))
            db.execute('insert into cards values (?,?,?,0,?,-1,0,0,?,0,0,0,0,0,0,0,0,?)',
                       (cid, nid, did, now, due, ''))
    cnt = seq
    db.commit()
    db.close()

    media = sorted(os.listdir('media'))
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(dbpath, 'collection.anki2')
        z.writestr('media', json.dumps({str(i): name for i, name in enumerate(media)}))
        for i, name in enumerate(media):
            z.write(f'media/{name}', str(i))
    os.remove(dbpath)
    print(f'{out}: {cnt} notes ({mode})')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
