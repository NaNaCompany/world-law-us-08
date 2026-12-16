"""Validate every public page,all prior immutable bytes,and seven exact official archives."""
from pathlib import Path,PurePosixPath
from collections import Counter
from html.parser import HTMLParser
from html import escape
from urllib.parse import urljoin,urlsplit,unquote
import hashlib,json,re,sys,zipfile,xml.etree.ElementTree as ET,importlib.util
from legacy_scope_replay_v48 import run_previous_public_assertions
R=Path(__file__).resolve().parents[1]
def load(n):return json.loads((R/n).read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
r=load('content/release.json');BASE=r['baseURL'];m=load('site-manifest.json');assert BASE=='https://nanalab.kr/world-law-us-08/' and len(r['newSourceReleases'])==1
allreg=load('content/documents.json');allDocs=allreg['documents'];assert len(allDocs)==6507 and allDocs==sum((load(n)['documents'] for n in r['catalogParts']),[])
assert len({d['id'] for d in allDocs})==len({d['sourceIdentifier'] for d in allDocs})==6507 and len({d['retainedStatutoryBodySha256'] for d in allDocs})==6503
assert sum(d['retainedStatutoryBodyNonWhitespaceCharacters'] for d in allDocs)==13523399
for n in ['additions-catalog.json','document-manifest.json']:assert (R/n).read_bytes()==(R/'content/documents.json').read_bytes()
protectedraw=(R/r['protectedManifestPath']).read_bytes();assert sha(protectedraw)==r['protectedManifestSha256'];protected=json.loads(protectedraw)['files'];assert len(protected)==12366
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
assert {f.relative_to(R).as_posix() for f in R.rglob('*.html')}==set(m['pages']) and len(m['pages'])==6553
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
 rawprojected=retained=omitted=negative=0;aliasesSeen=set()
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
    for alias in rel['navigationAliases']:
     if tag=='section' and frame['path']==alias['sourceXPath']:
      assert n.get('identifier')==alias['sourceIdentifier'] and sha(ET.tostring(n,encoding='utf-8'))==alias['sourceSubtreeXMLSha256']
      representative=next(d for d in docs if d['sourceIdentifier']==alias['representativeSourceIdentifier'])
      assert sha(p.normative_body(n))==representative['retainedStatutoryBodySha256'] and ''.join(n.find('{'+p.NAMESPACE+'}sourceCredit').itertext())==alias['ownSourceCredit']==representative['sourceCredit']
      assert ''.join(n.find('{'+p.NAMESPACE+'}heading').itertext())==alias['ownHeading'];aliasesSeen.add(alias['sourceIdentifier'])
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
 assert aliasesSeen=={a['sourceIdentifier'] for a in rel['navigationAliases']}
 assert seen==set(wanted) and rawprojected==rel['sourceSnapshots'] and retained==rel['retainedLeaves'] and omitted==rel['sourcePositionOmissions'] and negative==min(16,len(docs))
 return {'sources':rawprojected,'retainedLeaves':retained,'omissions':omitted,'actualPublicCorruptionsRejected':negative}


assert len(sys.argv) in [1,8], 'Supply unchanged Title42,Title43,Title44,Title45,Title46,Title47 andTitle48 ZIP archives,or none for structure-only validation'
previous=run_previous_public_assertions(R,r,[Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]),Path(sys.argv[5]),Path(sys.argv[6])] if len(sys.argv)==8 else None);assert previous['passed'] and previous['originalGuardUnmodified']
rawResults=[];newDocs=[]
for rel in r['newSourceReleases']:
 REL=rel['sourceReleasePath'];cat=load(rel['catalogPath']);docs=cat['documents'];newDocs+=docs
 assert len(docs)==rel['sourceSnapshots'] and sha((R/rel['catalogPath']).read_bytes())==rel['catalogSha256'] and sha((R/(REL+'source-review.json')).read_bytes())==rel['sourceReviewSha256']
 assert sha((R/rel['rendererScript']).read_bytes())==rel['rendererSha256']
 pins=Path(rel['rendererScript']).name.removesuffix('.py')+'-pins.json';assert sha((R/'scripts'/pins).read_bytes())==rel['pinsSha256']
 spec=importlib.util.spec_from_file_location('pinned'+str(rel['codeTitle']),R/rel['rendererScript']);p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
 assert rel['codeTitle']==48 and rel['positiveLawMetadata']=='no' and p.VERSION=='uslm-section-text-v48-title48'
 review=load(REL+'source-review.json');assert review['passed'] and review['privateSourcesProjected']==len(docs) and review['negativeCasesRejected']==len(docs)*10 and not review['rawArchiveCopied'] and not review['expandedXMLCopied']
 assert sum(d['retainedStatutoryBodyNonWhitespaceCharacters'] for d in docs)==rel['bodyNonWhitespaceCharacters'] and sum(d['projection']['retainedLeaves'] for d in docs)==rel['retainedLeaves'] and sum(len(d['omissions']) for d in docs)==rel['sourcePositionOmissions']
 for d in docs:
  positive=False
  assert d['country']=='US' and d['repository']=='world-law-us-08' and d['kind']=='statutory-code-section' and d['codeTitle']==rel['codeTitle']
  assert d['sourceIdentifier']=='/us/usc/t'+str(rel['codeTitle'])+'/s'+d['sectionNumber'] and d['canonicalUrl']==BASE+d['localPath'] and d['documentLanguage']=='en' and d['machineTranslation'] is False
  assert d['sourceSha256']==rel['sourceXMLSha256'] and d['archiveSha256']==rel['sourceArchiveSha256'] and d['sourceReleaseIdentifier']=='Online@119-154'
  assert d['positiveLawTitleMetadataObserved']==positive and d['titleEnactedAsWholeAsserted'] is False and d['sourceTitleCodificationReview']['nonPositiveCompilation']==(not positive) and d['sourceTitleCodificationReview']['positiveLawCodificationObserved']==positive
  assert d['effectiveDate'] is None and d['originalExecutionDate'] is None and not d['currentLegalForceCertified'] and not d['authoritativePromulgatedOriginal']
  assert d['sourceXMLCreatedMetadata']==rel['sourceXMLCreatedMetadata'] and d['sourceReuseReview']['retainedBodyOnlyApproved'] and not d['sourceReuseReview']['privateWorksOrRawArchiveLicensed'] and d['sourceCredit'] and not d['ownSourceCreditAbsent'] and not d['originalSourceCreditInventedOrRestored']
  media=[o for o in d['omissions'] if o['reason'] in ['table','figure','formula']]
  assert not d['officialSourceExcerpt'] and d['sourceExcerptMediaReasons']==[] and not media
  body=load('content/bodies/'+d['id']+'.json')['html'];html=(R/d['localPath']).read_text(encoding='utf-8');assert sha(body)==d['structuredRendering']['htmlSha256'] and html.count(body)==1
  for token in ['<h1>'+escape(d['title'])+'</h1>',escape(d['sourceCredit']),escape(d['sourceIdentifier']),escape(d['sourcePage']),escape(d['versionLabel'])]:assert token in html,d['id']
  assert d['structuredRendering']['sourceTreeSha256'] in p.APPROVED_TREES and p.APPROVED_TREES[d['structuredRendering']['sourceTreeSha256']]['officialURL']==d['sourcePage']
  assert bool(d['sourcePreexistingOmission'])==('data-source-owned-omission="true"' in html) and bool(d['crossExistingSameWordingDifferentContext'])==('data-same-wording-distinct-context="true"' in html)
  cross=d['crossExistingSameWordingDifferentContext'];assert cross=={'relationship': 'identical-wording-distinct-legislative-program-context', 'currentSourceIdentifier': '/us/usc/t48/s1826', 'retainedBodySHA256': 'b178b849272e420d2db2d475fec76e6e4618e5a8267700d01a1bd74a4b1aea2b', 'existingRecords': [{'origin': 'world-law-us-03', 'id': 'us-usc-t16-s460jjj-5-pl119-154-e99bf7d83026', 'sourceIdentifier': '/us/usc/t16/s460jjj–5', 'retainedStatutoryBodySha256': 'b178b849272e420d2db2d475fec76e6e4618e5a8267700d01a1bd74a4b1aea2b', 'textSha256': 'f328f70e2174614aa855c2aaf35ca9a9d1efed93e42539ad5407fb02fe437453', 'canonicalUrl': 'https://nanalab.kr/world-law-us-03/world-laws/us-usc-t16-s460jjj-5-pl119-154-e99bf7d83026.html', 'sourceCredit': '(Pub. L. 103–104, §\u202f6, Oct. 12, 1993, 107 Stat. 1029.)', 'sourceContext': [{'qualifiedTag': '{http://xml.house.gov/schemas/uslm/1.0}title', 'sourceIdentifier': '/us/usc/t16', 'sourceNodeID': 'id94ff5c68-f24e-11f1-9b4e-d09ace9b4e2b', 'heading': 'CONSERVATION'}, {'qualifiedTag': '{http://xml.house.gov/schemas/uslm/1.0}chapter', 'sourceIdentifier': '/us/usc/t16/ch1', 'sourceNodeID': 'id94ff5c6b-f24e-11f1-9b4e-d09ace9b4e2b', 'heading': 'NATIONAL PARKS, MILITARY PARKS, MONUMENTS, AND SEASHORES'}, {'qualifiedTag': '{http://xml.house.gov/schemas/uslm/1.0}subchapter', 'sourceIdentifier': '/us/usc/t16/ch1/schCXXI', 'sourceNodeID': 'id960cd4ca-f24e-11f1-9b4e-d09ace9b4e2b', 'heading': 'JEMEZ NATIONAL RECREATIONAL AREA'}], 'revisionIdentifier': 'Online@119-154'}], 'specificReview': 'A generic authorization phrase already appears in the Jemez National Recreation Area law,16USC460jjj-5/Public Law103-104 section6. This independently supplied48USC1826/Public Law95-157 section6 funds the Northern Mariana Islands judicial subchapter. Different Act,source credit and program scope; keep both contexts without counting new wording.', 'newLegalWordingCounted': False, 'currentApplicabilityCertified': False} if d['sourceIdentifier']=='/us/usc/t48/s1826' else cross is None
  assert d['wordingPreviouslyPresentBeforeBatch']==bool(cross)
  group=d['sameWordingDifferentContext'];assert bool(group)==('data-same-wording-source-context="true"' in html)
  assert d['globalNewWording']==d['globalNewWordingRepresentative']==(False if cross else d['sourceIdentifier']==group['wordingRepresentativeSourceIdentifier'] if group else True)
  if group:
   expected={'retainedBodySHA256': '4c555467a86862e4da7ca4e4f41bcfba0196a4bfd4df6be838e7d80cf2de46c7', 'relationship': 'identical-wording-distinct-supplied-Code-provisions', 'wordingCountedOnce': True, 'wordingRepresentativeSourceIdentifier': '/us/usc/t48/s1421j', 'members': [{'sourceIdentifier': '/us/usc/t48/s1421j', 'sourceSnapshotIdentityKey': '/us/usc/t48/s1421j|089c3f94b4634a1623db67c0ddb9c161e3b1850a1df3cd958c5c53284b23f57f', 'ownSourceCredit': '(Aug. 1, 1950, ch. 512, §\u202f32, 64 Stat. 392.)', 'sourceContext': [{'qualifiedTag': '{http://xml.house.gov/schemas/uslm/1.0}title', 'sourceIdentifier': '/us/usc/t48', 'sourceNodeID': 'idcf430504-3a70-11f1-9e44-df1065572ea0', 'heading': 'TERRITORIES AND INSULAR POSSESSIONS', 'number': 'Title 48—'}, {'qualifiedTag': '{http://xml.house.gov/schemas/uslm/1.0}chapter', 'sourceIdentifier': '/us/usc/t48/ch8A', 'sourceNodeID': 'idcf6de691-3a70-11f1-9e44-df1065572ea0', 'heading': 'GUAM', 'number': 'CHAPTER 8A—'}, {'qualifiedTag': '{http://xml.house.gov/schemas/uslm/1.0}subchapter', 'sourceIdentifier': '/us/usc/t48/ch8A/schI', 'sourceNodeID': 'idcf6de696-3a70-11f1-9e44-df1065572ea0', 'heading': 'GENERAL PROVISIONS', 'number': 'SUBCHAPTER I—'}], 'officialURL': 'https://uscode.house.gov/us/usc/119-154/t48/s1421j/', 'officialHTMLSHA256': 'd8f74d0d7ed0b184babda15cb99399901366a1dd1bc2b7e66fa9c2710048e312'}, {'sourceIdentifier': '/us/usc/t48/s1546', 'sourceSnapshotIdentityKey': '/us/usc/t48/s1546|2b2e397866795da8f4f9bab24f11230166548b66479c96d80885c603bfcfc692', 'ownSourceCredit': '(July 22, 1954, ch. 558, §\u202f35, 68 Stat. 510.)', 'sourceContext': [{'qualifiedTag': '{http://xml.house.gov/schemas/uslm/1.0}title', 'sourceIdentifier': '/us/usc/t48', 'sourceNodeID': 'idcf430504-3a70-11f1-9e44-df1065572ea0', 'heading': 'TERRITORIES AND INSULAR POSSESSIONS', 'number': 'Title 48—'}, {'qualifiedTag': '{http://xml.house.gov/schemas/uslm/1.0}chapter', 'sourceIdentifier': '/us/usc/t48/ch12', 'sourceNodeID': 'idcf7c3e17-3a70-11f1-9e44-df1065572ea0', 'heading': 'VIRGIN ISLANDS [1954]', 'number': 'CHAPTER 12—'}, {'qualifiedTag': '{http://xml.house.gov/schemas/uslm/1.0}subchapter', 'sourceIdentifier': '/us/usc/t48/ch12/schI', 'sourceNodeID': 'idcf7c3e1c-3a70-11f1-9e44-df1065572ea0', 'heading': 'GENERAL PROVISIONS', 'number': 'SUBCHAPTER I—'}], 'officialURL': 'https://uscode.house.gov/us/usc/119-154/t48/s1546/', 'officialHTMLSHA256': '422930db10b2dd885aa6f0cb872f8d10c1e33e6af4cfbd9441b0bfe9fb6aa081'}], 'specificReview': 'The same appropriation wording belongs to two separate federal organic acts: Guam, Act of August1,1950 chapter512 section32, and Virgin Islands, Act of July22,1954 chapter558 section35. Their chapter scopes and own legislative credits differ. Both original Code contexts remain, with reciprocal links; wording is counted once. Present legal force and commencement are not inferred.', 'differentPresentApplicabilityCertified': False, 'duplicateFullProvisionCrossClassificationAsserted': False}
   assert {k:v for k,v in group.items() if k!='members'}=={k:v for k,v in expected.items() if k!='members'}
   assert {x['sourceIdentifier'] for x in group['members']}=={'/us/usc/t48/s1421j','/us/usc/t48/s1546'}
   for member in group['members']:
    source=next(v for v in expected['members'] if v['sourceIdentifier']==member['sourceIdentifier']);assert {k:member[k] for k in source}==source
    peer=next(v for v in docs if v['sourceIdentifier']==member['sourceIdentifier']);assert member['canonicalURL']==peer['canonicalUrl'] and member['title']==peer['title'] and peer['retainedStatutoryBodySha256']==d['retainedStatutoryBodySha256']
    if peer['id']!=d['id']:assert parsed[d['localPath']].links.count(peer['canonicalUrl'])==1
  expectedCitationMappings={'/us/usc/t48/s1421c': [{'sourceIdentifier': '/us/usc/t48/s1421c', 'sourceSnapshotIdentityKey': '/us/usc/t48/s1421c|338b5d5bd441b846160344b213c14199bad006f4e21be194ddcc1ccb855bf492', 'sourceSubtreeXMLSha256': '338b5d5bd441b846160344b213c14199bad006f4e21be194ddcc1ccb855bf492', 'officialHTMLSHA256': '0a23bb80382fafa5677f56f206f7f62caa9d28cf548af680755ec31f3178a07a', 'originalBodySHA256': '414c02e63d5fff88a563aba2328a23fafae33a36e40fba8ee692f37c2ec420ba', 'originalToken': 'Pub. L. 90–497', 'actualHTMLToken': 'Pub. L. 90-497', 'sourceBodyCitationReferences': [{'sourceXPath': '/uscDoc[1]/main[1]/title[1]/chapter[9]/subchapter[1]/section[4]/subsection[2]/content[1]/ref[1]', 'qualifiedTag': '{http://xml.house.gov/schemas/uslm/1.0}ref', 'attributes': {'href': '/us/pl/90/497/s7'}, 'originalText': 'Pub. L. 90–497, §\u202f7', 'referenceXMLSHA256': '0e815edcd41cd981011586006cf17df95a72aaefcd5c55cdf01f1f4dc4c2fea2'}], 'providedSourceCreditReferencesForSamePublicLaw': [{'text': 'Pub. L. 90–497, §\u202f7', 'attributes': {'href': '/us/pl/90/497/s7'}}], 'occurrences': 1, 'originalRepealedLabelContexts': [' are repealed to the extent of such inconsistency.\n(b) Repealed. Pub. L. 90–497, §\u202f7, Sept. 11, 1968, 82 Stat. 847.\n'], 'exactBodyReferencesNotInferredFromDifferentCreditSubsections': True, 'onlyComparisonOfTheseExactObservedReferences': True, 'sourceOrRenderedBodyNormalizationAllowed': False}], '/us/usc/t48/s1574': [{'sourceIdentifier': '/us/usc/t48/s1574', 'sourceSnapshotIdentityKey': '/us/usc/t48/s1574|74a560d048cb8148927d1ac5520d7eeff0784674a51805b23fc5ab647ecb4d96', 'sourceSubtreeXMLSha256': '74a560d048cb8148927d1ac5520d7eeff0784674a51805b23fc5ab647ecb4d96', 'officialHTMLSHA256': 'c9a9083fdfea2dd4ea2ca893baa22859305904a601c6557e3531b16cb26d45eb', 'originalBodySHA256': '88952ad947481db8c86c3f93da4670e672fd307ce585deb1c4ea12c00955db2e', 'originalToken': 'Pub. L. 97–357', 'actualHTMLToken': 'Pub. L. 97-357', 'sourceBodyCitationReferences': [{'sourceXPath': '/uscDoc[1]/main[1]/title[1]/chapter[13]/subchapter[3]/section[4]/subsection[7]/heading[1]/ref[1]', 'qualifiedTag': '{http://xml.house.gov/schemas/uslm/1.0}ref', 'attributes': {'href': '/us/pl/97/357/tIII/s305'}, 'originalText': 'Pub. L. 97–357, title III, §\u202f305', 'referenceXMLSHA256': '651113a3920e503c0bcf3a6c18ab857692ea394d729a7101dc86535f716d3153'}], 'providedSourceCreditReferencesForSamePublicLaw': [{'text': 'Pub. L. 97–357, title III, §\u202f305', 'attributes': {'href': '/us/pl/97/357/tIII/s305'}}], 'occurrences': 1, 'originalRepealedLabelContexts': ['ss to annul any such Act of the legislature.\n\n(d), (e) Repealed. Pub. L. 97–357, title III, §\u202f305, Oct. 19, 1982, 96 Stat. 1709\n(f) Customs duty; duty-free importation; effect on other cust'], 'exactBodyReferencesNotInferredFromDifferentCreditSubsections': True, 'onlyComparisonOfTheseExactObservedReferences': True, 'sourceOrRenderedBodyNormalizationAllowed': False}]}
  maps=d['sourceBoundBodyCitationPresentationMappings'];assert maps==expectedCitationMappings.get(d['sourceIdentifier'],[])
  for v in maps:
   assert v['sourceSnapshotIdentityKey']==d['sourceSnapshotIdentityKey'] and v['sourceSubtreeXMLSha256']==d['sourceSectionXMLSha256'] and v['officialHTMLSHA256']==d['officialHTMLSha256'] and v['originalBodySHA256']==d['retainedStatutoryBodySha256']
   assert v['exactBodyReferencesNotInferredFromDifferentCreditSubsections'] and v['onlyComparisonOfTheseExactObservedReferences'] and not v['sourceOrRenderedBodyNormalizationAllowed']
   assert v['sourceBodyCitationReferences'] and v['originalRepealedLabelContexts']
   assert len(v['originalRepealedLabelContexts'])==v['occurrences']
   for ref in v['sourceBodyCitationReferences']:assert ref['attributes']['href'].startswith('/us/pl/')
  assert d['headingInlineReferenceReview']=={'/us/usc/t48/s746': {'sourceIdentifier': '/us/usc/t48/s746', 'sourceSnapshotIdentityKey': '/us/usc/t48/s746|1c4e6be807655d838f543ddffe196ef1a1b4018364546474232bc5cba8f15e9a', 'sourceSubtreeXMLSha256': '1c4e6be807655d838f543ddffe196ef1a1b4018364546474232bc5cba8f15e9a', 'bodySHA256': '01210334efa7ca2ac775a84cd157581d174731c883d9cae5546e0942894c1436', 'ownHeading': ' Public lands and buildings; reservations; rights prior to July 1, 1902', 'headingXMLSHA256': 'cbe5f16a2fe13481d6750893fa26b8040d789c51134952f44f5a780a4cdfdfe0', 'qualifiedInlineTag': '{http://xml.house.gov/schemas/uslm/1.0}date', 'inlineAttributes': {'date': '1902-07-01'}, 'inlineOriginalText': 'July 1, 1902', 'specificReview': 'A source-owned date element within the heading is retained exactly with all attributes. It is not an editorial footnote or an assigned commencement date.', 'actualOwnHeadingCompared': True}}.get(d['sourceIdentifier'])
  for path in [REL+x+'index.html' for x in ['','en/','zh/','es/']]:assert parsed[path].links.count(d['canonicalUrl'])==(2 if d['sourceIdentifier']=='/us/usc/t48/s1421q–1' else 1),(path,d['id'])
 fixed=[n.text for n in ET.parse(R/REL/'sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')];expected={d['canonicalUrl'] for d in docs}|{BASE+REL+x for x in ['','en/','zh/','es/','license/']};assert len(fixed)==len(set(fixed))==len(docs)+5 and set(fixed)==expected
 for a in rel['navigationAliases']:
  assert a['relationship']=='cross-classified-same-legislative-provision' and a['sameUnderlyingActSectionAndBody'] and not a['newLegalWordingCounted'] and not a['newFullBodyPageRequired'] and a['sourceIdentifier'] not in {d['sourceIdentifier'] for d in allDocs}
  for path in [REL+x+'index.html' for x in ['','en/','zh/','es/']]:assert parsed[path].links.count(a['targetCanonicalURL'])==2 and parsed[path].links.count(a['sourcePage'])==1
 if len(sys.argv)==8:rawResults.append(verify_raw_release(rel,docs,p,Path(sys.argv[7])))
