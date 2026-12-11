"""TAAMS AI Studio — local-only API bridge, Python standard library."""
import argparse, json, os, secrets, subprocess, threading, time, urllib.request, urllib.error, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'Data'
TOKEN = secrets.token_urlsafe(32)
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
LOCK = threading.Lock()
GEN = threading.Lock()
VOICE = threading.Lock()
PORTS = (11435, 11434, 11436)
OLLAMA = None
OWN = None
LOG = None

def ollama(path, data=None, timeout=300, port=None):
    p = port or OLLAMA
    if p not in PORTS: raise RuntimeError('Ollama non connecté.')
    body = None if data is None else json.dumps(data).encode('utf-8')
    req = urllib.request.Request(f'http://127.0.0.1:{p}{path}', body, {'Content-Type':'application/json'})
    try:
        with OPENER.open(req, timeout=timeout) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'Ollama HTTP {e.code}: '+e.read(2000).decode('utf-8','replace')) from e
    except (OSError, ValueError) as e: raise RuntimeError(f'Ollama port {p}: {e}') from e

def find_engine(port=None):
    for p in ([port] if port else PORTS):
        try:
            if isinstance(ollama('/api/tags',timeout=2,port=p).get('models'),list): return p
        except RuntimeError: pass
    return None

def start_portable():
    global OWN, LOG
    exe = ROOT/'Engines'/'Ollama'/'ollama.exe'
    if not exe.is_file(): return None
    if find_engine(11436): raise RuntimeError('Port portable 11436 déjà utilisé. Fermez le serveur précédent.')
    (ROOT/'Models').mkdir(exist_ok=True)
    env = dict(os.environ, OLLAMA_HOST='127.0.0.1:11436', OLLAMA_MODELS=str(ROOT/'Models'), OLLAMA_NO_CLOUD='1', OLLAMA_CONTEXT_LENGTH='8192', OLLAMA_MAX_LOADED_MODELS='1')
    LOG = open(DATA/'ollama.log','ab')
    OWN = subprocess.Popen([str(exe),'serve'],cwd=exe.parent,env=env,stdout=LOG,stderr=subprocess.STDOUT)
    for _ in range(40):
        if OWN.poll() is not None: break
        if find_engine(11436): return 11436
        time.sleep(.5)
    raise RuntimeError('Moteur portable non démarré. Voir Data/ollama.log.')

def local_models():
    return [m for m in ollama('/api/tags',timeout=5).get('models',[]) if isinstance(m.get('name'),str) and ':cloud' not in m['name'].lower() and not m.get('remote_host') and not m.get('remote_model')]

def chat(d):
    model=d.get('model'); prompt=d.get('prompt',''); previous=d.get('history',[])
    if not isinstance(prompt,str) or not prompt.strip() or len(prompt)>40000: raise ValueError('Message vide ou trop long.')
    if not isinstance(previous,list): raise ValueError('Historique invalide.')
    messages=[{'role':'system','content':'Tu es un assistant utile. Réponds en français, sauf demande contraire.'}]
    for m in previous[-20:]:
        if isinstance(m,dict) and m.get('role') in ('user','assistant') and isinstance(m.get('content'),str): messages.append({'role':m['role'],'content':m['content'][:40000]})
    messages.append({'role':'user','content':prompt})
    ctx=int(d.get('ctx',8192)); temp=float(d.get('temperature',.5))
    if ctx not in (2048,4096,8192,16384,32768) or not 0<=temp<=2: raise ValueError('Paramètres invalides.')
    with GEN:
        if model not in [m['name'] for m in local_models()]: raise ValueError('Modèle local indisponible.')
        info=ollama('/api/show',{'model':model},timeout=10)
        if info.get('remote_host') or info.get('remote_model'): raise ValueError('Modèle distant refusé.')
        payload={'model':model,'messages':messages,'stream':False,'keep_alive':'2m','options':{'num_ctx':ctx,'temperature':temp,'num_predict':2048}}
        if 'thinking' in info.get('capabilities',[]): payload['think']=bool(d.get('think',False))
        start=time.monotonic(); r=ollama('/api/chat',payload); elapsed=time.monotonic()-start
        answer=r.get('message',{}).get('content','')
        if not answer: raise RuntimeError('Le modèle ne renvoie pas de texte. Essayez un autre modèle ou désactivez le raisonnement.')
    n=r.get('eval_count',0); ns=r.get('eval_duration',0)
    result={'model':model,'answer':answer,'seconds':round(elapsed,2),'tokens':n,'tps':round(n*1e9/ns,1) if ns else None,'time':time.strftime('%Y-%m-%d %H:%M:%S'),'prompt':prompt,'mode':d.get('mode','chat')}
    with LOCK:
        with (DATA/'history.jsonl').open('a',encoding='utf-8') as f: f.write(json.dumps(result,ensure_ascii=False)+'\n')
    return result

