"""Replay the unmodified two-archive predecessor validator in an exact temporary archived scope."""
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone
import base64,hashlib,json,os,shutil,subprocess,sys,tempfile
def sha(b):return hashlib.sha256(b).hexdigest()
def run_previous_public_assertions(root,release,archivepaths):
 root=Path(root).resolve();raws={key:(root/release[key+'Path']).read_bytes() for key in ['previousFullManifest','previousMutableSnapshot','protectedManifest']}
 for key,raw in raws.items():assert sha(raw)==release[key+'Sha256']
 files=json.loads(raws['previousFullManifest'])['files'];snapshot=json.loads(raws['previousMutableSnapshot']);protected=json.loads(raws['protectedManifest'])['files'];assert len(files)==8344 and len(protected)==8326 and snapshot['previousCommit']==release['previousRepositoryCommit']
 documents=sum((json.loads((root/n).read_bytes())['documents'] for n in snapshot['registryCatalogParts']),[]);registry={k:(documents if k=='documents' else snapshot['registryMetadata'][k]) for k in snapshot['registryKeyOrder']};registryraw=(json.dumps(registry,ensure_ascii=False,separators=(',',':'))+'\n').encode();assert sha(registryraw)==snapshot['registryExactBytesSHA256']
 tempbase=Path(tempfile.gettempdir()).resolve();created=Path(tempfile.mkdtemp(prefix='NANA-law-us08-title43-previous-',dir=tempbase));scope=created.resolve();assert scope.parent==tempbase and not created.is_symlink()
 try:
  for name,proof in files.items():
   rel=PurePosixPath(name);assert not rel.is_absolute() and '..' not in rel.parts and '\\' not in name
   if name in snapshot['filesBase64']:raw=base64.b64decode(snapshot['filesBase64'][name],validate=True)
   elif name in snapshot['registryAliases']:raw=registryraw
   else:assert name in protected;raw=(root/name).read_bytes()
   assert sha(raw)==proof['sha256'] and len(raw)==proof['bytes'],name
   out=scope/name;assert out.resolve().is_relative_to(scope);out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(raw)
  args=[sys.executable,'-B','-X','utf8',str(scope/'scripts/validate_site.py')]
  if archivepaths is not None:assert len(archivepaths)==2;args.extend(str(Path(n).resolve()) for n in archivepaths)
  rtk=os.environ.get('NANA_RTK_EXECUTABLE')
  if rtk:args=[rtk,'bypass',*args]
  started=datetime.now(timezone.utc).isoformat();p=subprocess.run(args,cwd=scope,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,text=True,encoding='utf-8');assert p.returncode==0,('Unmodified prior native guard failed',p.returncode,p.stdout,p.stderr)
  result=json.loads(p.stdout);assert result['passed'] and result['htmlPages']==4161 and result['sourceSnapshots']==4145 and result['localLinks']==66504
  if archivepaths is not None:assert result['rawOfficialSourcesReprojected']==4145 and result['retainedLeaves']==242379 and result['omissions']==8085 and result['actualPublicBodyCorruptionsRejected']==32
  result.update(replayedFromExactArchivedScope=True,archivedFilesReconstructed=8344,originalGuardUnmodified=True,previousCommit=release['previousRepositoryCommit'],nativeExitCode=p.returncode,startedAt=started,finishedAt=datetime.now(timezone.utc).isoformat());return result
 finally:
  assert not created.is_symlink() and created.resolve()==scope and scope.parent==tempbase and scope.name.startswith('NANA-law-us08-title43-previous-') and scope!=tempbase;shutil.rmtree(scope)