assert len(newDocs)==382 and len({d['retainedStatutoryBodySha256'] for d in newDocs})==381 and sum(d['globalNewWordingRepresentative'] for d in newDocs)==380 and sum(bool(d['sourcePreexistingOmission']) for d in newDocs)==4 and sum(d['sourcePreexistingOmission']['sourceOwnedMarkers'] for d in newDocs if d['sourcePreexistingOmission'])==11 and sum(bool(d['sameWordingDifferentContext']) for d in newDocs)==2 and sum(bool(d['crossExistingSameWordingDifferentContext']) for d in newDocs)==1 and not any(d['officialSourceExcerpt'] for d in newDocs)
urls=[n.text for n in ET.parse(R/'sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')];assert len(urls)==len(set(urls))==6553 and set(urls)=={canonical(n) for n in m['pages']}
assert 'User-agent: *\nAllow: /' in (R/'robots.txt').read_text() and BASE+'sitemap.xml' in (R/'robots.txt').read_text()
for n in ['publication.json','publisher-status.json','collection-scope.json']:
 pub=load(n);assert pub['counts']==m['counts'] and pub['counts']['sourceSnapshotRecords']==6507 and pub['counts']['localHtmlPages']==6553 and pub['counts']['sourceExcerptDocuments']==6 and pub['counts']['normativeTablesOmittedAtSourcePositions']==12 and len(pub['immutableReleaseDirectories'])==8 and not pub['humanLegalReview'] and not pub['currentLegalForceCertified']
