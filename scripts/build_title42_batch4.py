"""Build a fixed original English Title42 source release with existing publisher templates."""
from pathlib import Path
from html import escape
import hashlib,json
R=Path(__file__).resolve().parents[1]
def load(n):return json.loads((R/n).read_text(encoding='utf-8-sig'))
def sha(b):return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
def put(n,b):
 p=R/n;p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists() or p.read_bytes()!=b:p.write_bytes(b)
def save(n,d):put(n,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
r=load('content/release.json');c=load(r['newCatalogPath']);docs=c['documents'];BASE=r['baseURL'];REL=r['sourceReleasePath'];assert len(docs)==2973 and sha((R/r['newCatalogPath']).read_bytes())==r['newCatalogSha256']
for n,h in r['sourceTemplateHashes'].items():assert sha((R/n).read_bytes())==h
prefix=(R/'templates/page-prefix.tpl').read_text(encoding='utf-8');suffix=(R/'templates/page-suffix.tpl').read_text(encoding='utf-8')
def page(title,url,lang,body):return prefix.replace('__TITLE__',escape(title)).replace('__CANONICAL__',escape(url)).replace('__LANG__',lang)+'<main>'+body+'</main>'+suffix
pages={};languages={'ko':('','미국 법령'),'en':('en/','United States legal texts'),'zh':('zh/','美国法律资料'),'es':('es/','Textos jurídicos de Estados Unidos')}
notice='Original English Title42 compilation snapshots. Menu languages do not translate legal bodies. This is a non-positive-law compilation, not an asserted enactment of the title as a whole. Release-point, source-creation, retrieval and underlying legislative dates are separate. Individual commencement and present legal force are not certified. Notes and media are omitted at marked source positions; no missing wording is reconstructed.'
for d in docs:
 body=load('content/bodies/'+d['id']+'.json')['html'];assert sha(body)==d['structuredRendering']['htmlSha256']
 nav='<nav><a href="'+BASE+'">United States legal texts</a> · <a href="'+BASE+REL+'">Title42 fixed source release</a> · <a href="https://nanalab.kr/world-law-portal/">World law portal</a></nav>'
 metadata='<dl><dt>Original Code identity</dt><dd>'+escape(d['sourceIdentifier'])+'</dd><dt>Edition</dt><dd>'+escape(d['revisionIdentifier'])+'</dd><dt>XML creation metadata</dt><dd>'+escape(d['sourceXMLCreatedMetadata'])+'</dd><dt>Own legislative source credit</dt><dd>'+escape(d['sourceCredit'])+'</dd></dl>'
 context='<details><summary>Original source context</summary><ol>'+''.join('<li>'+escape((x.get('number') or '')+(x.get('heading') or '')+' · '+(x.get('sourceIdentifier') or ''))+'</li>' for x in d['sourceContext'])+'</ol></details>'
 if d['officialIndexAddressAlias']:context+='<details><summary>Official address</summary><p>The official link uses the observed URL spelling. Original Code identifiers, printed numbers, dashes and wording remain unchanged.</p></details>'
 footer='<footer><p>Source: <a href="'+escape(d['sourcePage'])+'">Office of the Law Revision Counsel, U.S. House of Representatives</a>. <a href="'+escape(d['sourceData'])+'">Official source archive</a>.</p><p>Original English. Processed text-only reproduction. Notes and media are omitted at marked source positions. No missing wording is reconstructed. No government endorsement.</p><p><a href="'+BASE+REL+'license/">Source and reuse</a> · <a href="'+BASE+'privacy/">Privacy</a></p></footer>'
 pages[d['localPath']]=page(d['title'],d['canonicalUrl'],'en',nav+'<article lang="en" data-source-identifier="'+escape(d['sourceIdentifier'])+'"><h1>'+escape(d['title'])+'</h1><p class="edition">'+escape(d['versionLabel'])+'</p>'+metadata+context+body+'</article>'+footer)
items=''.join('<li><div class="document"><a class="document-link" lang="en" href="'+escape(d['canonicalUrl'])+'">'+escape(d['title'])+'</a><p class="edition">Original English · Online@119-154</p><a href="'+escape(d['sourcePage'])+'">Official source</a></div></li>' for d in docs)
for lang,(path,label) in languages.items():
 title=label+' · Title42 · Online@119-154'
 fixed='<section data-immutable-source-release="us-title42-pl119-154-20261216-batch4"><h1>'+escape(title)+'</h1><p class="scope">2973 verified original English Code sections. '+notice+'</p><p><a href="'+BASE+'">Current source directory</a> · <a href="'+BASE+REL+'sitemap.xml">Release sitemap</a> · <a href="'+BASE+REL+'license/">Source and reuse</a></p><ol>'+items+'</ol></section>'
 pages[REL+path+'index.html']=page(title,BASE+REL+path,lang,fixed)
 current='<h1>'+escape(label)+'</h1><p class="scope">2973 original English Title42 Code sections in this partition. '+notice+'</p><ol><li><a href="'+BASE+REL+path+'">Title42 · The Public Health and Welfare · Batch4 ·2973 sections</a></li></ol><p><a href="https://nanalab.kr/world-law-portal/">World law portal</a> · <a href="https://nanalab.kr/world-law-us-07/">Earlier Title42 source batches</a> · <a href="'+BASE+'sitemap.xml">Sitemap</a> · <a href="'+BASE+'license/">Source and reuse</a> · <a href="'+BASE+'privacy/">Privacy</a></p>'
 pages[path+'index.html']=page(title,BASE+path,lang,current)
license='<article><h1>Source and reuse</h1><p>'+escape(r['sourceReuseScope'])+'</p><p><a href="https://uscode.house.gov/us/usc/119-154/t17/s105/">17U.S.C.§105</a> · <a href="https://uscode.house.gov/us/usc/119-154/t1/s204/">1U.S.C.§204</a> · <a href="https://uscode.house.gov/about_code.html">About the Code</a> · <a href="https://www.govinfo.gov/about/policies">Government publication policies</a>.</p><p><a href="'+escape(r['sourceArchiveURL'])+'">Official unmodified source ZIP</a>. The raw archive and expanded XML are not copied here. This approval covers the retained government legislative text and factual source identification. Omitted and unreviewed archive material is outside the reuse scope.</p><p>Original archive SHA-256: <code>'+r['sourceArchiveSha256']+'</code>. Expanded XML SHA-256: <code>'+r['sourceXMLSha256']+'</code>.</p><p><a href="'+BASE+REL+'source-review.json">Source verification summary</a> · <a href="'+BASE+REL+'">Fixed source directory</a> · <a href="'+BASE+'">Current source directory</a></p></article>'
for path in ['license/index.html',REL+'license/index.html']:
 url=BASE+path[:-10];pages[path]=page('Source and reuse · Title42',url,'en',license)
privacy='<article><h1>Privacy</h1><p>Static legal-text viewer. This app has no file upload, account, search-input collection or user-input analytics events. Published pages include Google Analytics4,Google Tag Manager,Cloudflare WebAnalytics,GoogleAdSense and the shared book advertisement. Those services may receive ordinary page/network/device information under their own policies. Local preview hosts block external analytics and ad requests. No user-provided document text or credentials are transmitted by this app.</p><p><a href="'+BASE+'">United States legal texts</a> · <a href="'+BASE+'license/">Source and reuse</a></p></article>'
pages['privacy/index.html']=page('Privacy',BASE+'privacy/','en',privacy)
for n,h in pages.items():put(n,h.encode())
def canonical(n):return BASE+('' if n=='index.html' else n[:-10] if n.endswith('/index.html') else n)
def sitemap(urls):return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>'+escape(u)+'</loc></url>\n' for u in urls)+'</urlset>\n').encode()
urls=[canonical(n) for n in pages];assert len(urls)==len(set(urls))==2984;put('sitemap.xml',sitemap(urls))
fixed=[d['canonicalUrl'] for d in docs]+[BASE+REL+p for p,_ in languages.values()]+[BASE+REL+'license/'];assert len(fixed)==len(set(fixed))==2978;put(REL+'sitemap.xml',sitemap(fixed))
counts={'distinctCodeSections':2973,'distinctSourceIdentifiers':2973,'sourceSnapshotRecords':2973,'sourceTitlePackages':1,'codeTitlePackages':1,'appendixPackages':0,'compiledActSections':0,'federalCourtRules':0,'localNormativeBodyDocuments':2973,'sourceExcerptDocuments':0,'tableExcerptDocuments':0,'figureExcerptDocuments':0,'localLawDocuments':2973,'localHtmlPages':2984,'sitemapUrls':2984,'immutableReleaseSitemapURLs':2978,'sourcePositionOmissions':5877}
pub={'schemaVersion':1,'repository':'world-law-us-08','country':'US','asOf':r['asOf'],'counts':counts,'immutableReleaseDirectories':[{'base':BASE+REL,'sitemapURL':BASE+REL+'sitemap.xml','directoryHTMLPaths':{k:REL+p+'index.html' for k,(p,_) in languages.items()},'sourceSnapshots':2973,'codeSectionSnapshots':2973,'compiledActSections':0,'federalCourtRules':0,'sitemapURLs':2978}],'sourceFamily':c['sourceFamily'],'sourceScope':r['sourceReuseScope'],'humanLegalReview':False,'currentLegalForceCertified':False,'allUserRequiredPublisherIntegrations':True,'rawArchivePublished':False,'expandedXMLPublished':False}
for n in ['publication.json','publisher-status.json','collection-scope.json']:save(n,pub)
save('site-manifest.json',{'repository':'world-law-us-08','pages':{n:sha(h) for n,h in pages.items()},'counts':counts})
files=[p for p in R.rglob('*') if p.is_file() and '.git' not in p.parts];sizes=[p.stat().st_size for p in files];assert sum(sizes)<700000000 and max(sizes)<95000000
print(json.dumps({'builtHTML':2984,'sourceSnapshots':2973,'fixedSitemapURLs':2978,'candidateBytes':sum(sizes),'largestFileBytes':max(sizes),'oldRepositoriesChanged':False,'machineTranslatedBodies':0}),flush=True)
