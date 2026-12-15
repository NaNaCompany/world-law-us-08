"""Exact USLM section projection. Source notes/media/layout objects are explicit omissions."""
from collections import Counter
from html import escape as html_escape
from html.parser import HTMLParser
import hashlib, json
VERSION = 'uslm-section-text-v42-title42-batch4'
from pathlib import Path
_pin_bytes = Path(__file__).with_name('source_projection_us_title42_batch4-pins.json').read_bytes()
assert hashlib.sha256(_pin_bytes).hexdigest() == '03c936f09409acd59b928cac0b435e11996ed356755388c350a0e73a3237393c'
_pins = json.loads(_pin_bytes)
assert _pins['sourceXMLSha256'] == '428aa794042c8858cf411345128a51176dc932586fd80f49b66ba53325fb5e53'
assert len(_pins['records']) == 2973
APPROVED_TREES = {r['sourceTreeSha256']: r for r in _pins['records']}
assert len(APPROVED_TREES) == 2973
APPROVED_OMITTED_QUALIFIED_TAGS = set(_pins['approvedOmittedQualifiedTags'])
NAMESPACE = 'http://xml.house.gov/schemas/uslm/1.0'
EXCLUDE = {'note': 'editorial-or-separately-classifiable-note', 'notes': 'editorial-or-separately-classifiable-notes', 'sourceCredit': 'factual-source-credit-outside-statutory-body', 'toc': 'editorial-navigation', 'table': 'table', 'figure': 'figure', 'img': 'figure', 'math': 'formula', 'formula': 'formula', 'svg': 'figure', 'object': 'external-object', 'file': 'external-file'}
INLINE = {'num': 'span', 'heading': 'span', 'ref': 'span', 'date': 'span', 'i': 'span', 'b': 'span', 'inline': 'span', 'sup': 'sup', 'sub': 'sub'}
ALLOWED = {'section', 'num', 'heading', 'content', 'p', 'subsection', 'paragraph', 'subparagraph', 'clause', 'subclause', 'chapeau', 'continuation', 'ref', 'date', 'i', 'b', 'inline', 'sup', 'sub', 'item', 'subitem', 'proviso', 'level', 'subsubitem'}

def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode('utf-8')).hexdigest()

def js(d):
    return json.dumps(d, ensure_ascii=False, separators=(',', ':'))

def escape(s, quote=True):
    return html_escape(s, quote=quote).replace('\r', '&#13;').replace('\n', '&#10;').replace('\t', '&#9;')

def local(tag):
    return tag.rsplit('}', 1)[-1]

def xml_tree(n):
    children = []
    if n.text is not None:
        children.append(n.text)
    for c in n:
        children.append(xml_tree(c))
        if c.tail is not None:
            children.append(c.tail)
    return {'tag': n.tag, 'attr': dict(n.attrib), 'children': children}

def normative_body(section):

    def retain(n):
        if local(n.tag) in EXCLUDE:
            return ''
        value = n.text or ''
        for c in n:
            value += retain(c) + (c.tail or '')
        return value
    return ''.join((retain(c) for c in section if local(c.tag) not in ['num', 'heading']))

