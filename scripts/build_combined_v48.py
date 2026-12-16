"""Rebuild reviewed original releases while preserving every earlier immutable file."""
from pathlib import Path
from html import escape
import hashlib,json,base64
R=Path(__file__).resolve().parents[1]
def load(n):return json.loads((R/n).read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
def put(n,b):
 p=R/n;p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists() or p.read_bytes()!=b:p.write_bytes(b)
def save(n,d):put(n,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
r=load('content/release.json');BASE=r['baseURL'];protected=load(r['protectedManifestPath'])['files'];assert len(protected)==12366
for n,v in protected.items():assert sha((R/n).read_bytes())==v['sha256'] and (R/n).stat().st_size==v['bytes']
for n,h in r['sourceTemplateHashes'].items():assert sha((R/n).read_bytes())==h
prefix=(R/'templates/page-prefix.tpl').read_text();suffix=(R/'templates/page-suffix.tpl').read_text()
def page(title,url,lang,body):return prefix.replace('__TITLE__',escape(title)).replace('__CANONICAL__',escape(url)).replace('__LANG__',lang)+'<main>'+body+'</main>'+suffix
snapshot=load(r['previousMutableSnapshotPath']);oldmanifest=json.loads(base64.b64decode(snapshot['filesBase64']['site-manifest.json']));assert len(oldmanifest['pages'])==6166
mutableHTML={'index.html','en/index.html','zh/index.html','es/index.html','license/index.html'}
pages={n:(R/n).read_text(encoding='utf-8') for n in oldmanifest['pages'] if n not in mutableHTML};assert len(pages)==6161
languages={'ko':('','미국 법령'),'en':('en/','United States legal texts'),'zh':('zh/','美国法律资料'),'es':('es/','Textos jurídicos de Estados Unidos')}
notice='Original English Code snapshots;menu languages do not translate legal bodies. Title44/46 metadata identify positive law;Titles42/43/45/47/48 are non-positive-law compilations. Source credits,XML creation,release and retrieval dates remain separate. Notes and media are omitted at marked source positions. Individual commencement and current legal force are not certified.'
directories=list(r['previousPublication']['immutableReleaseDirectories']);releaseScopes=list(r['previousPublication']['sourceReleaseScopes'])
def sitemap(urls):return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>'+escape(u)+'</loc></url>\n' for u in urls)+'</urlset>\n').encode()
for rel in r['newSourceReleases']:
 REL=rel['sourceReleasePath'];cat=load(rel['catalogPath']);docs=cat['documents'];assert len(docs)==rel['sourceSnapshots'] and sha((R/rel['catalogPath']).read_bytes())==rel['catalogSha256']
 for d in docs:
  body=load('content/bodies/'+d['id']+'.json')['html'];assert sha(body)==d['structuredRendering']['htmlSha256']
  nav='<nav><a href="'+BASE+'">United States legal texts</a> · <a href="'+BASE+REL+'">Fixed source release</a> · <a href="https://nanalab.kr/world-law-portal/">World law portal</a></nav>'
  metadata='<dl><dt>Original Code identity</dt><dd>'+escape(d['sourceIdentifier'])+'</dd><dt>Edition</dt><dd>'+escape(d['revisionIdentifier'])+'</dd><dt>XML creation metadata</dt><dd>'+escape(d['sourceXMLCreatedMetadata'])+'</dd><dt>Own legislative source credit</dt><dd>'+escape(d['sourceCredit'])+'</dd></dl>'
  context='<details><summary>Original source context</summary><ol>'+''.join('<li>'+escape((x.get('number') or '')+(x.get('heading') or '')+' · '+(x.get('sourceIdentifier') or ''))+'</li>' for x in d['sourceContext'])+'</ol></details>'
  if d['officialIndexAddressAlias']:context+='<p>The official link uses its observed URL spelling. Original Code identifiers,numbers and wording remain unchanged.</p>'
  if d['sourcePreexistingOmission']:context+='<p data-source-owned-omission="true">The official Code already marks provisions Omitted or omitted. Original capitalization andgrouped ranges are retained;they are not additional portal omissions. No missing wording is reconstructed. No current-force or whole-section repeal inference is made.</p>'
  if d['crossExistingSameWordingDifferentContext']:
   context+='<details data-same-wording-distinct-context="true"><summary>Previously recorded wording;distinct legislative context</summary><p>These appropriation words occur elsewhere,but this supplied act/program and chapter/subchapter scope are distinct. This record is not counted as new legal wording.</p><pre>'+escape(json.dumps(d['crossExistingSameWordingDifferentContext'],ensure_ascii=False,indent=2))+'</pre></details>'
  if d['sameWordingDifferentContext']:
   group=d['sameWordingDifferentContext'];assert group['wordingCountedOnce'] and len(group['members'])==2
   related=[x for x in group['members'] if x['sourceIdentifier']!=d['sourceIdentifier']];assert len(related)==1
   context+='<details data-same-wording-source-context="true"><summary>Same wording in a different source provision</summary><p>'+escape(group['specificReview'])+'</p><ul>'+''.join('<li><a href="'+escape(x['canonicalURL'])+'">'+escape(x['title'])+'</a><p>'+escape(x['ownSourceCredit'])+'</p></li>' for x in related)+'</ul><p>Both Code contexts are retained;this wording is counted once.</p></details>'
  footer='<footer><p>Source: <a href="'+escape(d['sourcePage'])+'">Office of the Law Revision Counsel,U.S. House of Representatives</a>. <a href="'+escape(d['sourceData'])+'">Official source archive</a>.</p><p>Original English. Processed text-only reproduction. Notes and media are omitted at marked source positions. No missing wording is reconstructed. No government endorsement.</p><p><a href="'+BASE+REL+'license/">Source and reuse</a> · <a href="'+BASE+'privacy/">Privacy</a></p></footer>'
  pages[d['localPath']]=page(d['title'],d['canonicalUrl'],'en',nav+'<article lang="en" data-source-identifier="'+escape(d['sourceIdentifier'])+'"><h1>'+escape(d['title'])+'</h1><p class="edition">'+escape(d['versionLabel'])+'</p>'+metadata+context+body+'</article>'+footer)
 items=''.join('<li><div class="document"><a class="document-link" lang="en" href="'+escape(d['canonicalUrl'])+'">'+escape(d['title'])+'</a><p class="edition">Original English · Online@119-154</p><a href="'+escape(d['sourcePage'])+'">Official source</a></div></li>' for d in docs)
 aliasItems=''
 for a in rel['navigationAliases']:
  assert not a['newFullBodyPageRequired'] and not a['newLegalWordingCounted'];aliasItems+='<li data-navigation-alias="'+escape(a['sourceIdentifier'])+'"><a href="'+escape(a['targetCanonicalURL'])+'">'+escape(a['title'])+'</a><p>'+escape(a['navigationLabel'])+' <a href="'+escape(a['sourcePage'])+'">Official cross-classification</a>.</p></li>'
 for lang,(path,label) in languages.items():
  title=label+' · Title'+str(rel['codeTitle'])+' · Online@119-154'
  fixed='<section data-immutable-source-release="'+rel['label']+'"><h1>'+escape(title)+'</h1><p class="scope">'+str(len(docs))+' verified original English Code contexts. '+notice+'</p><p>'+escape(rel['sourceReuseScope'])+'</p><p><a href="'+BASE+'">Current source directory</a> · <a href="'+BASE+REL+'sitemap.xml">Release sitemap</a> · <a href="'+BASE+REL+'license/">Source and reuse</a></p><ol>'+items+'</ol>'
  if aliasItems:fixed+='<h2>Cross-classified provision</h2><p>Existing full text is linked once;no duplicate body page is added.</p><ol>'+aliasItems+'</ol>'
  pages[REL+path+'index.html']=page(title,BASE+REL+path,lang,fixed+'</section>')
 license='<article><h1>Source and reuse</h1><p>'+escape(rel['sourceReuseScope'])+'</p><p><a href="https://uscode.house.gov/us/usc/119-154/t17/s105/">17 U.S.C. §105</a> · <a href="https://uscode.house.gov/us/usc/119-154/t1/s204/">1 U.S.C. §204</a> · <a href="https://uscode.house.gov/detailed_guide.html">OLRC source guide</a> · <a href="https://www.govinfo.gov/about/policies">Government publication policies</a>.</p><p><a href="'+escape(rel['sourceArchiveURL'])+'">Official unmodified source ZIP</a>. Raw complete ZIP/XML are not copied here. Reuse covers the verified retained federal wording and factual source identification;outside private works,standards,datasets and omitted/unreviewed material are excluded.</p><p>Archive SHA-256:<code>'+rel['sourceArchiveSha256']+'</code>. XML SHA-256:<code>'+rel['sourceXMLSha256']+'</code>.</p><p><a href="'+BASE+REL+'source-review.json">Source verification summary</a> · <a href="'+BASE+REL+'">Fixed source directory</a> · <a href="'+BASE+'">Current source directory</a></p></article>'
 pages[REL+'license/index.html']=page('Source and reuse · Title'+str(rel['codeTitle']),BASE+REL+'license/','en',license)
 fixed=[d['canonicalUrl'] for d in docs]+[BASE+REL+path for path,_ in languages.values()]+[BASE+REL+'license/'];assert len(fixed)==len(set(fixed))==len(docs)+5;put(REL+'sitemap.xml',sitemap(fixed))
 directories.append({'base':BASE+REL,'sitemapURL':BASE+REL+'sitemap.xml','directoryHTMLPaths':{k:REL+p+'index.html' for k,(p,_) in languages.items()},'sourceSnapshots':len(docs),'codeSectionSnapshots':len(docs),'compiledActSections':0,'federalCourtRules':0,'sitemapURLs':len(fixed)})
 releaseScopes.append({'base':BASE+REL,'scope':rel['sourceReuseScope']})
for lang,(path,label) in languages.items():
 current='<h1>'+escape(label)+'</h1><p class="scope">6507 original English Code contexts from Titles42,43,44,45,46,47 and48. '+notice+'</p><ol>'
 for entry in directories:current+='<li><a href="'+BASE+entry['directoryHTMLPaths'][lang].removesuffix('index.html')+'">'+escape(entry['base'].removeprefix(BASE).strip('/'))+' · '+str(entry['sourceSnapshots'])+' contexts</a></li>'
 current+='</ol><p><a href="https://nanalab.kr/world-law-portal/">World law portal</a> · <a href="'+BASE+'sitemap.xml">Sitemap</a> · <a href="'+BASE+'license/">Source and reuse</a> · <a href="'+BASE+'privacy/">Privacy</a></p>'
 pages[path+'index.html']=page(label+' · Titles42/43/44/45/46/47/48',BASE+path,lang,current)
policy='<article><h1>Source and reuse</h1><p>'+notice+' Six sources are explicitly partial text-only reproductions with twelve source tables omitted at their original positions. Twenty-six documents retain forty source-owned Omitted/omitted labels. Eleven documents retain distinct supplied Code/legislative contexts with previously recorded or same-batch identical wording;wording counts stay separate from Code-context counts. Two cross-classifications link existing full text without a duplicate body page.</p><ul>'+''.join('<li><a href="'+e['base']+'license/">'+escape(e['base'].removeprefix(BASE).strip('/'))+'</a></li>' for e in directories)+'</ul><p><a href="'+BASE+'">Source directory</a> · <a href="'+BASE+'privacy/">Privacy</a></p></article>'
pages['license/index.html']=page('Source and reuse · Titles42/43/44/45/46/47/48',BASE+'license/','en',policy)
for n,h in pages.items():put(n,h.encode())
def canonical(n):return BASE+('' if n=='index.html' else n[:-10] if n.endswith('/index.html') else n)
urls=[canonical(n) for n in pages];assert len(urls)==len(set(urls))==6553;put('sitemap.xml',sitemap(urls))
counts={**r['previousPublication']['counts'],**{'distinctCodeSections': 6507, 'distinctSourceIdentifiers': 6507, 'sourceSnapshotRecords': 6507, 'distinctRetainedBodyHashes': 6503, 'sourceTitlePackages': 7, 'codeTitlePackages': 7, 'sourceBatchPackages': 8, 'localNormativeBodyDocuments': 6501, 'sourceExcerptDocuments': 6, 'tableExcerptDocuments': 6, 'figureExcerptDocuments': 0, 'localLawDocuments': 6507, 'localHtmlPages': 6553, 'sitemapUrls': 6553, 'immutableReleaseSitemapURLs': 6547, 'sourcePositionOmissions': 12863, 'normativeTablesOmittedAtSourcePositions': 12, 'sourceOwnedOmissionDocuments': 26, 'sourceOwnedOmittedMarkers': 40, 'sameWordingDistinctContexts': 11, 'sameWordingAdditionalContextsBeyondUniqueHashes': 7, 'crossClassificationNavigationAliases': 2}}
pub={**r['previousPublication'],'asOf':r['asOf'],'counts':counts,'immutableReleaseDirectories':directories,'sourceFamily':'OLRC-USLM-Code-sections','sourceScope':notice,'sourceReleaseScopes':releaseScopes}
for n in ['publication.json','publisher-status.json','collection-scope.json']:save(n,pub)
save('site-manifest.json',{'repository':'world-law-us-08','pages':{n:sha(h) for n,h in pages.items()},'counts':counts})
files=[p for p in R.rglob('*') if p.is_file() and '.git' not in p.parts];sizes=[p.stat().st_size for p in files];assert sum(sizes)<700000000 and max(sizes)<95000000
for n,v in protected.items():assert sha((R/n).read_bytes())==v['sha256'],'Previous immutable file changed:'+n
print(json.dumps({'builtHTML':6553,'sourceSnapshots':6507,'newSourceSnapshots':382,'newUniqueWordings':380,'navigationAliases':1,'candidateBytes':sum(sizes),'largestFileBytes':max(sizes),'oldImmutableFilesProtected':12366,'oldImmutableHTMLProtected':6161,'machineTranslatedBodies':0}),flush=True)
