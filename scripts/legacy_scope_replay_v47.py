"""Replay the unmodified five-archive predecessor validator in an exact temporary archived scope."""
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone
import base64,hashlib,json,os,shutil,subprocess,sys,tempfile
def sha(b):return hashlib.sha256(b).hexdigest()
def run_previous_public_assertions(root,release,archivepaths):
 root=Path(root).resolve();raws={key:(root/release[key+'Path']).read_bytes() for key in ['previousFullManifest','previousMutableSnapshot','protectedManifest']}
 for key,raw in raws.items():assert sha(raw)==release[key+'Sha256']
 files=json.loads(raws['previousFullManifest'])['files'];snapshot=json.loads(raws['previousMutableSnapshot']);protected=json.loads(raws['protectedManifest'])['files'];assert len(files)==11561 and len(protected)==11543 and snapshot['previousCommit']==release['previousRepositoryCommit']
 documents=sum((json.loads((root/n).read_bytes())['documents'] for n in snapshot['registryCatalogParts']),[]);registry={k:(documents if k=='documents' else snapshot['registryMetadata'][k]) for k in snapshot['registryKeyOrder']};registryraw=(json.dumps(registry,ensure_ascii=False,separators=(',',':'))+'\n').encode();assert sha(registryraw)==snapshot['registryExactBytesSHA256']
 tempbase=Path(tempfile.gettempdir()).resolve();created=Path(tempfile.mkdtemp(prefix='NANA-law-us08-title46-previous-',dir=tempbase));scope=created.resolve();assert scope.parent==tempbase and not created.is_symlink()
 try:
  hardlinked=copied=registrylinked=0;firstRegistry=None
  for name,proof in files.items():
   rel=PurePosixPath(name);assert not rel.is_absolute() and '..' not in rel.parts and '\\' not in name
   if name in snapshot['filesBase64']:raw=base64.b64decode(snapshot['filesBase64'][name],validate=True)
   elif name in snapshot['registryAliases']:raw=registryraw
   else:assert name in protected;raw=(root/name).read_bytes()
   assert sha(raw)==proof['sha256'] and len(raw)==proof['bytes'],name
   out=scope/name;assert out.resolve().is_relative_to(scope);out.parent.mkdir(parents=True,exist_ok=True)
   # The byte-unchanged predecessor and its descendants only validate/read this
   # scope. They write their own separately checked scratch scopes,never these
   # files;bytecode writes are disabled. Real public checkout files are not used.
   if name in protected:
    source=root/name;assert source.is_file() and not source.is_symlink()
    try:os.link(source,out);hardlinked+=1
    except OSError:out.write_bytes(raw);copied+=1
   elif name in snapshot['registryAliases'] and firstRegistry is not None:
    try:os.link(firstRegistry,out);registrylinked+=1
    except OSError:out.write_bytes(raw);copied+=1
   else:
    out.write_bytes(raw);copied+=1
    if name in snapshot['registryAliases']:firstRegistry=out
  args=[sys.executable,'-B','-X','utf8',str(scope/'scripts/validate_site.py')]
  if archivepaths is not None:assert len(archivepaths)==5;args.extend(str(Path(n).resolve()) for n in archivepaths)
  rtk=os.environ.get('NANA_RTK_EXECUTABLE')
  if rtk:args=[rtk,'bypass',*args]
  started=datetime.now(timezone.utc).isoformat();p=subprocess.run(args,cwd=scope,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,text=True,encoding='utf-8');assert p.returncode==0,('Unmodified prior native guard failed',p.returncode,p.stdout,p.stderr)
  result=json.loads(p.stdout);assert result['passed'] and result['htmlPages']==5758 and result['sourceSnapshots']==5722 and result['localLinks']==91982
  if archivepaths is not None:assert result['rawOfficialSourcesReprojected']==5722 and result['retainedLeaves']==317565 and result['omissions']==11319 and result['actualPublicBodyCorruptionsRejected']==91
  result.update(scratchProtectedHardlinks=hardlinked,scratchCopiedFiles=copied,scratchRegistryAliasesHardlinked=registrylinked,predecessorNativeExecutionUnmodified=True,replayedFromExactArchivedScope=True,archivedFilesReconstructed=11561,originalGuardUnmodified=True,previousCommit=release['previousRepositoryCommit'],nativeExitCode=p.returncode,startedAt=started,finishedAt=datetime.now(timezone.utc).isoformat());return result
 finally:
  assert not created.is_symlink() and created.resolve()==scope and scope.parent==tempbase and scope.name.startswith('NANA-law-us08-title46-previous-') and scope!=tempbase;shutil.rmtree(scope)