def render(source, official):
    key = sha(js(source))
    assert key in APPROVED_TREES and official == APPROVED_TREES[key]['officialURL'], 'Unreviewed Title42Batch4 source tree or official binding'
    nodes = []
    leaves = []
    positions = {}
    leaf_positions = {}
    tagcounts = Counter()

    def enumerate_source(n, path, blocked=False):
        if isinstance(n, str):
            leaf_positions[path] = len(leaves)
            leaves.append(n)
            return
        assert set(n) == {'tag', 'attr', 'children'}
        if not n['tag'].startswith('{' + NAMESPACE + '}'):
            assert (blocked or local(n['tag']) in EXCLUDE) and n['tag'] in APPROVED_OMITTED_QUALIFIED_TAGS, 'Unreviewed retained foreign namespace'
        positions[path] = len(nodes)
        nodes.append(n)
        tagcounts[local(n['tag'])] += 1
        for i, c in enumerate(n['children']):
            enumerate_source(c, path + '/children/' + str(i), blocked or local(n['tag']) in EXCLUDE)
    enumerate_source(source, '/section')
    retained = []
    omissions = []

    def make(n, path):
        if isinstance(n, str):
            index = leaf_positions[path]
            retained.append(index)
            return '<span data-ul="' + str(index) + '">' + escape(n) + '</span>'
        index = positions[path]
        tag = local(n['tag'])
        if tag in EXCLUDE:
            row = {'sourcePosition': path, 'sourceNode': index, 'tag': tag, 'reason': EXCLUDE[tag], 'subtreeSha256': sha(js(n)), 'officialURL': official, 'notice': 'Portal omission. This notice is not statutory wording.'}
            omissions.append(row)
            return '<aside class="us-omission" data-uo="' + str(index) + '"><strong>Omitted: ' + escape(EXCLUDE[tag]) + '</strong><p>This source subtree is omitted from this text-only reproduction. This notice is not statutory wording.</p><a href="' + escape(official) + '">Official source</a></aside>'
        assert tag in ALLOWED, ('Unreviewed retained USLM element', tag, path)
        htmltag = INLINE.get(tag, 'div')
        content = ''.join((make(c, path + '/children/' + str(i)) for i, c in enumerate(n['children'])))
        return '<' + htmltag + ' data-un="' + tag + ':' + str(index) + '" data-ut="' + escape(n['tag']) + '" data-ua="' + escape(js(n['attr'])) + '">' + content + '</' + htmltag + '>'
    html = '<div class="us-structured-source" data-us-renderer="' + VERSION + '">' + make(source, '/section') + '</div>'
    text = ''.join((leaves[i] for i in retained))
    structure = {'renderer': VERSION, 'htmlSha256': sha(html), 'textSha256': sha(text), 'sourceTreeSha256': sha(js(source)), 'sourceLeafSequenceSha256': sha(js(leaves)), 'retainedLeafSequenceSha256': sha(js([leaves[i] for i in retained])), 'sourceNodes': len(nodes), 'sourceLeaves': len(leaves), 'retainedLeaves': len(retained), 'retainedCharacters': len(text), 'sourceTagCounts': dict(tagcounts), 'omittedSubtrees': len(omissions)}
    return (html, text, structure, omissions)

class Projection(HTMLParser):

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.nodes = []
        self.leaves = []
        self.omissions = []
        self.capture = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        parent = next((n for _, n in reversed(self.stack) if n is not None), None)
        node = a.get('data-un')
        if node:
            self.nodes.append((node, parent, a['data-ut'], json.loads(a['data-ua'])))
        if 'data-uo' in a:
            self.omissions.append(int(a['data-uo']))
        if 'data-ul' in a:
            assert self.capture is None
            self.capture = [int(a['data-ul']), parent, '']
        assert tag not in ['script', 'img', 'svg', 'table', 'math', 'iframe', 'object', 'embed']
        self.stack.append((tag, node))

    def handle_data(self, data):
        if self.capture is not None:
            self.capture[2] += data

    def handle_endtag(self, tag):
        assert self.stack and self.stack[-1][0] == tag, ('Unbalanced source projection', tag)
        if self.capture is not None and tag == 'span' and (self.stack[-1][1] is None):
            self.leaves.append(tuple(self.capture))
            self.capture = None
        self.stack.pop()

def verify_projection(source, html):
    assert sha(js(source)) in APPROVED_TREES, 'Unreviewed Title42Batch4 source tree'
    expected_nodes = []
    expected_leaves = []
    expected_omissions = []
    ni = 0
    li = 0

    def walk(n, parent=None, blocked=False):
        nonlocal ni, li
        if isinstance(n, str):
            if not blocked:
                expected_leaves.append((li, parent, n))
            li += 1
            return
        index = ni
        ni += 1
        tag = local(n['tag'])
        identity = tag + ':' + str(index)
        omit = tag in EXCLUDE
        if not n['tag'].startswith('{' + NAMESPACE + '}'):
            assert (blocked or omit) and n['tag'] in APPROVED_OMITTED_QUALIFIED_TAGS
        if omit and (not blocked):
            expected_omissions.append(index)
        if not blocked and (not omit):
            assert tag in ALLOWED
            expected_nodes.append((identity, parent, n['tag'], n['attr']))
        for c in n['children']:
            walk(c, identity, blocked or omit)
    walk(source)
    p = Projection()
    p.feed(html)
    p.close()
    assert not p.stack and p.capture is None
    assert p.nodes == expected_nodes, 'Source node order/parents/namespaces/attributes differ'
    assert p.leaves == expected_leaves, 'Retained source text/order/parents differ'
    assert p.omissions == expected_omissions, 'Source-subtree omission partition differs'
    return {'sourceNodes': ni, 'sourceLeaves': li, 'retainedNodes': len(expected_nodes), 'retainedLeaves': len(expected_leaves), 'omittedSubtrees': len(expected_omissions)}
