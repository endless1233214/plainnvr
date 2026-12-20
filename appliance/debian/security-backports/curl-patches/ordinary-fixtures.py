"""Local valid-data HTTP/TLS fixtures; no external endpoints or failure payloads."""
import base64,http.server,pathlib,ssl,subprocess,sys,threading,socket,select
p=pathlib.Path(sys.argv[2]);p.mkdir(mode=0o700,parents=True,exist_ok=False)
def run(*args):subprocess.run(args,cwd=p,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
run('openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','2','-subj','/CN=Disposable PlainNVR Fixture CA','-keyout','ca.key','-out','ca.pem')
for name,cn,usage in [('server','localhost','serverAuth'),('client-one','fixture-one','clientAuth'),('client-two','fixture-two','clientAuth')]:
 run('openssl','req','-newkey','rsa:2048','-nodes','-subj','/CN='+cn,'-keyout',name+'.key','-out',name+'.csr')
 extension='basicConstraints=CA:FALSE\nextendedKeyUsage='+usage+'\n'+('subjectAltName=DNS:localhost\n' if name=='server' else '')
 (p/(name+'.ext')).write_text(extension)
 run('openssl','x509','-req','-in',name+'.csr','-CA','ca.pem','-CAkey','ca.key','-CAcreateserial','-days','2','-extfile',name+'.ext','-out',name+'.pem')
for key in p.glob('*.key'):key.chmod(0o600)
(p/'netrc').write_text('machine 127.0.0.1 login ordinary password fixture\n');(p/'netrc').chmod(0o600)
(p/'ordinary.txt').write_text('ordinary local file\n')
class Handler(http.server.BaseHTTPRequestHandler):
 protocol_version='HTTP/1.1'
 def log_message(self,*args):pass
 def reply(self,body,status=200,headers=()):
  self.send_response(status)
  for k,v in headers:self.send_header(k,v)
  self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def do_GET(self):
  if self.path=='/redirect':return self.reply(b'',302,[('Location','/plain')])
  if self.path=='/range':return self.reply(b'0123',206,[('Content-Range','bytes 0-3/10')])
  if self.path=='/auth':
   expected='Basic '+base64.b64encode(b'ordinary:fixture').decode()
   if self.headers.get('Authorization')!=expected:return self.reply(b'',401,[('WWW-Authenticate','Basic realm="fixture"')])
   return self.reply(b'matching identity\n')
  if self.path=='/identity':
   subject=dict(item for seq in self.connection.getpeercert()['subject'] for item in seq)
   return self.reply((subject['commonName']+'\n').encode())
  self.reply(b'ordinary fixture\n')
 def do_POST(self):self.reply(self.rfile.read(int(self.headers['Content-Length'])))
servers=[]
for mode in ['http','https','mtls']:
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
 if mode!='http':
  ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(p/'server.pem',p/'server.key')
  if mode=='mtls':ctx.verify_mode=ssl.CERT_REQUIRED;ctx.load_verify_locations(p/'ca.pem')
  server.socket=ctx.wrap_socket(server.socket,server_side=True)
 threading.Thread(target=server.serve_forever,daemon=True).start();servers.append(server)
class Proxy(http.server.BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_CONNECT(self):
  assert self.path=='localhost:'+str(servers[1].server_port)
  with socket.create_connection(('127.0.0.1',servers[1].server_port),timeout=10) as upstream:
   self.send_response(200);self.end_headers()
   peers=[self.connection,upstream]
   while True:
    ready,_,_=select.select(peers,[],[],10)
    if not ready:return
    for peer in ready:
     data=peer.recv(16384)
     if not data:return
     (upstream if peer is self.connection else self.connection).sendall(data)
proxy=http.server.ThreadingHTTPServer(('127.0.0.1',0),Proxy)
threading.Thread(target=proxy.serve_forever,daemon=True).start()
try:
 args=[sys.argv[1],'http://127.0.0.1:'+str(servers[0].server_port),'https://localhost:'+str(servers[1].server_port),'https://localhost:'+str(servers[2].server_port),str(p),'http://127.0.0.1:'+str(proxy.server_port)]
 subprocess.run(args,check=True)
finally:
 for s in servers+[proxy]:s.shutdown();s.server_close()
print('TLS_FIXTURE_KEYS_PRIVATE_AND_DISPOSABLE; NO PRODUCTION TRUST CHANGES')
