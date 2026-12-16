"""Validate every public page,all prior immutable bytes,and three exact official archives."""
from pathlib import Path,PurePosixPath
from collections import Counter
from html.parser import HTMLParser
from html import escape
from urllib.parse import urljoin,urlsplit,unquote
import hashlib,json,re,sys,zipfile,xml.etree.ElementTree as ET,importlib.util
from legacy_scope_replay_v45 import run_previous_public_assertions
R=Path(__file__).resolve().parents[1]
def load(n):return json.loads((R/n).read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
r=load('content/release.json');BASE=r['baseURL'];m=load('site-manifest.json');assert BASE=='https://nanalab.kr/world-law-us-08/' and len(r['newSourceReleases'])==1
allreg=load('content/documents.json');allDocs=allreg['documents'];assert len(allDocs)==4718 and allDocs==sum((load(n)['documents'] for n in r['catalogParts']),[])
assert len({d['id'] for d in allDocs})==len({d['sourceIdentifier'] for d in allDocs})==4718 and len({d['retainedStatutoryBodySha256'] for d in allDocs})==4716
assert sum(d['retainedStatutoryBodyNonWhitespaceCharacters'] for d in allDocs)==9941879
for n in ['additions-catalog.json','document-manifest.json']:assert (R/n).read_bytes()==(R/'content/documents.json').read_bytes()
protectedraw=(R/r['protectedManifestPath']).read_bytes();assert sha(protectedraw)==r['protectedManifestSha256'];protected=json.loads(protectedraw)['files'];assert len(protected)==9075
for n,v in protected.items():assert sha((R/n).read_bytes())==v['sha256'] and (R/n).stat().st_size==v['bytes'],n
for n,h in r['sourceTemplateHashes'].items():assert sha((R/n).read_bytes())==h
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
assert {f.relative_to(R).as_posix() for f in R.rglob('*.html')}==set(m['pages']) and len(m['pages'])==4749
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
def verify_raw_release(rel,docs,p,archivepath):
 rawprojected=retained=omitted=negative=0
 bound=load(rel['sourceReleasePath']+'source-review.json')
 archivepath=archivepath;assert sha(archivepath.read_bytes())==rel['sourceArchiveSha256'];wanted={d['sourceXPath']:d for d in docs};seen=set();stack=[]
 class CheckedStream:
  def __init__(self,s):self.s=s;self.h=hashlib.sha256();self.size=0;self.tail=b''
  def read(self,n=-1):
   b=self.s.read(n);self.h.update(b);self.size+=len(b);v=self.tail+b;assert b'<!ENTITY' not in v and b'<!DOCTYPE' not in v;self.tail=v[-16:];assert self.size<=bound['sourceXMLBytes'];return b
 with zipfile.ZipFile(archivepath) as archive:
  for member in archive.infolist():
   n=PurePosixPath(member.filename);assert not n.is_absolute() and '..' not in n.parts and '\\' not in member.filename and not(member.flag_bits&1)
  assert archive.getinfo(rel['sourceXMLMember']).file_size==bound['sourceXMLBytes']
  with archive.open(rel['sourceXMLMember']) as file:
   checked=CheckedStream(file)
   for event,n in ET.iterparse(checked,events=('start','end')):
    tag=p.local(n.tag)
    if event=='start':
     if stack:stack[-1]['counts'][tag]+=1;path=stack[-1]['path']+'/'+tag+'['+str(stack[-1]['counts'][tag])+']'
     else:path='/uscDoc[1]';assert n.get('identifier')=='/us/usc/t'+str(rel['codeTitle'])
     stack.append({'node':n,'tag':tag,'path':path,'counts':Counter()});continue
    frame=stack[-1];ancestors=[x['tag'] for x in stack[:-1]]
    if tag=='section' and frame['path'] in wanted:
     d=wanted[frame['path']];assert not any(x in ['note','notes'] for x in ancestors) and n.get('identifier')==d['sourceIdentifier'] and n.get('id')==d['sourceNodeID'] and not n.get('status')
     assert sha(ET.tostring(n,encoding='utf-8'))==d['sourceSectionXMLSha256']
     tree=p.xml_tree(n);html,text,structure,omissions=p.render(tree,d['sourcePage']);assert html==load('content/bodies/'+d['id']+'.json')['html'] and structure==d['structuredRendering'] and omissions==d['omissions'];proof=p.verify_projection(tree,html);assert proof==d['projection']
     body=p.normative_body(n);assert sha(body)==d['retainedStatutoryBodySha256'] and len(''.join(body.split()))==d['retainedStatutoryBodyNonWhitespaceCharacters'];assert ''.join(n.find('{'+p.NAMESPACE+'}sourceCredit').itertext())==d['sourceCredit']
     rawprojected+=1;retained+=proof['retainedLeaves'];omitted+=proof['omittedSubtrees'];seen.add(frame['path'])
     if negative<min(16,len(docs)):
      public=(R/d['localPath']).read_text(encoding='utf-8');assert html in public;bad,count=re.subn(r'(<span data-ul="\d+">)',r'\1CORRUPTED_PUBLIC_BODY',html,count=1);assert count==1
      try:p.verify_projection(tree,bad)
      except AssertionError:negative+=1
      else:raise AssertionError('Actual public-body corruption accepted')
    if 'section' not in ancestors:
     if len(stack)>1:stack[-2]['node'].remove(n)
     n.clear()
    stack.pop()
   assert checked.read(1)==b'' and not stack and checked.h.hexdigest()==rel['sourceXMLSha256'] and checked.size==bound['sourceXMLBytes']
 assert seen==set(wanted) and rawprojected==rel['sourceSnapshots'] and retained==rel['retainedLeaves'] and omitted==rel['sourcePositionOmissions'] and negative==min(16,len(docs))
 return {'sources':rawprojected,'retainedLeaves':retained,'omissions':omitted,'actualPublicCorruptionsRejected':negative}


assert len(sys.argv) in [1,5], 'Supply unchanged Title42,Title43,Title44 andTitle45 ZIP archives,or none for structure-only validation'
previous=run_previous_public_assertions(R,r,[Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3])] if len(sys.argv)==5 else None);assert previous['passed'] and previous['originalGuardUnmodified']
rawResults=[];newDocs=[]
for rel in r['newSourceReleases']:
 REL=rel['sourceReleasePath'];cat=load(rel['catalogPath']);docs=cat['documents'];newDocs+=docs
 assert len(docs)==rel['sourceSnapshots'] and sha((R/rel['catalogPath']).read_bytes())==rel['catalogSha256'] and sha((R/(REL+'source-review.json')).read_bytes())==rel['sourceReviewSha256']
 assert sha((R/rel['rendererScript']).read_bytes())==rel['rendererSha256']
 pins=Path(rel['rendererScript']).name.removesuffix('.py')+'-pins.json';assert sha((R/'scripts'/pins).read_bytes())==rel['pinsSha256']
 spec=importlib.util.spec_from_file_location('pinned'+str(rel['codeTitle']),R/rel['rendererScript']);p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
 assert rel['positiveLawMetadata']==('yes' if rel['codeTitle']==44 else 'no')
 review=load(REL+'source-review.json');assert review['passed'] and review['privateSourcesProjected']==len(docs) and review['negativeCasesRejected']==len(docs)*10 and not review['rawArchiveCopied'] and not review['expandedXMLCopied']
 assert sum(d['retainedStatutoryBodyNonWhitespaceCharacters'] for d in docs)==rel['bodyNonWhitespaceCharacters'] and sum(d['projection']['retainedLeaves'] for d in docs)==rel['retainedLeaves'] and sum(len(d['omissions']) for d in docs)==rel['sourcePositionOmissions']
 for d in docs:
  positive=rel['codeTitle']==44
  assert d['country']=='US' and d['repository']=='world-law-us-08' and d['kind']=='statutory-code-section' and d['codeTitle']==rel['codeTitle']
  assert d['sourceIdentifier']=='/us/usc/t'+str(rel['codeTitle'])+'/s'+d['sectionNumber'] and d['canonicalUrl']==BASE+d['localPath'] and d['documentLanguage']=='en' and d['machineTranslation'] is False
  assert d['sourceSha256']==rel['sourceXMLSha256'] and d['archiveSha256']==rel['sourceArchiveSha256'] and d['sourceReleaseIdentifier']=='Online@119-154'
  assert d['positiveLawTitleMetadataObserved']==positive and d['titleEnactedAsWholeAsserted']==positive and d['sourceTitleCodificationReview']['nonPositiveCompilation']==(not positive) and d['sourceTitleCodificationReview']['positiveLawCodificationObserved']==positive
  assert d['effectiveDate'] is None and d['originalExecutionDate'] is None and not d['currentLegalForceCertified'] and not d['authoritativePromulgatedOriginal']
  assert d['sourceXMLCreatedMetadata']==rel['sourceXMLCreatedMetadata'] and d['sourceReuseReview']['retainedBodyOnlyApproved'] and not d['sourceReuseReview']['privateWorksOrRawArchiveLicensed'] and d['sourceCredit'] and not d['ownSourceCreditAbsent'] and not d['originalSourceCreditInventedOrRestored']
  media=[o for o in d['omissions'] if o['reason'] in ['table','figure','formula']]
  if d['sourceIdentifier'] in ['/us/usc/t45/s351','/us/usc/t45/s358']:
   expected=1 if d['sourceIdentifier'].endswith('/s351') else 4
   assert d['officialSourceExcerpt'] and d['sourceExcerptMediaReasons']==['table'] and len(media)==expected and all(o['reason']=='table' for o in media) and d['sourceExcerptReason'] and 'Partial text-only reproduction' in d['versionLabel']
  else:assert not d['officialSourceExcerpt'] and d['sourceExcerptMediaReasons']==[] and not media
  body=load('content/bodies/'+d['id']+'.json')['html'];html=(R/d['localPath']).read_text(encoding='utf-8');assert sha(body)==d['structuredRendering']['htmlSha256'] and html.count(body)==1
  for token in ['<h1>'+escape(d['title'])+'</h1>',escape(d['sourceCredit']),escape(d['sourceIdentifier']),escape(d['sourcePage']),escape(d['versionLabel'])]:assert token in html,d['id']
  assert d['structuredRendering']['sourceTreeSha256'] in p.APPROVED_TREES and p.APPROVED_TREES[d['structuredRendering']['sourceTreeSha256']]['officialURL']==d['sourcePage']
  assert bool(d['sourcePreexistingOmission'])==('data-source-owned-omission="true"' in html) and bool(d['crossExistingSameWordingDifferentContext'])==('data-same-wording-distinct-context="true"' in html)
  assert d['crossExistingSameWordingDifferentContext'] is None and not d['wordingPreviouslyPresentBeforeBatch']
  group=d['sameWordingDifferentContext'];assert bool(group)==('data-same-wording-source-context="true"' in html)
  assert d['globalNewWording']==d['globalNewWordingRepresentative']==(d['sourceIdentifier']==group['wordingRepresentativeSourceIdentifier'] if group else True)
  if group:
   pairs=[{'/us/usc/t45/s162','/us/usc/t45/s188'},{'/us/usc/t45/s918','/us/usc/t45/s1011'}];members={x['sourceIdentifier'] for x in group['members']};assert members in pairs and d['sourceIdentifier'] in members and group['wordingCountedOnce'] and group['retainedBodySHA256']==d['retainedStatutoryBodySha256']
   for x in group['members']:
    peer=next(v for v in docs if v['sourceIdentifier']==x['sourceIdentifier']);assert x['canonicalURL']==peer['canonicalUrl'] and x['ownSourceCredit']==peer['sourceCredit'] and x['sourceContext']==peer['sourceContext'] and peer['retainedStatutoryBodySha256']==d['retainedStatutoryBodySha256']
    if x['sourceIdentifier']!=d['sourceIdentifier']:assert parsed[d['localPath']].links.count(peer['canonicalUrl'])==1
  citationCases={'/us/usc/t45/s362':(91,452),'/us/usc/t45/s745':(97,35),'/us/usc/t45/s1321':(101,213),'/us/usc/t45/s231n':(107,90),'/us/usc/t45/s231a':(98,76),'/us/usc/t45/s231b':(97,35),'/us/usc/t45/s231c':(107,90)}
  maps=d['sourceBoundBodyCitationPresentationMappings']
  if d['sourceIdentifier'] in citationCases:
   assert len(maps)==1;v=maps[0];congress,number=citationCases[d['sourceIdentifier']];assert v['sourceSnapshotIdentityKey']==d['sourceSnapshotIdentityKey'] and v['sourceSubtreeXMLSha256']==d['sourceSectionXMLSha256'] and v['officialHTMLSHA256']==d['officialHTMLSha256'] and v['originalBodySHA256']==d['retainedStatutoryBodySha256'] and v['originalToken']=='Pub. L. '+str(congress)+'–'+str(number) and v['actualHTMLToken']=='Pub. L. '+str(congress)+'-'+str(number) and v['occurrences']==1 and not v['sourceOrRenderedBodyNormalizationAllowed']
  else:assert maps==[]
  if d['sourceIdentifier']=='/us/usc/t45/s1010':assert d['headingInlineReferenceReview']['exactReferenceAttributes']=={'href':'/us/usc/t42/s6362/b'} and d['headingInlineReferenceReview']['fullOwnHeadingAlreadyMatchesLiterally']
  else:assert d['headingInlineReferenceReview'] is None
  for path in [REL+x+'index.html' for x in ['','en/','zh/','es/']]:assert parsed[path].links.count(d['canonicalUrl'])==1,(path,d['id'])
 fixed=[n.text for n in ET.parse(R/REL/'sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')];expected={d['canonicalUrl'] for d in docs}|{BASE+REL+x for x in ['','en/','zh/','es/','license/']};assert len(fixed)==len(set(fixed))==len(docs)+5 and set(fixed)==expected
 for a in rel['navigationAliases']:
  assert a['relationship']=='cross-classified-same-legislative-provision' and a['sameUnderlyingActSectionAndBody'] and not a['newLegalWordingCounted'] and not a['newFullBodyPageRequired'] and a['sourceIdentifier'] not in {d['sourceIdentifier'] for d in allDocs}
  for path in [REL+x+'index.html' for x in ['','en/','zh/','es/']]:assert parsed[path].links.count(a['targetCanonicalURL'])==1 and parsed[path].links.count(a['sourcePage'])==1
 if len(sys.argv)==5:rawResults.append(verify_raw_release(rel,docs,p,Path(sys.argv[4])))
