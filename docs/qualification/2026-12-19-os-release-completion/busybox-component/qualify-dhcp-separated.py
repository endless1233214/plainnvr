from pathlib import Path
import subprocess,json,os,time,signal,hashlib,shutil,ipaddress
Q=Path('/qa');results=[]
def run(args):return subprocess.check_output(args,text=True,stderr=subprocess.STDOUT,timeout=15)
def save(complete=False,error=None):
 (Q/'dhcp-results.json').write_text(json.dumps({'complete':complete,'all_passed':complete and not error,'results':results,'error':error,'scope':'Normal valid dnsmasq leases and explicit renewal in separate child/server and container/client network namespaces with private veth pair; no malformed/flood/reproduction traffic'},indent=2)+'\n')
def wait_event(event,deadline=20):
 until=time.monotonic()+deadline
 while time.monotonic()<until:
  if (Q/'events.jsonl').exists():
   events=[json.loads(x) for x in (Q/'events.jsonl').read_text().splitlines() if x]
   if any(x['event']==event for x in events):return events
  time.sleep(.1)
 raise AssertionError('Timed out waiting for '+event)
# Namespaces must have no external interface before synthetic links are created.
links=json.loads(run(['ip','-json','link','show']));assert {x['ifname'] for x in links}=={'lo'},links
run(['ip','link','set','lo','up']);run(['ip','link','add','pnvr-c','type','veth','peer','name','pnvr-s']);run(['ip','link','set','pnvr-c','up'])
server_ns=subprocess.Popen(['unshare','--net','sleep','600']);time.sleep(.2);assert server_ns.poll() is None
ns=['nsenter','-t',str(server_ns.pid),'-n'];run(['ip','link','set','pnvr-s','netns',str(server_ns.pid)]);run(ns+['ip','link','set','lo','up']);run(ns+['ip','link','set','pnvr-s','up'])
run(ns+['ip','addr','add','10.73.0.1/24','dev','pnvr-s']);run(ns+['ip','-6','addr','add','fd00:73::1/64','dev','pnvr-s','nodad']);run(ns+['ip','-6','addr','add','fe80::73:1/64','dev','pnvr-s','nodad']);run(['ip','-6','addr','add','fe80::73:2/64','dev','pnvr-c','nodad'])
(Q/'callback.py').write_text('''#!/usr/bin/python3
from pathlib import Path
import os,sys,json,ipaddress,subprocess
assert os.environ['interface']=='pnvr-c'
event=sys.argv[1]
if event in ('bound','renew'):
 if os.environ.get('ip'):
  a=ipaddress.ip_address(os.environ['ip']);assert a in ipaddress.ip_network('10.73.0.0/24')
  subprocess.run(['ip','addr','replace',str(a)+'/24','dev','pnvr-c'],check=True)
 if os.environ.get('ipv6'):
  a=ipaddress.ip_address(os.environ['ipv6']);assert a in ipaddress.ip_network('fd00:73::/64')
  subprocess.run(['ip','-6','addr','replace',str(a)+'/128','dev','pnvr-c','nodad'],check=True)
record={'event':event,**{k:os.environ[k] for k in ['interface','ip','ipv6','lease','subnet','router','dns'] if k in os.environ}}
with Path('/qa/events.jsonl').open('a') as f:f.write(json.dumps(record)+'\\n')
''');os.chmod(Q/'callback.py',0o755)
server_log=(Q/'dnsmasq.log').open('w');server=subprocess.Popen(ns+['dnsmasq','--keep-in-foreground','--port=0','--no-resolv','--no-hosts','--no-ping','--bind-interfaces','--interface=pnvr-s','--except-interface=lo','--dhcp-authoritative','--log-dhcp','--log-facility=-','--enable-ra','--dhcp-range=10.73.0.100,10.73.0.150,255.255.255.0,2m','--dhcp-range=fd00:73::100,fd00:73::1ff,64,2m','--dhcp-leasefile=/qa/dnsmasq.leases','--pid-file=/qa/dnsmasq.pid'],stdout=server_log,stderr=subprocess.STDOUT)
client=None
try:
 time.sleep(1);assert server.poll() is None,(Q/'dnsmasq.log').read_text()
 for flavor,prefix,suffix in [('deb','busybox_','.deb'),('udeb','busybox-udeb_','.udeb'),('static','busybox-static_','.deb')]:
  package=next(p for p in Path('/packages').iterdir() if p.name.startswith(prefix) and p.suffix==suffix);extract=Q/('extract-'+flavor);extract.mkdir();run(['dpkg-deb','-x',str(package),str(extract)]);bb=next(p for p in extract.rglob('busybox') if p.is_file() and not p.is_symlink())
  for app,kind in [('udhcpc','IPv4'),('udhcpc6','IPv6')]:
   events=Q/'events.jsonl'
   if events.exists():events.unlink()
   logpath=Q/(flavor+'-'+app+'.log');log=logpath.open('w');client=subprocess.Popen([str(bb),app,'-i','pnvr-c','-f','-n','-t','3','-T','2','-s',str(Q/'callback.py')],stdout=log,stderr=subprocess.STDOUT)
   bound=wait_event('bound');assert client.poll() is None,logpath.read_text();time.sleep(.3);client.send_signal(signal.SIGUSR1);renewed=wait_event('renew');assert client.poll() is None,logpath.read_text()
   bound_record=next(x for x in bound if x['event']=='bound');renew_record=next(x for x in renewed if x['event']=='renew');key='ip' if kind=='IPv4' else 'ipv6';assert bound_record[key]==renew_record[key]
   record={'variant':flavor,'protocol':kind,'bound':bound_record,'renewed':renew_record,'package_sha256':hashlib.sha256(package.read_bytes()).hexdigest(),'pass':True};results.append(record);save();print(flavor,kind,'BOUND_AND_RENEW_PASS',flush=True)
   client.send_signal(signal.SIGUSR2);time.sleep(.3);client.terminate();client.wait(timeout=5);client=None;log.close();shutil.copyfile(events,Q/(flavor+'-'+app+'-events.jsonl'))
 save(True);print('ALL_DHCP_ORDINARY_CHECKS_PASSED',flush=True)
except Exception as e:
 save(False,repr(e));raise
finally:
 if client and client.poll() is None:client.terminate();client.wait(timeout=5)
 server.terminate();server.wait(timeout=5);server_log.close();run(['ip','link','del','pnvr-c']);server_ns.terminate();server_ns.wait(timeout=5)
