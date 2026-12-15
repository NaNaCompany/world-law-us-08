"""Validate public pages and optionally stream/reproject the exact complete official ZIP."""
from pathlib import Path,PurePosixPath
from collections import Counter
from html.parser import HTMLParser
from html import escape
from urllib.parse import urljoin,urlsplit,unquote
import hashlib,json,re,sys,zipfile,xml.etree.ElementTree as ET
import source_projection_us_title43 as p
from legacy_scope_replay_v43 import run_previous_public_assertions
R=Path(__file__).resolve().parents[1]
def load(n):return json.loads((R/n).read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
r=load('content/release.json');c=load(r['newCatalogPath']);docs=c['documents'];BASE=r['baseURL'];REL=r['sourceReleasePath'];m=load('site-manifest.json');assert BASE=='https://nanalab.kr/world-law-us-08/' and len(docs)==1172
allregistry=load('content/documents.json');allDocs=allregistry['documents'];oldcatalog=load(r['catalogParts'][0]);assert len(oldcatalog['documents'])==2973 and len(docs)==1172 and allDocs==oldcatalog['documents']+docs and len(allDocs)==4145
assert len({x['id'] for x in allDocs})==len({x['sourceIdentifier'] for x in allDocs})==len({x['retainedStatutoryBodySha256'] for x in allDocs})==4145
protectedraw=(R/r['protectedManifestPath']).read_bytes();assert sha(protectedraw)==r['protectedManifestSha256'];protected=json.loads(protectedraw)['files'];assert len(protected)==5964
for name,proof in protected.items():assert sha((R/name).read_bytes())==proof['sha256'] and (R/name).stat().st_size==proof['bytes'],name
assert sha((R/r['newCatalogPath']).read_bytes())==r['newCatalogSha256']
for n in ['content/documents.json','additions-catalog.json','document-manifest.json']:assert (R/n).read_bytes()==(R/'content/documents.json').read_bytes()
for n,h in r['sourceTemplateHashes'].items():assert sha((R/n).read_bytes())==h
assert sha((R/'scripts/source_projection_us_title43.py').read_bytes())==r['newRendererSha256'] and sha((R/'scripts/source_projection_us_title43-pins.json').read_bytes())==r['newPinsSha256']
assert sha((R/(REL+'source-review.json')).read_bytes())==r['sourceReviewSha256']
review=load(REL+'source-review.json');assert review['passed'] and review['privateSourcesProjected']==1172 and review['negativeCasesRejected']==11720 and review['normativeMedia']==0 and not review['rawArchiveCopied'] and not review['expandedXMLCopied']
assert len({d['id'] for d in docs})==len({d['sourceIdentifier'] for d in docs})==len({d['retainedStatutoryBodySha256'] for d in docs})==1172
assert sum(d['retainedStatutoryBodyNonWhitespaceCharacters'] for d in docs)==1778096 and sum(d['projection']['retainedLeaves'] for d in docs)==40440 and sum(len(d['omissions']) for d in docs)==2208
assert sum(bool(d['officialIndexAddressAlias']) for d in docs)==108
class Page(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.links=[];self.canons=[];self.robots=[];self.refresh=[]
 def handle_starttag(self,t,a):
  a=dict(a)
  if t in ['a','link','script','img','iframe']:
   u=a.get('href') or a.get('src')
   if u:self.links.append(u)
  if t=='link' and a.get('rel')=='canonical':self.canons.append(a.get('href'))
  if t=='meta' and a.get('name','').lower()=='robots':self.robots.append(a.get('content',''))
  if t=='meta' and a.get('http-equiv','').lower()=='refresh':self.refresh.append(a.get('content'))
def canonical(n):return BASE+('' if n=='index.html' else n[:-10] if n.endswith('/index.html') else n)
assert {f.relative_to(R).as_posix() for f in R.rglob('*.html')}==set(m['pages']) and len(m['pages'])==4161
links=0;parsed={}
for n,h in m['pages'].items():
 raw=(R/n).read_bytes();assert sha(raw)==h;ntext=raw.decode();page=Page();page.feed(ntext);page.close();parsed[n]=page
 assert page.canons==[canonical(n)] and not page.refresh and not any('noindex' in s.lower() for s in page.robots),n
 for token in ['G-2ZYSF0173P','GTM-NV2WWQXB','9f3423bb0d034d91bbe1a12afeff2429','ca-pub-9767176956440077','https://nanalab.kr/src_cdn/banner/astra.js','https://nanalab.kr/apps/']:assert token in ntext,(n,token)
 assert re.search(r'<noscript\b[^>]*>\s*<iframe',ntext) and 'googletagmanager.com/ns.html?id=GTM-NV2WWQXB' in ntext,n
 assert ntext.index('data-nana-local-guard')<ntext.index('src="') and "location.protocol==='file:'" in ntext,n
 assert '__TITLE__' not in ntext and '__CANONICAL__' not in ntext and '__LANG__' not in ntext
 for u in page.links:
  absolute=urljoin(canonical(n),u)
  if absolute.startswith(BASE):
   relative=unquote(urlsplit(absolute).path[len(urlsplit(BASE).path):]);relative=relative+'index.html' if not relative or relative.endswith('/') else relative
   assert (R/relative).is_file(),(n,u,relative);links+=1
for d in docs:
 assert d['country']=='US' and d['repository']=='world-law-us-08' and d['kind']=='statutory-code-section' and d['codeTitle']==43
 assert d['sourceIdentifier']=='/us/usc/t43/s'+d['sectionNumber'] and d['canonicalUrl']==BASE+d['localPath'] and d['documentLanguage']=='en' and d['machineTranslation'] is False
 assert d['sourceSha256']==r['sourceXMLSha256'] and d['archiveSha256']==r['sourceArchiveSha256'] and d['sourceReleaseIdentifier']=='Online@119-154'
 assert not d['positiveLawTitleMetadataObserved'] and not d['titleEnactedAsWholeAsserted'] and not d['sourceTitleCodificationReview']['titleEnactedAsWholeAsserted'] and d['sourceTitleCodificationReview']['nonPositiveCompilation']
 assert d['effectiveDate'] is None and d['originalExecutionDate'] is None and not d['currentLegalForceCertified'] and not d['authoritativePromulgatedOriginal']
 assert d['sourceReuseReview']['policy']=='US-government-legislative-text-17USC105' and d['sourceReuseReview']['retainedBodyOnlyApproved'] and not d['sourceReuseReview']['privateWorksOrRawArchiveLicensed']
 media=[o for o in d['omissions'] if o['reason'] in ['table','figure','formula']]
 if d['sourceIdentifier'] in ['/us/usc/t43/s619a','/us/usc/t43/s1613']:
  expected=4 if d['sourceIdentifier'].endswith('/s619a') else 1
  assert d['officialSourceExcerpt'] and d['sourceExcerptMediaReasons']==['table'] and len(media)==expected and all(o['reason']=='table' for o in media) and d['sourceExcerptReason'] and 'Partial text-only reproduction' in d['versionLabel']
 else:assert not d['officialSourceExcerpt'] and d['sourceExcerptMediaReasons']==[] and not media
 assert d['sameWordingDifferentContext'] is None and d['crossExistingSameWordingDifferentContext'] is None and d['sourceCredit'] and not d['ownSourceCreditAbsent'] and not d['originalSourceCreditInventedOrRestored']
 body=load('content/bodies/'+d['id']+'.json')['html'];page=(R/d['localPath']).read_text(encoding='utf-8');assert sha(body)==d['structuredRendering']['htmlSha256'] and page.count(body)==1
 for token in ['<h1>'+escape(d['title'])+'</h1>',escape(d['sourceCredit']),escape(d['sourceIdentifier']),escape(d['sourcePage']),escape(d['versionLabel'])]:assert token in page,d['id']
 assert d['structuredRendering']['sourceTreeSha256'] in p.APPROVED_TREES and p.APPROVED_TREES[d['structuredRendering']['sourceTreeSha256']]['officialURL']==d['sourcePage']
 if d['officialIndexAddressAlias']:
  alias=d['officialIndexAddressAlias'];assert alias['originalSourceIdentifier']==d['sourceIdentifier'] and alias['originalPrintedNumber']==d['sectionNumber'] and alias['officialURL']==d['sourcePage']
 for path in [REL+x+'index.html' for x in ['','en/','zh/','es/']]:assert parsed[path].links.count(d['canonicalUrl'])==1,(path,d['id'])
urls=[n.text for n in ET.parse(R/'sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')];assert len(urls)==len(set(urls))==4161 and set(urls)=={canonical(n) for n in m['pages']}
fixed=[n.text for n in ET.parse(R/REL/'sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')];expected={d['canonicalUrl'] for d in docs}|{BASE+REL+x for x in ['','en/','zh/','es/','license/']};assert len(fixed)==len(set(fixed))==1177 and set(fixed)==expected
assert 'User-agent: *\nAllow: /' in (R/'robots.txt').read_text() and BASE+'sitemap.xml' in (R/'robots.txt').read_text()
for n in ['publication.json','publisher-status.json','collection-scope.json']:
 pub=load(n);assert pub['counts']==m['counts'] and pub['counts']['sourceSnapshotRecords']==4145 and pub['counts']['sourceExcerptDocuments']==2 and pub['counts']['tableExcerptDocuments']==2 and pub['counts']['normativeTablesOmittedAtSourcePositions']==5 and pub['counts']['localHtmlPages']==4161 and not pub['humanLegalReview'] and not pub['currentLegalForceCertified']
assert len(sys.argv) in [1,3], 'Supply both the unchanged official Title42 ZIP and Title43 ZIP,or neither for public-structure-only validation'
previous=run_previous_public_assertions(R,r,Path(sys.argv[1]) if len(sys.argv)==3 else None);assert previous['passed'] and previous['originalGuardUnmodified']
rawprojected=retained=omitted=negative=0
if len(sys.argv)==3:
 archivepath=Path(sys.argv[2]);assert sha(archivepath.read_bytes())==r['sourceArchiveSha256'];wanted={d['sourceXPath']:d for d in docs};seen=set();stack=[]
 class CheckedStream:
  def __init__(self,s):self.s=s;self.h=hashlib.sha256();self.size=0;self.tail=b''
  def read(self,n=-1):
   b=self.s.read(n);self.h.update(b);self.size+=len(b);v=self.tail+b;assert b'<!ENTITY' not in v and b'<!DOCTYPE' not in v;self.tail=v[-16:];assert self.size<=r['sourceXMLBytes'];return b
 with zipfile.ZipFile(archivepath) as archive:
  for member in archive.infolist():
   n=PurePosixPath(member.filename);assert not n.is_absolute() and '..' not in n.parts and '\\' not in member.filename and not(member.flag_bits&1)
  assert archive.getinfo(r['sourceXMLMember']).file_size==r['sourceXMLBytes']
  with archive.open(r['sourceXMLMember']) as file:
   checked=CheckedStream(file)
   for event,n in ET.iterparse(checked,events=('start','end')):
    tag=p.local(n.tag)
    if event=='start':
     if stack:stack[-1]['counts'][tag]+=1;path=stack[-1]['path']+'/'+tag+'['+str(stack[-1]['counts'][tag])+']'
     else:path='/uscDoc[1]';assert n.get('identifier')=='/us/usc/t43'
     stack.append({'node':n,'tag':tag,'path':path,'counts':Counter()});continue
    frame=stack[-1];ancestors=[x['tag'] for x in stack[:-1]]
    if tag=='section' and frame['path'] in wanted:
     d=wanted[frame['path']];assert not any(x in ['note','notes'] for x in ancestors) and n.get('identifier')==d['sourceIdentifier'] and n.get('id')==d['sourceNodeID'] and not n.get('status')
     assert sha(ET.tostring(n,encoding='utf-8'))==d['sourceSectionXMLSha256']
     tree=p.xml_tree(n);html,text,structure,omissions=p.render(tree,d['sourcePage']);assert html==load('content/bodies/'+d['id']+'.json')['html'] and structure==d['structuredRendering'] and omissions==d['omissions'];proof=p.verify_projection(tree,html);assert proof==d['projection']
     body=p.normative_body(n);assert sha(body)==d['retainedStatutoryBodySha256'] and len(''.join(body.split()))==d['retainedStatutoryBodyNonWhitespaceCharacters'];assert ''.join(n.find('{'+p.NAMESPACE+'}sourceCredit').itertext())==d['sourceCredit']
     rawprojected+=1;retained+=proof['retainedLeaves'];omitted+=proof['omittedSubtrees'];seen.add(frame['path'])
     if negative<16:
      public=(R/d['localPath']).read_text(encoding='utf-8');assert html in public;bad,count=re.subn(r'(<span data-ul="\d+">)',r'\1CORRUPTED_PUBLIC_BODY',html,count=1);assert count==1
      try:p.verify_projection(tree,bad)
      except AssertionError:negative+=1
      else:raise AssertionError('Actual public-body corruption accepted')
    if 'section' not in ancestors:
     if len(stack)>1:stack[-2]['node'].remove(n)
     n.clear()
    stack.pop()
   assert checked.read(1)==b'' and not stack and checked.h.hexdigest()==r['sourceXMLSha256'] and checked.size==r['sourceXMLBytes']
 assert seen==set(wanted) and rawprojected==1172 and retained==40440 and omitted==2208 and negative==16
files=[x for x in R.rglob('*') if x.is_file() and '.git' not in x.parts];sizes=[x.stat().st_size for x in files];assert sum(sizes)<700000000 and max(sizes)<95000000 and not list(R.rglob('*.zip'))
print(json.dumps({'passed':True,'htmlPages':4161,'localLinks':links,'sourceSnapshots':4145,'newSourceSnapshots':1172,'bodyCharacters':8714083,'newBodyCharacters':1778096,'rawOfficialSourcesReprojected':rawprojected+previous['rawOfficialSourcesReprojected'],'newRawOfficialSourcesReprojected':rawprojected,'retainedLeaves':retained+previous['retainedLeaves'],'omissions':omitted+previous['omissions'],'actualPublicBodyCorruptionsRejected':negative+previous['actualPublicBodyCorruptionsRejected'],'previousStrictReplay':previous,'oldImmutableFilesProtected':5964,'oldImmutableHTMLProtected':2979,'explicitPartialTextSources':2,'normativeTableOmissions':5,'allPublisherIntegrationsAndNoscriptAndLocalGuardChecked':True,'previousSourceRepositoriesModified':False,'capacity':{'files':len(files),'candidateBytes':sum(sizes),'largestFileBytes':max(sizes)}}),flush=True)
