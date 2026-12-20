"""Minimal successful loopback FTP/TFTP peers, ordinary small text only."""
import socket,socketserver,struct,subprocess,sys,threading
BODY=b'ordinary protocol fixture\n'
received={}
class FTP(socketserver.StreamRequestHandler):
 def handle(self):
  passive=None
  def send(s):self.wfile.write((s+'\r\n').encode());self.wfile.flush()
  send('220 Ordinary fixture')
  while line:=self.rfile.readline():
   command,_,arg=line.decode().strip().partition(' ');command=command.upper()
   if command=='USER':send('331 Password required')
   elif command=='PASS':send('230 Logged in')
   elif command=='PWD':send('257 "/"')
   elif command=='TYPE':send('200 Type set')
   elif command=='EPSV':
    passive=socket.socket();passive.bind(('127.0.0.1',0));passive.listen(1);passive.settimeout(10);send('229 Entering Extended Passive Mode (|||'+str(passive.getsockname()[1])+'|)')
   elif command=='SIZE':send('213 '+str(len(BODY)))
   elif command in ('RETR','STOR'):
    send('150 Opening transfer');data,_=passive.accept();data.settimeout(10)
    with data:
     if command=='RETR':data.sendall(BODY)
     else:
      value=b''
      while part:=data.recv(1024):value+=part
      assert value==BODY;received['FTP']=True
    passive.close();passive=None;send('226 Transfer complete')
   elif command=='QUIT':send('221 Goodbye');break
   else:send('200 Command accepted')
  if passive:passive.close()
class TFTP(socketserver.BaseRequestHandler):
 def handle(self):
  request,_=self.request;op=struct.unpack('!H',request[:2])[0]
  with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as peer:
   peer.bind(('127.0.0.1',0));peer.settimeout(10)
   if op==1:
    peer.sendto(struct.pack('!HH',3,1)+BODY,self.client_address);reply,_=peer.recvfrom(2048);assert reply==struct.pack('!HH',4,1)
   elif op==2:
    peer.sendto(struct.pack('!HH',4,0),self.client_address);reply,_=peer.recvfrom(2048);assert reply==struct.pack('!HH',3,1)+BODY
    received['TFTP']=True;peer.sendto(struct.pack('!HH',4,1),self.client_address)
   else:raise AssertionError('Unexpected fixture request')
ftp=socketserver.ThreadingTCPServer(('127.0.0.1',0),FTP);tftp=socketserver.ThreadingUDPServer(('127.0.0.1',0),TFTP)
for s in (ftp,tftp):threading.Thread(target=s.serve_forever,daemon=True).start()
try:
 subprocess.run([sys.argv[1],'ftp://127.0.0.1:'+str(ftp.server_address[1])+'/ordinary.txt','tftp://127.0.0.1:'+str(tftp.server_address[1])+'/ordinary.txt'],check=True)
 assert received=={'FTP':True,'TFTP':True};print('ORDINARY_PROTOCOL_TRANSFERS_PASS')
finally:
 for s in (ftp,tftp):s.shutdown();s.server_close()
