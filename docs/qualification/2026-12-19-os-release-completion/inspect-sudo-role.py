import tarfile, hashlib, json, pathlib
archive=pathlib.Path('/mnt/plainnvr-r26-role-review/build/bundle26/content/rootfs.tar.gz')
exact={'usr/sbin/sudo_logsrvd','etc/sudo_logsrvd.conf','etc/sudoers','etc/sudoers.d/plainnvr-admin','etc/sudoers.d/zfs'}
result={'scope':'frozen revision 26 root payload; static startup scan, not live appliance state','files':{},'startup_references':[],'startup_links':[],'startup_files_scanned':0}
with tarfile.open(archive,mode='r|gz') as tar:
 for member in tar:
  name=member.name.removeprefix('./')
  startup=name.startswith(('etc/systemd/','usr/lib/systemd/','lib/systemd/','etc/init.d/','etc/rc','etc/cron','etc/supervisor'))
  if startup and member.issym() and ('sudo' in name or 'sudo' in member.linkname):
   result['startup_links'].append({'path':name,'target':member.linkname})
  if not member.isfile() or not (name in exact or startup): continue
  content=tar.extractfile(member).read()
  if name in exact:
   result['files'][name]={'sha256':hashlib.sha256(content).hexdigest(),'size':len(content)}
  if startup:
   result['startup_files_scanned']+=1
   if b'sudo_logsrvd' in content:
    result['startup_references'].append({'path':name,'sha256':hashlib.sha256(content).hexdigest()})
assert exact.issubset(result['files']),result['files']
pathlib.Path('/mnt/d/PlainNVR-024-release-completion-2026-12-19/sudo-role.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