assert len(newDocs)==213 and len({d['retainedStatutoryBodySha256'] for d in newDocs})==211 and sum(d['globalNewWordingRepresentative'] for d in newDocs)==211 and sum(bool(d['sourcePreexistingOmission']) for d in newDocs)==4 and sum(bool(d['sameWordingDifferentContext']) for d in newDocs)==4 and sum(bool(d['officialSourceExcerpt']) for d in newDocs)==2 and sum(sum(o['reason']=='table' for o in d['omissions']) for d in newDocs)==5
urls=[n.text for n in ET.parse(R/'sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')];assert len(urls)==len(set(urls))==4749 and set(urls)=={canonical(n) for n in m['pages']}
assert 'User-agent: *\nAllow: /' in (R/'robots.txt').read_text() and BASE+'sitemap.xml' in (R/'robots.txt').read_text()
for n in ['publication.json','publisher-status.json','collection-scope.json']:
 pub=load(n);assert pub['counts']==m['counts'] and pub['counts']['sourceSnapshotRecords']==4718 and pub['counts']['localHtmlPages']==4749 and pub['counts']['sourceExcerptDocuments']==4 and pub['counts']['normativeTablesOmittedAtSourcePositions']==10 and len(pub['immutableReleaseDirectories'])==5 and not pub['humanLegalReview'] and not pub['currentLegalForceCertified']
