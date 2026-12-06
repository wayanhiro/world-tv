# World TV 第2便・第3便のHP一括試験

Kodiの安定化が済んでから、隔離済みのHPでこのページを開き、下のブロックをまとめてターミナルに貼り付ける。既存のWorld TV 1.2.0を使う。Windowsからの転送やGitHubへのログインは不要。

対象は第2便18経路と第3便9経路の合計27経路。公式の公開ページに現在も掲載されていて、調査時に確認した値と一致する候補だけを検証する。既存のDBや試聴済み一覧との重複を除き、一度に最大24件、並列数1で順に処理する。地域・認証・契約条件によって保留した経路は試験対象外。

```bash
( set -eu
  umask 077
  d=$(mktemp -d)
  curl -qfsS --proto '=https' --max-time 30 -o "$d/hp-research.py" https://raw.githubusercontent.com/wayanhiro/world-tv/394df5f9293894f2fc92fd1d9915176a92016498/hp-research.py
  ( cd "$d" && printf '%s\n' 'fcf3485870218a5cb1c4e6d7f0c7e2739fd9a142c89cc788ffd7a985835c92ec  hp-research.py' | sha256sum -c - )
  python3 - "$d/hp-research.py" <<'PY'
import csv
import fcntl
from hashlib import sha256
from html import unescape
from http.client import HTTPException
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import re
import signal
import sqlite3
import ssl
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
from urllib.parse import urljoin, urlsplit

ROUTES = [
    ["PH","ph-hope","Hope Channel Philippines","https://hopetv.ph/watch/live-simulcast-on-tv","e1f09bfe517fc856390a758e38abcdc059e62797e75b28c46abf8cbda5d04ee2",3],
    ["PH","ph-hope-tagalog","Hope Channel Tagalog and English","https://hopetv.ph/hope-channel-tagalog","48a81fbb3fdc87f6ca0804587406d2c4793a6fce27b9ff48071357149a1cfc7c",3],
    ["NZ","nz-wairarapa","Wairarapa TV","https://stream1.np.co.nz/live/channel41","1eaee038f4c3883a1d3f8d9926126a27b66deec2d84f50612c205b6b78a8e965",3],
    ["TW","tw-daai1","Da Ai TV 1","https://www.daai.tv/channel/1","c9d6c76d164999e27847d66d956f96c94674d33e93959e9ce4b991600bb689a3",3],
    ["TW","tw-daai2","Da Ai TV 2","https://www.daai.tv/channel/1","549b29c5b5fd4f480cf7d6fab64bbf380b7a93de27bdab1f286654a86fa1f074",3],
    ["TH","th-thaipbs","Thai PBS","https://www.thaipbs.or.th/live","42964a7872ba1871f03867244c55f76ac213ebe080d22111b391573907b3502d",3],
    ["TH","th-altv","ALTV Channel 4","https://altv.thaipbs.or.th/live/schedule","13defd0a5063e8735a673e40446297d36b91664ca857f4dfb0839bd347ddaccf",3],
    ["IT","it-radiobruno","Radio Bruno TV","https://play.xdevel.com/12708/video0s975758-473","9144d57b14ff3006d50e0b05e7b5ddb7d451f6d0d80071d83c9117c516ae18c6",3],
    ["ID","id-metro","Metro TV","https://www.metrotvnews.com/live","7c22166dd0cac73f67ecc64e2fcc4a2c05fecaec130c62b647891d493286b843",3],
    ["ID","id-trans","Trans TV","https://20.detik.com/watch/livestreaming-transtv","d9891a6f3eb765f33439239c77d62462c106c7cc6ba2a6f37f2118acd9d548d8",2],
    ["US","us-kqsl","KQSL TV 8","https://swf.tulix.tv/iframe/kqsltv/index.php","524c9ae4c4376da09dc5d960d9afdf2972f5d0d1ab266ad481db847f0affcc2a",2],
    ["FR","fr-bip","BIP TV","https://www.biptv.tv/player/index.html","f024ee6c59eead30dccd4714da01ff1f4e68d7af4fc06af3e55b1b0921924e2e",2],
    ["ES","es-tac12","TAC12","https://www.tac12.tv/directe/","16c38026daf8b3487c6d8a11ef182ac1602cf231508938a73e6460c587f2630a",2],
    ["CR","cr-tvn14","TVN Canal 14","https://www.tvn14.com/tv-en-vivo/","8df2da63a0df99bd8f19b9ed24948e92f709fa623bf9cdcc217f3d183beb81e6",2],
    ["CR","cr-limon","CTV Limón","https://ctvlimon.com/","6d4a744381e6e90295387ca38f48f4fc6bd3df6656d5a95ba95daf49e99f3c6b",2],
    ["IT","it-telemolise","Telemolise","https://telemolise.com","55a70463725131cc7820cd5be690ddd77a424a5c56155efad9c357d94a3420c7",2],
    ["US","us-akaku-53","Akakū Channel 53","https://www.akaku.org/","12a5474714a52b6bec2ecb27753e7cd7bf13aa19e77b0f603fa6356ba0700c53",2],
    ["US","us-akaku-54","Akakū Channel 54","https://www.akaku.org/","08a08d0504eba4af45d1e06bb9e9ad6b592f900ad0acc91972c76a79d98042f9",2],
    ["US","us-akaku-55","Akakū Channel 55","https://www.akaku.org/","29b183b72ceea8c06ff88e251a0c394c5ca5f94dab5788c364638f9cb2d8923e",2],
    ["PH","ph-livingasia","Living Asia Channel","https://livingasiachannel.tv/","64cca0e58b10517c09db0294073a99179a0844339d12f32a02ab2001d2f32af3",2],
    ["ID","id-duta","Duta TV","https://cdn.siar.us/player/?link=dutatv.siar.us/dutatv/live","66e0deedd8274a34b5e09c97ffc6f761c0b7fa2209f08534efd850176690379d",2],
    ["AU","au-c31","C31 Melbourne","https://ctvplus.org.au/wp-json/wp/v2/live/162","48ac88a5122bb48fffe880a221f06e2f04ef6aeebae1188ac2b46c5c98fc523c",2],
    ["AU","au-c44","C44 Adelaide","https://ctvplus.org.au/wp-json/wp/v2/live/155","51cbd7dc73a327f5488bad6173bf0b039703d2550b70bc030ea02f95d203ad0a",2],
    ["CA","ca-uvagut","Uvagut TV","https://www.uvagut.tv/","020af2b72c8f445d286a5e56f40cc336d8bade30a2e8538d93a2ce232ee933ef",2],
    ["ES","es-terrassa","Canal Terrassa","https://canalterrassa.cat/directe/","80478c62846262761be598bc13721d4efcc932e0cacb5591b274fdd00b835f71",2],
    ["PY","py-paraguay","Paraguay TV","https://stream.paraguaytv.gov.py/channels/bbe36fed-9b49-4d1d-adaa-4bd6d1b2e386/config.js","7c7a245a8ac6d9e07944fb00723dfd5df236b22ba61b8d3a0e1261b5a76ee68f",2],
    ["PT","pt-rtpmundo","RTP Mundo","https://www.rtp.pt/play/direto/rtpmundo","97b0ecad4afc4ad74ee5d7190f1dabb99cd90b4c8f913ff43dd00c4e225d8e3f",2],
]
PATH = re.compile(r"""["']((?:https://|/|memfs/|hls/)[^"'<>\s\\]{1,800}\.m3u8)\s{0,8}["']""", re.I)
MAX_BYTES = 6 * 1024 * 1024


def address_in(source, document, expected):
    body = unescape(document).replace(r"\/", "/").replace(r"\u002F", "/").replace(r"\u002f", "/")
    for value in PATH.findall(body):
        if value.startswith("//") or any(segment in {".", ".."} for segment in value.split("/")):
            continue
        if value.startswith("memfs/") and urlsplit(source).hostname == "stream.paraguaytv.gov.py":
            value = "/" + value
        try:
            url = urlsplit(urljoin(source, value))
            if (url.scheme != "https" or not url.hostname or url.port not in (None, 443)
                    or url.username or url.password or url.query or url.fragment
                    or not re.fullmatch(r"[a-z0-9.-]+", url.hostname)):
                continue
            canonical = url._replace(netloc=url.hostname).geturl()
            if canonical.isascii() and sha256(canonical.encode("ascii")).hexdigest() == expected:
                return canonical
        except ValueError:
            continue
    return None


def read_source(source, source_ip):
    from contextlib import closing
    from worldtv.http import Issue, PinnedConnection, parse_url, resolve

    scheme, host, port, target = parse_url(source)
    if scheme != "https" or urlsplit(source).path.lower().endswith((".m3u8", ".mpd")):
        raise ValueError("公開メタデータのURLが不正です")

    def expired(_signum, _frame):
        raise TimeoutError("公式ページ取得の制限時間")

    previous = signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, 15)
    try:
        address = resolve(host, port, {})
        with closing(PinnedConnection(scheme, host, port, address, source_ip, ssl.create_default_context())) as connection:
            connection.request("GET", target, headers={
                "Accept": "text/html,application/json,application/javascript,text/javascript",
                "Accept-Encoding": "identity", "User-Agent": "Mozilla/5.0",
            })
            with connection.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() not in {
                    "text/html", "text/plain", "application/json", "application/javascript",
                    "application/x-javascript", "text/javascript",
                } or response.headers.get("Content-Encoding", "identity").lower() != "identity":
                    raise Issue("official_page_unavailable", "公式メタデータを取得できません")
                data = response.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    raise Issue("official_page_too_large", "公式メタデータが上限を超えました")
                return data.decode("utf-8", errors="replace")
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def collect(research, existing, ip, routes=ROUTES):
    from worldtv.http import Issue, parse_url

    seen = {key[1:] for key in existing}
    cache, checked_at, results, selected = {}, {}, {}, []
    for country, key, name, source, digest, wave in routes:
        if source not in cache:
            host = urlsplit(source).hostname
            remaining = checked_at.get(host, 0) + 2 - time.monotonic()
            if remaining > 0:
                time.sleep(remaining)
            try:
                cache[source] = read_source(source, ip)
            except (Issue, HTTPException, OSError):
                cache[source] = None
            checked_at[host] = time.monotonic()
        document = cache[source]
        url = address_in(source, document, digest) if document is not None else None
        if document is None:
            results[key] = "official_page_unavailable"
        elif url is None:
            results[key] = "official_route_changed"
        else:
            parse_url(url)
            identity = research.url_key(url)[1:]
            if identity in seen:
                results[key] = "known_url"
            else:
                seen.add(identity)
                selected.append(dict(key=key, country=country, name=name, url=url))
                results[key] = "selected_for_probe"
        print(key, name, results[key], flush=True)
    return selected, results


def save_report(path, results, routes=ROUTES):
    with path.open("x", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("key", "country", "station", "research_wave", "technical", "kodi"))
        for country, key, name, source, digest, wave in routes:
            writer.writerow((key, country, name, wave, results[key], "not_tested"))


def main(module_path):
    if sys.platform != "linux":
        raise ValueError("隔離済みHPで実行してください")
    os.umask(0o077)
    sys.dont_write_bytecode = True
    spec = spec_from_file_location("worldtv_research", module_path)
    research = module_from_spec(spec)
    spec.loader.exec_module(research)
    app = research.DEFAULT_APP.resolve(strict=True)
    desktop = research.DEFAULT_DESK.resolve(strict=True)
    args = SimpleNamespace(app=app, desktop=desktop, db=None, playlist=None)
    sys.path.insert(0, str(app))
    from worldtv.hp import network_slot, preflight

    lock = app.parent / "research-pilot.lock"
    with os.fdopen(os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600), "r+") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        existing = research.baseline(args)
        with network_slot():
            rows, results = collect(research, existing, preflight()["address"])
        root = Path(tempfile.mkdtemp(prefix="research-results-", dir=desktop))
        print("対象", len(ROUTES), "新規試験", len(rows), "結果", root, flush=True)
        try:
            for first in range(0, len(rows), research.MAX_BATCH):
                if first:
                    time.sleep(15)
                local = Path(tempfile.mkdtemp(prefix="research-worldtv-", dir=desktop))
                research.probe_batch(args, local, rows[first:first + research.MAX_BATCH], results)
        finally:
            save_report(root / "World TV new routes.csv", results)


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except KeyboardInterrupt:
        raise SystemExit("中断しました。保存済みの試験結果は利用できます。") from None
    except (OSError, ValueError, RuntimeError, sqlite3.Error, subprocess.SubprocessError) as error:
        raise SystemExit(f"試験を停止しました（{type(error).__name__}）。導入先、HPの実機チェックを確認してください。") from None
PY
)
```

`World TV new routes.csv` には全対象の照合・試験結果が残る。`known_url` は既存・検証済みURLと一致、`official_route_changed` は確認時と同じ候補を公式ページから復元できなかった状態。検証結果のCSVに直接配信先は含まれない。

映像・音声の技術試験が成功した候補には、Kodiの「ビデオ → ファイル → 33 Direct test」配下に試聴用ファイルと独立したM3Uを作成する。Kodi試聴は技術試験と別に記録する。失敗・中断時も元のSQLiteやKodiプロファイルを参照するだけで、試験用の記録は新しい場所に保存する。
