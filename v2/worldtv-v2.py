#!/usr/bin/env python3
"""WORLD TV V2 staged prototype for Linux Mint/Xfce. No changes on probe.
Read README before install. Never run as root. No network servers or secrets.
"""
import argparse, fcntl, ipaddress, json, os, re, shlex, shutil, signal
import subprocess as sp, sys, time
from pathlib import Path
import xml.etree.ElementTree as ET

HOME=Path.home()
BASE=HOME/".local/state/worldtv-v2"
PROFILE=HOME/".local/state/worldtv/play61-profile.txt"
WRAPPER=HOME/".local/bin/worldtv-kodi-trial61"
SCRIPT=HOME/".local/bin/worldtv-v2.py"
AUTOSTART=HOME/".config/autostart/worldtv-v2.desktop"
CFG=BASE/"config.json"
KEYFILE="zz-worldtv-v2.xml"
ADDON="service.worldtv.v2.startup"
def run(args, timeout=8):
    try:
        p=sp.run(args, capture_output=True,text=True,timeout=timeout)
        return p.returncode,p.stdout
    except (OSError,sp.TimeoutExpired): return 127,""
def out(args, timeout=8): return run(args,timeout)[1]
def require_user():
    if os.geteuid()==0: raise RuntimeError("Run as the regular desktop user")
def repair_home():
    p=Path(PROFILE.read_text().strip()).resolve()
    if HOME.resolve() not in p.parents or not (p/".kodi/userdata").is_dir() or p==HOME.resolve():
        raise RuntimeError("Repair profile missing or unsafe")
    return p
def config():
    c=json.loads(CFG.read_text())
    ipaddress.IPv4Network(c["isolated_subnet"])
    return c
def pids():
    result=[]
    for s in out(["pgrep","-u",str(os.getuid()),"-x","kodi.bin"]).split():
        if s.isdigit(): result.append(int(s))
    return result
def is_repair(pid):
    try:
        p=Path("/proc")/str(pid)
        env=(p/"environ").read_bytes().split(b"\0")
        return p.stat().st_uid==os.getuid() and (p/"comm").read_text().strip()=="kodi.bin" and os.fsencode("HOME="+str(repair_home())) in env
    except (OSError,RuntimeError): return False
def probe():
    print("=== WORLD TV V2 / job 73 / read only ===")
    print("session:",os.environ.get("XDG_SESSION_TYPE","unknown"))
    print("OS:",out(["lsb_release","-ds"]).strip())
    for name in ("nmcli","iw","rfkill","bluetoothctl","xev","xbindkeys","evtest","cec-client","python3","systemctl","wmctrl"):
        print(name, "available" if shutil.which(name) else "missing")
    try: import tkinter; print("tkinter available")
    except ImportError: print("tkinter missing")
    for line in out(["nmcli","-t","-f","TYPE,STATE","device","status"]).splitlines(): print("device:",line)
    print("Wi-Fi interfaces:",len(list(Path("/sys/class/ieee80211").glob("phy*"))))
    print("Bluetooth controllers:",len(list(Path("/sys/class/bluetooth").glob("hci*"))))
    for item in Path("/sys/class/rfkill").glob("rfkill*"):
        try: print("radio:",(item/"type").read_text().strip(),"soft:",(item/"soft").read_text().strip(),"hard:",(item/"hard").read_text().strip())
        except OSError: pass
    for line in out(["lspci","-nn"]).splitlines():
        if re.search("network controller|wireless|ethernet controller",line,re.I): print(line)
    print("Kodi:",out(["kodi","--version"],5).splitlines()[:1])
    try: print("repair profile present:",repair_home().is_dir(),"launcher:",os.access(WRAPPER,os.X_OK))
    except (OSError,RuntimeError): print("repair profile unavailable")
    print("Kodi processes:",len(pids()))
    print("suspend modes:",out(["cat","/sys/power/mem_sleep"]).strip())
    print("=== END / no settings changed ===")
def route_ok(c, wifi_only=False):
    # Route lookup sends no traffic. Router-side isolation must be separately verified.
    try:
        r=json.loads(out(["ip","-j","-4","route","get","1.1.1.1"]))[0]
        dev=r["dev"]; address=ipaddress.IPv4Address(r["prefsrc"])
        if address not in ipaddress.IPv4Network(c["isolated_subnet"]): return False
        if wifi_only and not (Path("/sys/class/net")/dev/"wireless").exists():
            if out(["nmcli","-g","GENERAL.TYPE","device","show",dev]).strip()!="wifi": return False
        # Fail closed if an IPv6 Internet route is present unless manually verified.
        if run(["ip","-6","route","get","2606:4700:4700::1111"])[0]==0 and not c.get("ipv6_isolation_verified",False): return False
        return True
    except (KeyError,ValueError,IndexError,OSError): return False
