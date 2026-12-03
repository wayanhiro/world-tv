#!/usr/bin/env python3
"""Add reversible Kodi navigation shortcuts, without changing playlists or favourites."""
import json, socket, time, shutil, tempfile, xml.etree.ElementTree as ET
from pathlib import Path
H=Path.home(); U=H/".kodi/userdata"; D=H/"Desktop/World TV"; O=H/".local/share/worldtv/ops"
dest=D/"33 Direct test"/"00 WATCH NOW"
if not dest.is_dir(): raise SystemExit("作業48の試聴フォルダなし")
run=Path(tempfile.mkdtemp(prefix="handoff49-",dir=D))
(O/"handoff49-latest.txt").write_text(str(run)+"\n")
def rpc(method,params=None):
    req=json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params or {}}).encode()
    with socket.create_connection(("127.0.0.1",9090),timeout=2) as s:
        s.settimeout(4); s.sendall(req); buf=b""
        while len(buf)<2000000:
            part=s.recv(65536)
            if not part: break
            buf+=part
            try: v=json.loads(buf)
            except ValueError: continue
            if "error" in v: return None
            return v.get("result")
    return None
keys=U/"keymaps"; keys.mkdir(exist_ok=True)
file=keys/"worldtv-navigation49.xml"
spec={"f6":"ActivateWindow(favouritesbrowser)","f7":"ActivateWindow(tvchannels)","f8":'ActivateWindow(Videos,"'+str(dest)+'",return)'}
# Do not replace an existing custom key or an existing unrelated file.
collision=set()
for p in keys.glob("*.xml"):
    if p==file: continue
    try:
        for kb in ET.parse(p).getroot().iter("keyboard"):
            for k in kb:
                if k.tag.lower() in spec and "ctrl" in k.get("mod","").lower().split(","): collision.add(k.tag.lower())
    except (ET.ParseError,OSError):
        print("既存キーマップを解析できないため変更省略:",p.name)
        raise SystemExit(1)
root=ET.Element("keymap"); kb=ET.SubElement(ET.SubElement(root,"global"),"keyboard")
for k,a in spec.items():
    if k not in collision: ET.SubElement(kb,k,{"mod":"ctrl"}).text=a
data=ET.tostring(root,encoding="utf-8",xml_declaration=True)
if file.exists() and file.read_bytes()!=data:
    print("同名の既存ファイルを上書きしないためショートカット変更省略")
    installed=[]
elif len(kb):
    if not file.exists(): file.write_bytes(data)
    installed=[k for k in spec if k not in collision]
else: installed=[]
print("追加キー:",", ".join("Ctrl+"+k.upper() for k in installed) or "なし")
print("既存キーとの重複により省略:",", ".join(sorted(collision)) or "なし")
fav=U/"favourites.xml"
if fav.is_file(): shutil.copy2(fav,run/"favourites-private.xml")
try:
    if rpc("JSONRPC.Ping")!="pong": raise ValueError("RPC unavailable")
    r=rpc("Favourites.GetFavourites",{"properties":["path"]})
    if isinstance(r,dict):
        fs=r.get("favourites",[])
        print("Kodi現在のお気に入り:",len(fs))
        # Do not print paths or activate favourites automatically.
        (run/"favorite-names.json").write_text(json.dumps([{"title":x.get("title",""),"type":x.get("type","")} for x in fs],ensure_ascii=False,indent=2),encoding="utf-8")
    if installed:
        print("キーマップ再読み込み:",rpc("Input.ExecuteAction",{"action":"reloadkeymaps"}))
    active=rpc("Player.GetActivePlayers")
    if active==[]:
        res=rpc("GUI.ActivateWindow",{"window":"favouritesbrowser"})
        time.sleep(1)
        props=rpc("GUI.GetProperties",{"properties":["currentwindow"]})
        print("お気に入り画面を開く:",res,"現在の画面:",(props or {}).get("currentwindow",{}))
    else: print("視聴中または状態不明のため画面移動なし")
except (OSError,ValueError,TypeError) as e:
    print("Kodi即時反映・画面確認不可:",type(e).__name__,"次回起動時に読み込まれます")
# A compact plain-text reference; do not overwrite the 47 browser portal.
notes=H/"Desktop"/"WORLD TV 操作メモ.txt"
lines=["WORLD TV 操作メモ","Kodiのウィンドウが選択されている状態で操作します。"]
for k in installed:
    lines.append("Ctrl+"+k.upper()+" : "+{"f6":"お気に入り一覧","f7":"既存テレビチャンネル一覧","f8":"機械再生確認済み8局のフォルダ"}[k])
lines += ["ショートカットが効かない場合は既存のメニューを使用してください。","C / 右クリック : チャンネルのコンテキストメニューからお気に入り登録","上下・Enter : 選局・決定","Esc : 戻る","X : 再生停止","公式サービス : デスクトップの WORLD TV 47.html","テレビ接続後に映像・音声の確認が必要です。","削除で元に戻せる追加ファイル: "+str(file),"既存のお気に入りとPVR設定は変更していません。"]
notes.write_text("\n".join(lines)+"\n",encoding="utf-8")
print("保存先:",run)
print("=== 作業49 完了 ===")
