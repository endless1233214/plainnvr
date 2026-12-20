from pathlib import Path
import subprocess,hashlib,json,tempfile,tarfile,io,os,threading,http.server,socket,re,shutil,time
ROOT=Path('/qa');results=json.loads((ROOT/'ordinary-results.json').read_text())['results'] if os.environ.get('RESUME_DEB_AFTER_FAT') else []
def run(args,**kw):
 r=subprocess.run([str(x) for x in args],capture_output=True,timeout=20,**kw)
 if r.returncode:raise AssertionError((list(map(str,args)),r.returncode,r.stderr.decode(errors='replace')[-1000:]))
 return r.stdout

def passed(flavor,case,**extra):results.append({'variant':flavor,'case':case,'pass':True,**extra});print(flavor,case,'PASS',flush=True);save()
def save(complete=False): (ROOT/'ordinary-results.json').write_text(json.dumps({'results':results,'complete':complete,'all_passed':complete,'limits':['No vulnerability reproductions, malformed inputs or stress','DHCP client compilation/help only; no wire handshake claim','No TFTP/TLS fallback/CPIO-target/volume-overflow/dpkg-deb-link finding clearance']},indent=2)+'\n')
class Handler(http.server.BaseHTTPRequestHandler):
 def do_GET(self):
  self.send_response(200);self.send_header('Content-Length',str(len(b'ordinary camera metadata\n')));self.end_headers();self.wfile.write(b'ordinary camera metadata\n')
 def log_message(self,*args):pass
class FTP:
 def __init__(self,data):
  self.data=data;self.listener=socket.socket();self.listener.bind(('127.0.0.1',0));self.listener.listen();self.listener.settimeout(10);self.port=self.listener.getsockname()[1];self.error=None;self.commands=[]
  self.thread=threading.Thread(target=self.serve,daemon=True);self.thread.start()
 def serve(self):
  passive=None
  try:
   conn,_=self.listener.accept();conn.settimeout(10);f=conn.makefile('rwb',buffering=0);f.write(b'220 Synthetic ordinary FTP\r\n');offset=0
   while True:
    line=f.readline()
    if not line:break
    cmd,_,arg=line.decode().strip().partition(' ');self.commands.append(cmd)
    if cmd=='USER':f.write(b'331 Password required\r\n')
    elif cmd=='PASS':f.write(b'230 Logged in\r\n')
    elif cmd=='TYPE':f.write(b'200 Binary\r\n')
    elif cmd=='SIZE':f.write(f'213 {len(self.data)}\r\n'.encode())
    elif cmd in ('EPSV','PASV'):
     passive=socket.socket();passive.bind(('127.0.0.1',0));passive.listen();passive.settimeout(10);port=passive.getsockname()[1]
     f.write((f'229 Entering Extended Passive Mode (|||{port}|)\r\n' if cmd=='EPSV' else f'227 Entering Passive Mode (127,0,0,1,{port//256},{port%256})\r\n').encode())
    elif cmd=='REST':offset=int(arg);assert 0<=offset<len(self.data);f.write(b'350 Resume accepted\r\n')
    elif cmd=='RETR':
     f.write(b'150 Opening data\r\n');d,_=passive.accept();d.sendall(self.data[offset:]);d.close();passive.close();passive=None;f.write(b'226 Transfer complete\r\n')
    elif cmd=='QUIT':f.write(b'221 Bye\r\n');break
    else:raise AssertionError(cmd)
   f.close();conn.close()
  except Exception as e:self.error=repr(e)
  finally:
   if passive:passive.close()
   self.listener.close()
 def finish(self):
  self.thread.join(12);assert not self.thread.is_alive();assert self.error is None,self.error

def archive(path,extra=None):
 with tarfile.open(path,'w',format=tarfile.USTAR_FORMAT) as t:
  d=tarfile.TarInfo('data');d.type=tarfile.DIRTYPE;d.mode=0o755;t.addfile(d)
  f=tarfile.TarInfo('data/recording.txt');body=b'ordinary synthetic recording\n';f.size=len(body);f.mode=0o644;t.addfile(f,io.BytesIO(body))
  h=tarfile.TarInfo('data/recording-copy.txt');h.type=tarfile.LNKTYPE;h.linkname='data/recording.txt';t.addfile(h)
  l=tarfile.TarInfo('data/recording-link');l.type=tarfile.SYMTYPE;l.linkname='recording.txt';t.addfile(l)
  if extra=='hardlink-to-symlink':
   h=tarfile.TarInfo('data/hardlink-to-link');h.type=tarfile.LNKTYPE;h.linkname='data/recording-link';t.addfile(h)
  if extra in ('symlink-directory','hardlink-in-symlink-directory'):
   l=tarfile.TarInfo('alias');l.type=tarfile.SYMTYPE;l.linkname='data';t.addfile(l)
   f=tarfile.TarInfo('alias/additional.txt');f.size=4;t.addfile(f,io.BytesIO(b'more'))
   if extra=='hardlink-in-symlink-directory':
    h=tarfile.TarInfo('alias/linked-recording');h.type=tarfile.LNKTYPE;h.linkname='data/recording.txt';t.addfile(h)