def spawn(args):
    return sp.Popen(args,stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True)
def start():
    c=config()
    for _ in range(45):
        if route_ok(c): break
        time.sleep(1)
    else: raise RuntimeError("Isolated network not ready; Kodi not started")
    if pids():
        if all(is_repair(p) for p in pids()): return
        raise RuntimeError("Another Kodi is running; not starting a duplicate")
    repair_home()
    if not os.access(WRAPPER,os.X_OK): raise RuntimeError("Repair launcher missing")
    if c.get("launch_via_systemd"):
        unit="worldtv-kodi-"+str(time.monotonic_ns())
        rc,_=run(["systemd-run","--user","--quiet","--collect","--unit="+unit,
                  "--property=Type=exec","--property=ExitType=cgroup",
                  str(WRAPPER),"fullscreen"],10)
        if rc: raise RuntimeError("Independent Kodi launch failed")
        print("Kodi launch requested:",unit,flush=True)
    else:
        spawn([str(WRAPPER),"fullscreen"])
def restart():
    old=pids()
    if any(not is_repair(p) for p in old): raise RuntimeError("Unknown Kodi process; no changes")
    for pid in old:
        if is_repair(pid):
            try: os.kill(pid,signal.SIGTERM)
            except ProcessLookupError: pass
    for _ in range(12):
        if not any(is_repair(p) for p in old): break
        time.sleep(1)
    for pid in old:
        if is_repair(pid):
            try: os.kill(pid,signal.SIGKILL)
            except ProcessLookupError: pass
    for _ in range(5):
        if not pids(): break
        time.sleep(1)
    if pids(): raise RuntimeError("Kodi has not stopped; no duplicate launched")
    start()
def force_stop():
    # Dedicated TV PC: match only the desktop user's kodi.bin.
    # pidfd prevents signalling a recycled PID. No automatic restart.
    require_user()
    targets=pids()
    if not targets:
        print("FORCE STOP: Kodi already stopped",flush=True)
        return
    for pid in targets:
        fd=None
        try:
            fd=os.pidfd_open(pid)
            proc=Path("/proc")/str(pid)
            if proc.stat().st_uid!=os.getuid() or (proc/"comm").read_text().strip()!="kodi.bin":
                continue
            signal.pidfd_send_signal(fd,signal.SIGKILL)
            print("FORCE STOP: SIGKILL sent to Kodi",pid,flush=True)
        except (ProcessLookupError,FileNotFoundError): pass
        finally:
            if fd is not None: os.close(fd)
    for _ in range(30):
        if not pids():
            print("FORCE STOP: no Kodi process remains",flush=True)
            return
        time.sleep(.1)
    raise RuntimeError("Kodi process still exists; not starting a duplicate")
def key_tag(parent,key,action):
    if re.fullmatch(r"0x[0-9a-fA-F]+|[0-9]+",key):
        node=ET.SubElement(parent,"key",{"id":key})
    elif re.fullmatch(r"[a-z][a-z0-9_]*",key):
        node=ET.SubElement(parent,key)
    else: raise ValueError("Invalid Kodi key: "+key)
    node.text=action
def keymap(c):
    root=ET.Element("keymap")
    keys=c["kodi_keys"]
    if len(set(keys.values()))!=len(keys): raise ValueError("Duplicate remote keys")
    actions={"up":"Up","down":"Down","left":"Left","right":"Right","ok":"Select","back":"Back","home":"ActivateWindow(FavouritesBrowser)","rewind":"Number0","play":"Mute","forward":"ActivateWindow(TVGuide)"}
    for section,changes in (("global",actions),("FullscreenLiveTV",{**actions,"up":"ChannelUp","down":"ChannelDown","left":"VolumeDown","right":"VolumeUp","ok":"ActivateWindow(PVROSDChannels)"})):
        k=ET.SubElement(ET.SubElement(root,section),"keyboard")
        for button,action in changes.items(): key_tag(k,keys[button],action)
    return ET.tostring(root,encoding="unicode")+"\n"
