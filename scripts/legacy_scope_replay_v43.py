"""Replay the byte-unchanged predecessor validator in its exact reconstructed archived scope."""
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone
import base64,hashlib,json,os,shutil,subprocess,sys,tempfile
def sha(b):return hashlib.sha256(b).hexdigest()
def run_previous_public_assertions(root,release,archivepath):
 root=Path(root).resolve();manifestraw=(root/release['previousFullManifestPath']).read_bytes();snapshotraw=(root/release['previousMutableSnapshotPath']).read_bytes();protectedraw=(root/release['protectedManifestPath']).read_bytes()
 assert sha(manifestraw)==release['previousFullManifestSha256'] and sha(snapshotraw)==release['previousMutableSnapshotSha256'] and sha(protectedraw)==release['protectedManifestSha256']
 manifest=json.loads(manifestraw);snapshot=json.loads(snapshotraw);protected=json.loads(protectedraw)['files'];files=manifest['files'];assert len(files)==5982 and len(protected)==5964 and snapshot['previousCommit']==manifest['previousCommit']==release['previousRepositoryCommit']
 assert sha((root/release['previousValidatorScript']).read_bytes())==release['previousValidatorSha256']
 assert sha((root/release['previousBuilderScript']).read_bytes())==release['previousBuilderSha256']
 tempbase=Path(tempfile.gettempdir()).resolve();created=Path(tempfile.mkdtemp(prefix='NANA-law-us08-title42-previous-',dir=tempbase));scope=created.resolve()
 assert scope.parent==tempbase and scope.name.startswith('NANA-law-us08-title42-previous-') and scope!=tempbase and not created.is_symlink()
 try:
  for name,proof in files.items():
   rel=PurePosixPath(name);assert not rel.is_absolute() and '..' not in rel.parts and '\\' not in name
   if name in snapshot['filesBase64']:raw=base64.b64decode(snapshot['filesBase64'][name],validate=True)
   elif name in snapshot['aliases']:
    alias=PurePosixPath(snapshot['aliases'][name]);assert not alias.is_absolute() and '..' not in alias.parts;raw=(root/str(alias)).read_bytes()
   else:
    assert name in protected;raw=(root/name).read_bytes()
   assert len(raw)==proof['bytes'] and sha(raw)==proof['sha256'],name
   out=scope/name;assert out.resolve().is_relative_to(scope);out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(raw)
  assert sha((scope/'scripts/validate_site.py').read_bytes())==release['previousValidatorSha256'] and sha((scope/'scripts/build_site.py').read_bytes())==release['previousBuilderSha256']
  args=[sys.executable,'-B','-X','utf8',str(scope/'scripts/validate_site.py')]
  if archivepath is not None:args.append(str(Path(archivepath).resolve()))
  rtk=os.environ.get('NANA_RTK_EXECUTABLE')
  if rtk:assert Path(rtk).is_file();args=[rtk,'bypass',*args]
  started=datetime.now(timezone.utc).isoformat();p=subprocess.run(args,cwd=scope,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,text=True,encoding='utf-8')
  assert p.returncode==0,('Previous strict validator failed',p.returncode,p.stdout,p.stderr)
  result=json.loads(p.stdout);assert result['passed'] and result['htmlPages']==2984 and result['sourceSnapshots']==2973 and result['localLinks']==47692
  if archivepath is not None:assert result['rawOfficialSourcesReprojected']==2973 and result['retainedLeaves']==201939 and result['omissions']==5877 and result['actualPublicBodyCorruptionsRejected']==16
  result.update(replayedFromExactArchivedScope=True,archivedFilesReconstructed=5982,originalGuardUnmodified=True,previousCommit=release['previousRepositoryCommit'],nativeExitCode=p.returncode,startedAt=started,finishedAt=datetime.now(timezone.utc).isoformat())
  return result
 finally:
  # Delete only this newly created, verified private scratch tree.
  assert not created.is_symlink() and created.resolve()==scope and scope.parent==tempbase and scope.name.startswith('NANA-law-us08-title42-previous-') and scope!=tempbase
  shutil.rmtree(scope)