def builddeb(root,name,description):
 d=root/name;(d/'DEBIAN').mkdir(parents=True);(d/'usr/share/plainnvr-fixtures').mkdir(parents=True)
 (d/'DEBIAN/control').write_text(f'Package: {name}\nVersion: 1.0\nArchitecture: all\nMaintainer: Fixture <fixture@example.invalid>\nDescription: {description}\n ordinary continuation\n')
 (d/'usr/share/plainnvr-fixtures'/name).write_text(name+'\n');target=root/(name+'.deb');run(['dpkg-deb','-Zgzip','--build','--root-owner-group',d,target]);return target

for flavor,prefix in [('deb','busybox_'),('udeb','busybox-udeb_'),('static','busybox-static_')]:
 package=next(p for p in Path('/build/output').iterdir() if p.name.startswith(prefix) and p.suffix==('.udeb' if flavor=='udeb' else '.deb'))
 with tempfile.TemporaryDirectory(prefix='busybox-'+flavor+'-',dir=ROOT) as temp:
  temp=Path(temp);extract=temp/'extract';run(['dpkg-deb','-x',package,extract]);bb=next(p for p in extract.rglob('busybox') if p.is_file() and not p.is_symlink())
  apps=set(run([bb,'--list']).decode().splitlines());initial=not(flavor=='deb' and os.environ.get('RESUME_DEB_AFTER_FAT'))
  if initial:passed(flavor,'binary identity',package_sha256=hashlib.sha256(package.read_bytes()).hexdigest(),binary_sha256=hashlib.sha256(bb.read_bytes()).hexdigest(),applet_count=len(apps))
  if initial:
   script='f() { if [ "$1" -gt 0 ]; then f "$(( $1 - 1 ))"; else printf done; fi; }; f 4; v="alpha:beta"; IFS=:; set -- $v; printf " %s %s\\n" "$1" "$2"'
   assert run([bb,'ash','-c',script])==b'done alpha beta\n';passed(flavor,'ordinary ash functions and field splitting')
   awk='function sum(n) { return n ? n+sum(n-1) : 0 } BEGIN { s="camera-camera"; gsub(/camera/,"view",s); print s, sum(5) }'
   assert run([bb,'awk',awk])==b'view-view 15\n';passed(flavor,'ordinary awk substitution and bounded calls')
   for kind in ['ordinary','symlink-directory','hardlink-to-symlink','hardlink-in-symlink-directory']:
    ar=temp/(kind+'.tar');archive(ar,None if kind=='ordinary' else kind);target=temp/kind;target.mkdir();r=subprocess.run([str(bb),'tar','-xf',str(ar),'-C',str(target)],capture_output=True,timeout=10)
    if kind=='hardlink-in-symlink-directory':
     assert r.returncode!=0 and not (target/'data/linked-recording').exists(),r.stderr
     passed(flavor,'documented hardlink destination symlink-directory refusal',returncode=r.returncode)
    else:
     assert r.returncode==0,r.stderr;assert (target/'data/recording.txt').read_bytes()==b'ordinary synthetic recording\n';assert os.stat(target/'data/recording.txt').st_ino==os.stat(target/'data/recording-copy.txt').st_ino;assert os.readlink(target/'data/recording-link')=='recording.txt'
     if kind=='symlink-directory':assert (target/'data/additional.txt').read_bytes()==b'more'
     if kind=='hardlink-to-symlink':assert (target/'data/hardlink-to-link').is_symlink() and os.lstat(target/'data/hardlink-to-link').st_ino==os.lstat(target/'data/recording-link').st_ino
     passed(flavor,'ordinary tar '+kind)
   assert b'data/recording.txt' in run([bb,'tar','-tf',temp/'ordinary.tar']);passed(flavor,'ordinary archive listing')
   if 'cpio' in apps:
    source=temp/'cpio-source';source.mkdir();(source/'recording').write_text('valid recording\n');os.link(source/'recording',source/'copy');os.symlink('recording',source/'link')
    data=run([bb,'cpio','-o','-H','newc'],cwd=source,input=b'recording\ncopy\nlink\n');target=temp/'cpio-target';target.mkdir();run([bb,'cpio','-id'],cwd=target,input=data);assert (target/'recording').read_text()=='valid recording\n';assert os.stat(target/'recording').st_ino==os.stat(target/'copy').st_ino;passed(flavor,'ordinary cpio files and internal links')
   if 'wget' in apps:
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
    assert run([bb,'wget','-q','-T','5','-O','-',f'http://127.0.0.1:{server.server_port}/camera'])==b'ordinary camera metadata\n';server.shutdown();server.server_close();passed(flavor,'ordinary loopback HTTP download and timeout option')
    payload=b'ordinary-video-metadata\n'*64
    for resume in [False,True]:
     ftp=FTP(payload);target=temp/('resume.bin' if resume else 'download.bin')
     if resume:target.write_bytes(payload[:64])
     cmd=[bb,'wget','-q','-T','5','-O',target]
     if resume:cmd+=['-c']
     run(cmd+[f'ftp://fixture:fixture@127.0.0.1:{ftp.port}/sample.bin']);ftp.finish();assert target.read_bytes()==payload;passed(flavor,'ordinary loopback FTP '+('resume' if resume else 'download'),commands=ftp.commands)
  if 'blkid' in apps and not any(x['variant']==flavor and x['case']=='ordinary ROMFS label probe' for x in results):
   if initial:
    fat=temp/'ordinary-fat.img';fat.write_bytes(b'');os.truncate(fat,8*1024*1024);run(['mkfs.vfat','-n','PNVRFIXTURE',fat]);assert b'PNVRFIXTURE' in run([bb,'blkid',fat]);passed(flavor,'ordinary FAT label probe')
   rom=temp/'romfs.img';rdir=temp/'romfs-source';rdir.mkdir();(rdir/'recording').write_text('ordinary');run(['genromfs','-d',rdir,'-f',rom,'-V','PNVRROM']);os.truncate(rom,2*1024*1024);assert b'PNVRROM' in run([bb,'blkid',rom]);passed(flavor,'ordinary ROMFS label probe')
  if 'dpkg-deb' in apps:
   packages=temp/'packages';packages.mkdir();debs=[builddeb(packages,'pnvr-fixture-'+n,desc) for n,desc in [('a','longer ordinary package description for preservation'),('b','short'),('keep','preserved')]]
   chroot=temp/'chroot';(chroot/'bin').mkdir(parents=True);shutil.copyfile(bb,chroot/'bin/busybox');os.chmod(chroot/'bin/busybox',0o755)
   linked=subprocess.run(['ldd',str(bb)],capture_output=True,text=True)
   for path in re.findall(r'(/[A-Za-z0-9_./+-]+)',linked.stdout):
    src=Path(path)
    if src.is_file():target=chroot/path.lstrip('/');target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,target)
   (chroot/'tmp').mkdir();(chroot/'var/lib/dpkg/info').mkdir(parents=True);(chroot/'var/lib/dpkg/status').write_text('');(chroot/'etc').mkdir();(chroot/'etc/passwd').write_text('root:x:0:0:root:/root:/bin/sh\n');(chroot/'etc/group').write_text('root:x:0:\n')
   for deb in debs:shutil.copyfile(deb,chroot/'tmp'/deb.name)
   run(['chroot',chroot,'/bin/busybox','dpkg','-i']+['/tmp/'+x.name for x in debs]);run(['chroot',chroot,'/bin/busybox','dpkg','-r','pnvr-fixture-a','pnvr-fixture-b'])
   status=(chroot/'var/lib/dpkg/status').read_text();assert 'Package: pnvr-fixture-keep' in status and (chroot/'usr/share/plainnvr-fixtures/pnvr-fixture-keep').read_text()=='pnvr-fixture-keep\n';assert not (chroot/'usr/share/plainnvr-fixtures/pnvr-fixture-a').exists();assert not (chroot/'usr/share/plainnvr-fixtures/pnvr-fixture-b').exists();passed(flavor,'ordinary dpkg install and two-package removal preserves third')
  for app in ['udhcpc','udhcpc6']:
   if app in apps:
    r=subprocess.run([str(bb),app,'--help'],capture_output=True,timeout=5);assert b'Usage:' in r.stderr+r.stdout;passed(flavor,app+' help only; no network execution')
  save()
save(True)
print('ALL_ORDINARY_CHECKS_PASSED',flush=True)