STARTUP=r'''import xbmc
m=xbmc.Monitor()
# Use Kodi's own last-TV-channel action; no web server or database modifications.
for _ in range(90):
    if m.abortRequested(): break
    if xbmc.getCondVisibility("Pvr.HasTVChannels"): break
    if m.waitForAbort(1): break
else:
    if not m.abortRequested(): xbmc.executebuiltin("ActivateWindow(FavouritesBrowser)")
    raise SystemExit
if not m.abortRequested() and not xbmc.Player().isPlaying():
    xbmc.executebuiltin("Action(PlayPvrTV)")
    for _ in range(45):
        if m.waitForAbort(1): break
        if xbmc.Player().isPlayingVideo(): break
        # Never steal focus once the viewer has opened another window.
        if not xbmc.getCondVisibility("Window.IsActive(Home)"): break
    else:
        if not m.abortRequested() and not xbmc.Player().isPlaying():
            xbmc.executebuiltin("ActivateWindow(FavouritesBrowser)")
'''
ADDON_XML='''<addon id="service.worldtv.v2.startup" name="World TV Startup" version="0.1.0" provider-name="World TV">
<requires><import addon="xbmc.python" version="3.0.0"/></requires>
<extension point="xbmc.service" library="service.py"/>
<extension point="xbmc.addon.metadata"><summary lang="en_GB">Start last TV channel</summary><description lang="en_GB">Local TV startup helper</description><platform>all</platform></extension></addon>
'''
def owned_write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists() and path.read_text()!=data: raise RuntimeError("Existing different file; not overwritten: "+path.name)
    if not path.exists():
        with path.open("x") as f: f.write(data)
def install(conf):
    if pids(): raise RuntimeError("Close Kodi normally before installing")
    c=json.loads(Path(conf).read_text())
    ipaddress.IPv4Network(c["isolated_subnet"])
    hotkey=c["menu_xbind"]
    if not re.fullmatch(r"(?:[A-Za-z0-9_]+|c:[0-9]+)",hotkey): raise ValueError("Use measured X11 keysym or c:NN")
    xml=keymap(c); ET.fromstring(xml); ET.fromstring(ADDON_XML); compile(STARTUP,"service.py","exec")
    if not shutil.which("xbindkeys"): raise RuntimeError("xbindkeys required")
    import tkinter
    h=repair_home()/".kodi"
    BASE.mkdir(parents=True,exist_ok=True)
    data=Path(__file__).read_text()
    owned_write(SCRIPT,data); SCRIPT.chmod(0o700)
    owned_write(CFG,json.dumps(c,ensure_ascii=False,indent=2)+"\n"); CFG.chmod(0o600)
    owned_write(h/"userdata/keymaps"/KEYFILE,xml)
    command=shlex.join(["python3",str(SCRIPT),"menu"])
    if '"' in command or "\n" in command: raise RuntimeError("Unsupported local path")
    owned_write(BASE/"xbindkeysrc",'"'+command+'"\n  '+hotkey+'\n')
    # Optional add-on staged only, enable in Kodi UI after verifying compatibility.
    owned_write(h/"addons"/ADDON/"addon.xml",ADDON_XML)
    owned_write(h/"addons"/ADDON/"service.py",STARTUP)
    print("Installed prototype. Autostart not enabled. Test bind and menu first.")
def bind():
    if not CFG.exists(): raise RuntimeError("Install config first")
    spawn(["xbindkeys","-n","-f",str(BASE/"xbindkeysrc")])
def autostart(enable):
    if not enable:
        if AUTOSTART.exists() and "WORLD TV V2 managed" in AUTOSTART.read_text(): AUTOSTART.unlink()
        return
    if not CFG.exists(): raise RuntimeError("Install config first")
    for p in AUTOSTART.parent.glob("*.desktop"):
        if p!=AUTOSTART and re.search(r"^Exec=.*(?:kodi|worldtv)",p.read_text(errors="replace"),re.I|re.M):
            raise RuntimeError("Other Kodi autostart found: "+p.name)
    if any(ch in str(SCRIPT) for ch in '"\\\n%'): raise RuntimeError("Unsupported path")
    owned_write(AUTOSTART,'[Desktop Entry]\nType=Application\nName=WORLD TV V2\nComment=WORLD TV V2 managed\nExec=python3 "'+str(SCRIPT)+'" session\nTerminal=false\n')
