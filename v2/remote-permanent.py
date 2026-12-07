#!/usr/bin/env python3
"""Permanent remote bridge. All runtime processes are ordinary desktop-user processes.
Only the paired remote is accessible through a locally generated udev rule.
"""
import os, sys, time, re, subprocess as sp, json
from pathlib import Path
import xml.etree.ElementTree as ET

CODES={103:"Up",108:"Down",105:"Left",106:"Right",96:"Return",158:"Escape",172:"F7",139:"MENU",168:"F9",164:"F10",208:"F11"}
KODI={**{code:CODES[code] for code in (103,108,105,106,96,158)},**{code:"ctrl+shift+"+CODES[code] for code in (172,168,164,208)}}
TITLE="WORLD TV SYSTEM"
HERE=Path(__file__).resolve().parent
def capture():
    if os.geteuid()==0: raise SystemExit("Permanent capture must not run as root")
    identity=json.loads((HERE/"trial-config.json").read_text())["remote_identity"]
    import evdev, select
    nodes=[]
    deadline=time.monotonic()+30
    print("WAKE / press center on Fire TV remote",flush=True)
    while time.monotonic()<deadline:
        for path in evdev.list_devices():
            try:
                d=evdev.InputDevice(path)
                # PnP modalias and evdev vendor/product may differ. Identify by
                # the observed Amazon remote name and Bluetooth input bus.
                if re.fullmatch(r"Amazon Fire TV Remote(?: (?:Keyboard|Consumer Control))?",d.name.strip(),re.I):
                    print("DEVICE "+d.name+" bus="+hex(d.info.bustype)+" vendor="+hex(d.info.vendor)+" product="+hex(d.info.product),flush=True)
                    if d.info.bustype==5 and d.uniq.strip().lower()==identity.lower():
                        nodes.append(d)
                        continue
                d.close()
            except OSError: pass
        if nodes: break
        time.sleep(1)
    if not nodes: raise SystemExit("Paired remote not available; waiting for reconnect")
    if len(nodes)>1:
        ids={d.uniq for d in nodes}
        if len(ids)!=1 or not next(iter(ids)):
            for d in nodes: d.close()
            raise SystemExit("Multiple ambiguous remote devices; no grab")
    try:
        for d in nodes: d.grab()
        print("READY",flush=True)
        end=float("inf")
        last={}
        menu_down={}
        menu_sent=set()
        hold=1.0
        while time.monotonic()<end:
            ready,_,_=select.select(nodes,[],[],.08)
            for d in ready:
                for e in d.read():
                    if e.type!=evdev.ecodes.EV_KEY or e.code not in CODES: continue
                    now=time.monotonic()
                    if e.code==139:
                        ident=d.fd
                        if e.value==1 and ident not in menu_down:
                            menu_down[ident]=now
                            menu_sent.discard(ident)
                        elif e.value==0:
                            started=menu_down.pop(ident,None)
                            if started is not None and ident not in menu_sent:
                                print("MENU_LONG" if now-started>=hold else "MENU_SHORT",flush=True)
                            menu_sent.discard(ident)
                        continue
                    if e.value==1 or (e.value==2 and e.code in (103,108,105,106) and now-last.get(e.code,0)>.25):
                        last[e.code]=now
                        print(e.code,flush=True)
            now=time.monotonic()
            for ident,started in list(menu_down.items()):
                if ident not in menu_sent and now-started>=hold:
                    menu_sent.add(ident)
                    print("MENU_LONG",flush=True)
    finally:
        for d in nodes:
            try: d.ungrab()
            except OSError: pass
            d.close()
def load():
    if os.geteuid()==0: raise SystemExit("GUI must not run as root")
    import importlib.util
    spec=importlib.util.spec_from_file_location("worldtv",HERE/"worldtv-v2.py")
    m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.CFG=HERE/"trial-config.json"
    m.SCRIPT=Path(__file__).resolve()
    return m
def setup(subnet):
    m=load()
    if m.pids(): raise SystemExit("Close Kodi normally before setup")
    if not (HERE/"trial-config.json").exists():
        (HERE/"trial-config.json").write_text(json.dumps({"isolated_subnet":subnet,"ipv6_isolation_verified":False}))
    if not m.route_ok(m.config()): raise SystemExit("Isolated route not confirmed")
    p=m.repair_home()/".kodi/userdata/keymaps/zz-worldtv-remote81.xml"
    root=ET.Element("keymap")
    globalmap={"f7":"ActivateWindow(FavouritesBrowser)","f9":"noop","f10":"Mute","f11":"ActivateWindow(TVGuide)"}
    tv={**globalmap,"f9":"Number0"}
    # Refuse to override other custom keyboard F-key mappings.
    for old in p.parent.glob("*.xml"):
        if old==p: continue
        tree=ET.parse(old)
        for section in tree.getroot():
            for kb in section.findall("keyboard"):
                for key in kb:
                    if key.tag.lower() in {"up","down","left","right","return","enter","escape","backspace","delete"}:
                        print("Existing navigation:",old.name,section.tag,key.tag,key.get("mod",""),(key.text or "").strip())
        for kb in tree.iter("keyboard"):
            if any(x.tag.lower() in globalmap and {"ctrl","shift"}<=set(re.split(r"[, +]+",x.get("mod","").lower())) for x in kb):
                raise SystemExit("Existing custom F-key mapping: "+old.name+"; no change")
    for section,keys in (("global",globalmap),("FullscreenLiveTV",tv)):
        k=ET.SubElement(ET.SubElement(root,section),"keyboard")
        for key,action in keys.items(): ET.SubElement(k,key,{"mod":"ctrl,shift"}).text=action
    xml=ET.tostring(root,encoding="unicode")+"\n"
    m.owned_write(p,xml)
    print("Trial keymap added:",p.name)
    print("Launch repaired Kodi manually; no automatic startup")