files=[x for x in R.rglob('*') if x.is_file() and '.git' not in x.parts];sizes=[x.stat().st_size for x in files];assert sum(sizes)<700000000 and max(sizes)<95000000 and not list(R.rglob('*.zip'))
totals={key:sum(x[key] for x in rawResults) for key in ['sources','retainedLeaves','omissions','actualPublicCorruptionsRejected']}
if len(sys.argv)==5:assert totals=={'sources':213,'retainedLeaves':13792,'omissions':486,'actualPublicCorruptionsRejected':16}
print(json.dumps({'passed':True,'htmlPages':4749,'localLinks':links,'sourceSnapshots':4718,'newSourceSnapshots':213,'newUniqueWordings':211,'navigationAliases':0,'distinctRetainedBodyHashes':4716,'bodyCharacters':9941879,'rawOfficialSourcesReprojected':previous['rawOfficialSourcesReprojected']+totals['sources'],'retainedLeaves':previous['retainedLeaves']+totals['retainedLeaves'],'omissions':previous['omissions']+totals['omissions'],'actualPublicBodyCorruptionsRejected':previous['actualPublicBodyCorruptionsRejected']+totals['actualPublicCorruptionsRejected'],'previousStrictReplay':previous,'oldImmutableFilesProtected':9075,'oldImmutableHTMLProtected':4526,'allPublisherIntegrationsAndNoscriptAndLocalGuardChecked':True,'capacity':{'files':len(files),'candidateBytes':sum(sizes),'largestFileBytes':max(sizes)}}),flush=True)