def menu():
    import tkinter as tk
    BASE.mkdir(parents=True,exist_ok=True)
    lock=(BASE/"menu.lock").open("w")
    try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError: return
    root=tk.Tk(); root.title("WORLD TV SYSTEM")
    root.configure(bg="#151a22"); root.attributes("-topmost",True)
    root.geometry("720x510+80+80")
    title=tk.Label(root,text="WORLD TV",fg="white",bg="#151a22",font=("sans",25,"bold")); title.pack(pady=14)
    box=tk.Listbox(root,font=("sans",19),bg="#212833",fg="white",selectbackground="#456b9a",height=8,activestyle="none",highlightthickness=0)
    box.pack(fill="both",expand=True,padx=24)
    status=tk.Label(root,text="↑ ↓ 選択　OK 決定　戻る キャンセル",fg="white",bg="#151a22",font=("sans",12),wraplength=650); status.pack(pady=12)
    choices=[("テレビに戻る",None),("Kodiを強制終了","force_stop"),("Kodiを起動","start"),("スリープ","suspend"),("PCを再起動","reboot"),("電源を切る","poweroff"),("メンテナンス（デスクトップ）","desktop")]
    pending=[None]
    def populate(items):
        box.delete(0,"end")
        for v in items: box.insert("end",v)
        box.selection_set(0); box.activate(0); box.focus_force()
    def reset():
        pending[0]=None; populate([x[0] for x in choices]); status.config(text="↑ ↓ 選択　OK 決定　戻る キャンセル")
    def execute(action):
        if action=="force_stop":
            try:
                force_stop()
            except (RuntimeError,OSError,AttributeError) as e:
                print("FORCE STOP failed:",e,flush=True)
                status.config(text="強制終了できませんでした: "+str(e)); return
        elif action=="start":
            try:
                if not route_ok(config()): raise RuntimeError("Isolated network not ready")
                start()
                print("START requested",flush=True)
            except (RuntimeError,OSError,ValueError) as e:
                print("START failed:",e,flush=True)
                status.config(text="Kodi起動できませんでした: "+str(e)); return
        elif action=="desktop":
            if shutil.which("wmctrl"): run(["wmctrl","-k","on"])
        elif action in {"suspend","reboot","poweroff"}:
            rc,_=run(["systemctl",action],15)
            if rc: status.config(text="電源操作が許可されませんでした"); return
        root.destroy()
    def select(event=None):
        i=box.curselection()[0] if box.curselection() else 0
        if pending[0]:
            if i==0: reset()
            else: execute(pending[0])
        else:
            label,action=choices[i]
            if action is None: root.destroy()
            elif action=="desktop": execute(action)
            else:
                pending[0]=action; populate(["キャンセル",label+" を実行"]); status.config(text="強制終了は未保存設定を失う可能性があります。" if action=="force_stop" else "実行すると視聴が中断されます。")
        return "break"
    def back(event=None):
        if pending[0]: reset()
        else: root.destroy()
        return "break"
    def other(event):
        if event.keysym in {"XF86Back","BackSpace","Escape"}: return back()
        if event.keysym in {"KP_Enter","Return"}: return select()
    root.bind("<Return>",select); root.bind("<Escape>",back); root.bind("<KeyPress>",other,add="+")
    reset(); root.after(200,box.focus_force); root.mainloop()
def main():
    require_user()
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["probe","capture","wifi-check","install","bind","start","restart","menu","session","enable-autostart","disable-autostart"])
    p.add_argument("config",nargs="?")
    a=p.parse_args()
    if a.action=="probe": probe()
    elif a.action=="capture": os.execvp("xev",["xev","-event","keyboard"])
    elif a.action=="wifi-check":
        ok=route_ok(config(),True); print("Wi-Fi isolated-subnet route:",ok); sys.exit(0 if ok else 1)
    elif a.action=="install": install(a.config)
    elif a.action=="bind": bind()
    elif a.action=="start": start()
    elif a.action=="restart": restart()
    elif a.action=="menu": menu()
    elif a.action=="session":
        bind()
        try: start()
        except RuntimeError: menu()
    elif a.action=="enable-autostart": autostart(True)
    elif a.action=="disable-autostart": autostart(False)
if __name__=="__main__":
    try: main()
    except (RuntimeError,OSError,ValueError,KeyError,TypeError) as e:
        print("WORLD TV V2:",e,file=sys.stderr); sys.exit(1)