def gui():
    m=load()
    print("Waiting for remote capture...",flush=True)
    menu=None
    for line in sys.stdin:
        line=line.strip()
        if line.startswith(("WAKE ","DEVICE ")):
            print(line,flush=True)
            continue
        if line=="READY":
            print("REMOTE READY / permanent",flush=True)
            continue
        if line=="MENU_LONG":
            if menu is None or menu.poll() is not None:
                menu=sp.Popen([sys.executable,str(Path(__file__).resolve()),"menu"],stdin=sp.DEVNULL)
            print("MENU_LONG / system menu",flush=True)
            continue
        if line=="MENU_SHORT":
            try:
                if menu is not None and menu.poll() is None:
                    print("MENU_SHORT / system menu active; ignored",flush=True)
                    continue
                w=sp.check_output(["xdotool","getactivewindow","getwindowname"],text=True,timeout=2).strip()
                if "kodi" in w.lower():
                    sp.run(["xdotool","key","--clearmodifiers","c"],timeout=2,check=True)
                    print("MENU_SHORT / Kodi context menu",flush=True)
                else:
                    print("MENU_SHORT / Kodi not focused; ignored",flush=True)
            except (OSError,sp.SubprocessError) as e:
                print("Context menu action failed:",type(e).__name__,flush=True)
            continue
        if not line.isdigit() or int(line) not in CODES: continue
        code=int(line)
        if code==139: continue
        try:
            w=sp.check_output(["xdotool","getactivewindow","getwindowname"],text=True,timeout=2).strip()
            if menu is not None and menu.poll() is None:
                if code not in (103,108,105,106,96,158): continue
                sp.run(["wmctrl","-a",TITLE],timeout=2)
                key=CODES[code]
            elif "kodi" in w.lower():
                key=KODI[code]
            else:
                if code==172:
                    if m.pids(): sp.run(["wmctrl","-a","Kodi"],timeout=2)
                    else:
                        sp.Popen([sys.executable,str(Path(__file__).resolve()),"start"],stdin=sp.DEVNULL)
                    continue
                if code not in (103,108,105,106,96,158): continue
                key=CODES[code]
            sp.run(["xdotool","key","--clearmodifiers",key],timeout=2,check=True)
            print("Remote",code,"->",key,flush=True)
        except (OSError,sp.SubprocessError,RuntimeError) as e:
            print("Action failed:",type(e).__name__,flush=True)
    if menu is not None and menu.poll() is None: menu.terminate()
    print("Capture ended; input restored until reconnect",flush=True)
def session():
    if os.geteuid()==0: raise SystemExit("Desktop user only")
    me=str(Path(__file__).resolve())
    # systemd supervises this process. Kodi is launched in a different unit.
    # If the remote sleeps/disconnects, the capture process is recreated.
    while True:
        try:
            check=sp.run(["xdotool","getdisplaygeometry"],capture_output=True,timeout=3)
            if check.returncode: raise SystemExit("X11 display unavailable")
        except sp.TimeoutExpired: raise SystemExit("X11 display unavailable")
        cap=sp.Popen([sys.executable,me,"capture"],stdout=sp.PIPE)
        try:
            gui_proc=sp.Popen([sys.executable,me,"gui"],stdin=cap.stdout)
            cap.stdout.close()
            try:
                while cap.poll() is None and gui_proc.poll() is None:
                    time.sleep(.5)
            finally:
                # Let the GUI see EOF and close any menu.
                if cap.poll() is None: cap.terminate()
                try: gui_proc.wait(timeout=4)
                except sp.TimeoutExpired:
                    gui_proc.terminate()
                    try: gui_proc.wait(timeout=2)
                    except sp.TimeoutExpired: gui_proc.kill(); gui_proc.wait()
        finally:
            if cap.poll() is None: cap.terminate()
            try: cap.wait(timeout=2)
            except sp.TimeoutExpired: cap.kill(); cap.wait()
        print("Remote reconnect loop",flush=True)
        time.sleep(2)
def main():
    a=sys.argv[1]
    if a=="capture": capture()
    elif a=="setup": setup(sys.argv[2])
    elif a=="gui": gui()
    elif a=="menu": load().menu()
    elif a=="restart": load().restart()
    elif a=="start": load().start()
    elif a=="session": session()
    else: raise SystemExit("Unknown action")
if __name__=="__main__": main()