files=[x for x in R.rglob('*') if x.is_file() and '.git' not in x.parts];sizes=[x.stat().st_size for x in files];assert sum(sizes)<700000000 and max(sizes)<95000000 and not list(R.rglob('*.zip'))
totals={key:sum(x[key] for x in rawResults) for key in ['sources','retainedLeaves','omissions','actualPublicCorruptionsRejected']}
if len(sys.argv)==8:assert totals=={'sources':382,'retainedLeaves':15577,'omissions':755,'actualPublicCorruptionsRejected':16}
print(json.dumps({'passed':True,'htmlPages':6553,'localLinks':links,'sourceSnapshots':6507,'newSourceSnapshots':382,'newUniqueWordings':380,'navigationAliases':1,'distinctRetainedBodyHashes':6503,'bodyCharacters':13523399,'rawOfficialSourcesReprojected':previous['rawOfficialSourcesReprojected']+totals['sources'],'retainedLeaves':previous['retainedLeaves']+totals['retainedLeaves'],'omissions':previous['omissions']+totals['omissions'],'actualPublicBodyCorruptionsRejected':previous['actualPublicBodyCorruptionsRejected']+totals['actualPublicCorruptionsRejected'],'previousStrictReplay':previous,'oldImmutableFilesProtected':12366,'oldImmutableHTMLProtected':6161,'allPublisherIntegrationsAndNoscriptAndLocalGuardChecked':True,'capacity':{'files':len(files),'candidateBytes':sum(sizes),'largestFileBytes':max(sizes)}}),flush=True)