def speech(mode,text=''):
    if os.name!='nt': raise RuntimeError('La voix V1 nécessite Windows.')
    import base64
    # UTF-16LE encoded script; data is passed through stdin, not interpolated into code.
    if mode=='speak':
        script="""$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; try { $v=$s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.TwoLetterISOLanguageName -eq 'fr' } | Select-Object -First 1; if(-not $v){throw 'Aucune voix francaise System.Speech installee.'}; $s.SelectVoice($v.VoiceInfo.Name); $text=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::ReadLine())); $s.Speak($text) } finally { $s.Dispose() }"""
    else:
        script="""$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Speech; $i=[System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers() | Where-Object {$_.Culture.TwoLetterISOLanguageName -eq 'fr'} | Select-Object -First 1; if(-not $i){throw 'Reconnaissance vocale francaise Windows non installee.'}; $s=New-Object System.Speech.Recognition.SpeechRecognitionEngine -ArgumentList $i; try {$s.SetInputToDefaultAudioDevice(); $s.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar)); $r=$s.Recognize([TimeSpan]::FromSeconds(10)); if($r){[Console]::WriteLine([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($r.Text)))} } finally {$s.Dispose()}"""
    exe=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32'/'WindowsPowerShell'/'v1.0'/'powershell.exe'
    with VOICE:
        r=subprocess.run([str(exe),'-NoProfile','-NonInteractive','-EncodedCommand',base64.b64encode(script.encode('utf-16le')).decode()],input=base64.b64encode(text[:4000].encode()).decode()+'\n',capture_output=True,text=True,errors='replace',timeout=90,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if r.returncode: raise RuntimeError('Voix Windows indisponible : '+r.stderr[-800:])
    return {'text':base64.b64decode(r.stdout.strip()).decode('utf-8') if mode=='listen' and r.stdout.strip() else ''}

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,status,data,ctype='application/json; charset=utf-8'):
        b=json.dumps(data,ensure_ascii=False).encode() if not isinstance(data,bytes) else data
        self.send_response(status); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(b))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"); self.end_headers(); self.wfile.write(b)
    def valid_host(self): return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
    def authorized(self): return self.valid_host() and self.headers.get('X-TAAMS-Token')==TOKEN
    def do_GET(self):
        if not self.valid_host(): return self.reply(403,{'error':'Host interdit'})
        if self.path=='/': return self.reply(200,(ROOT/'web'/'index.html').read_text(encoding='utf-8').replace('__TOKEN__',TOKEN).encode(),'text/html; charset=utf-8')
        if self.path in ('/style.css','/app.js'):
            return self.reply(200,(ROOT/'web'/self.path[1:]).read_bytes(),'text/css' if self.path.endswith('css') else 'application/javascript')
        if not self.authorized(): return self.reply(403,{'error':'Accès refusé'})
        try:
            if self.path=='/api/models': return self.reply(200,{'port':OLLAMA,'models':local_models() if OLLAMA else [],'portable':OWN is not None})
            if self.path=='/api/history':
                f=DATA/'history.jsonl'
                with LOCK: rows=[json.loads(line) for line in f.read_text(encoding='utf-8').splitlines()[-100:]] if f.exists() else []
                return self.reply(200,{'rows':rows})
            self.reply(404,{'error':'Introuvable'})
        except Exception as e: self.reply(400,{'error':str(e)})
    def do_POST(self):
        global OLLAMA
        if not self.authorized() or self.headers.get('Origin') not in (None,f'http://127.0.0.1:{self.server.server_port}'): return self.reply(403,{'error':'Accès refusé'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=2000000: raise ValueError('Taille de requête invalide.')
            d=json.loads(self.rfile.read(n)); path=self.path
            if path=='/api/chat': result=chat(d)
            elif path=='/api/speak': result=speech('speak',d.get('text',''))
            elif path=='/api/listen': result=speech('listen')
            elif path=='/api/reconnect':
                with GEN: OLLAMA=find_engine(11436 if OWN else None)
                result={'port':OLLAMA}
            else: return self.reply(404,{'error':'Introuvable'})
            self.reply(200,result)
        except Exception as e: self.reply(400,{'error':str(e)})

def main():
    global OLLAMA
    p=argparse.ArgumentParser(); p.add_argument('--portable-engine',action='store_true'); p.add_argument('--no-browser',action='store_true'); p.add_argument('--port',type=int,default=0); a=p.parse_args()
    DATA.mkdir(exist_ok=True)
    try:
        OLLAMA=start_portable() if a.portable_engine else find_engine()
        if a.portable_engine and not OLLAMA: raise RuntimeError('Placez Ollama portable dans Engines/Ollama (voir README).')
        if not OLLAMA and not a.portable_engine: print('Ollama non détecté. Démarrez votre serveur puis cliquez Reconnecter.')
        server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler); url=f'http://127.0.0.1:{server.server_port}/'; print('TAAMS AI Studio : '+url+' — Ctrl+C pour arrêter.',flush=True)
        if not a.no_browser: webbrowser.open(url)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
        finally: server.server_close()
    finally:
        if OWN and OWN.poll() is None:
            OWN.terminate()
            try: OWN.wait(timeout=10)
            except subprocess.TimeoutExpired: OWN.kill(); OWN.wait()
        if LOG: LOG.close()
if __name__=='__main__': main()
