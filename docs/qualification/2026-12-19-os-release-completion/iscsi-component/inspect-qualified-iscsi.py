from pathlib import Path
import subprocess,hashlib,json,tarfile,io,tempfile
base=Path('/mnt/d/PlainNVR-024-release-completion-2026-12-19')
old=Path('/mnt/plainnvr-r26-browser-runtime/build/iso26/binary/pool-udeb/main/o/open-iscsi/open-iscsi-udeb_2.1.11-1+deb13u2_amd64.udeb')
new=Path('/mnt/plainnvr-chromium159-build/iscsi-maintenance/work/output/open-iscsi-udeb_2.1.11-1+deb13u2+plainnvr1_amd64.udeb')
sha=lambda b:hashlib.sha256(b).hexdigest()
def package(p):
 raw=subprocess.check_output(['dpkg-deb','--fsys-tarfile',str(p)])
 with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as t:
  files={m.name: {'sha256':sha(t.extractfile(m).read()),'mode':oct(m.mode),'size':m.size} for m in t if m.isfile()}
  links={m.name:m.linkname for m in t if m.issym()}
 return {'sha256':sha(p.read_bytes()),'metadata':subprocess.check_output(['dpkg-deb','-f',str(p),'Package','Version','Architecture','Depends'],text=True).strip(),'files':files,'links':links}
b,a=package(old),package(new)
assert set(b['files'])==set(a['files'])
assert b['links']==a['links']
old_deps=b['metadata'].split('Depends: ')[1]
new_deps=a['metadata'].split('Depends: ')[1]
assert old_deps.replace('libcrypto3-udeb (>= 3.5.5)','libcrypto3-udeb (>= 3.5.10)')==new_deps
crypto=Path('/mnt/plainnvr-r26-browser-runtime/build/iso26/binary/pool-udeb/main/o/openssl/libcrypto3-udeb_3.5.10-1~deb13u1_amd64.udeb')
assert sha(crypto.read_bytes())=='32f5f5658ea475bf115c457e331a462f10e453209c3388573c911d93707c41c6'
for path in b['files']:
 assert b['files'][path]['mode']==a['files'][path]['mode']
 if not path.endswith(('iscsiadm','iscsid','iscsistart','iscsi-iname','libopeniscsiusr.so.0.2.0')):
  assert b['files'][path]['sha256']==a['files'][path]['sha256']
with tempfile.TemporaryDirectory(prefix='iscsi-abi-',dir='/mnt/plainnvr-chromium159-build') as scratch:
 symbols=[]
 for label,p in [('old',old),('new',new)]:
  root=Path(scratch)/label
  subprocess.run(['dpkg-deb','-x',str(p),str(root)],check=True)
  lib=root/'usr/lib/x86_64-linux-gnu/libopeniscsiusr.so.0.2.0'
  raw=subprocess.check_output(['nm','-D','--defined-only',str(lib)],text=True)
  symbols.append(sorted(line.split()[1:] for line in raw.splitlines() if len(line.split())>=3))
 assert symbols[0]==symbols[1]
result={'old':b,'new':a,'file_names_modes_symlinks_unchanged':True,'dependency_delta':'libcrypto3-udeb minimum rises 3.5.5 to 3.5.10; existing exact wifi-security.lock pin and frozen offline package already 3.5.10-1~deb13u1; all other dependencies unchanged','existing_crypto_package_sha256':sha(crypto.read_bytes()),'config_and_installer_helpers_unchanged':True,'exported_symbols_unchanged':len(symbols[0]),'only_shipped_component':'open-iscsi-udeb; no root package or iscsiuio added','scope':'Ordinary exact-package compatibility; not installer boot, login or block-storage qualification.'}
(base/'iscsi-review/qualified-package-inspection.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('old','new')}))
