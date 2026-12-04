"""Discover broadcaster-published live sources and run the existing HP probe."""

import argparse
from collections import Counter
from contextlib import closing
import csv
import html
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
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree


MAX_BATCH = 24
MAX_PAGE = 4 * 1024 * 1024
MAX_PLAYLIST = 32 * 1024 * 1024
DEFAULT_APP = Path.home() / ".local/share/worldtv/WorldTV-1.2.0"
DEFAULT_DESK = Path.home() / "Desktop/World TV"
LITERAL = re.compile(r'''["']([^"'\s<>]{1,800}\.m3u8)["']''', re.I)

# Each entry binds the documentary evidence page, the publisher's player page,
# and the exact CDN origins and live-feed path patterns reviewed for that channel.
# No stream address, app token, signed URL or subscriber endpoint is included.
RULES = {
    "7": ("JP", "NHK WORLD-JAPAN", "https://www3.nhk.or.jp/nhkworld/en/live/",
          "https://www3.nhk.or.jp/nhkworld/en/live/",
          (r"(?:master|media-(?:osa|tyo)\.hls)\.nhkworld\.jp", r"/(?:nhkworld-tv|hls/live)/[a-zA-Z0-9/._-]+\.m3u8")),
    "30": ("US", "CBS News 24/7", "https://www.cbsnews.com/streaming/",
           "https://www.cbsnews.com/live/",
           (r"cbsn-us\.cbsnstream\.cbsnews\.com", r"/out/v1/[a-z0-9]+/(?:master|index)\.m3u8")),
    "49": ("PH", "Bilyonaryo News Channel", "https://bnc.bilyonaryo.com/",
           "https://bnc.bilyonaryo.com/",
           (r"(?:bnc|live)\.bilyonaryo\.com", r"/[a-zA-Z0-9/._-]*(?:bnc|bilyonaryo)[a-zA-Z0-9/._-]*\.m3u8")),
    "52": ("PH", "Mindanow Network TV", "https://mindanownetwork.com/",
           "https://mindanownetwork.com/",
           (r"(?:www\.|live\.)?mindanownetwork\.com", r"/[a-zA-Z0-9/._-]*live[a-zA-Z0-9/._-]*\.m3u8")),
    "tvri-yogya": ("ID", "TVRI Yogyakarta", "https://yogyakarta.tvri.go.id/streaming",
                   "https://yogyakarta.tvri.go.id/streaming",
                   (r"ott-balancer\.tvri\.go\.id", r"/[a-zA-Z0-9/._-]*yog(?:ya|jakarta)[a-zA-Z0-9/._-]*\.m3u8")),
    "telebilbao": ("ES", "TeleBilbao", "https://www.telebilbao.es/directo/",
                   "https://player.telebilbao.es/",
                   (r"player\.telebilbao\.es", r"/hls/web-public[a-zA-Z0-9/._-]*\.m3u8")),
    "tv-ferrol": ("ES", "TV Ferrol", "https://tvferrol.es/es/contenido.php?c=4",
                  "https://tvferrol.es/directo.html",
                  (r"directo\.tvferrol\.es", r"/tv[a-zA-Z0-9/._-]*\.m3u8")),
    "goierri": ("ES", "Goierri Irrati Telebista", "https://gitb.eus/telebista/zuzenekoa",
                "https://streaming.gitb.eus/",
                (r"streaming\.gitb\.eus", r"/hls/z[a-zA-Z0-9._-]*\.m3u8")),
    "guka": ("ES", "GUKA TB", "https://guka.eus/telebista/zuzenekoa",
             "https://streaming.ukt.eus/",
             (r"streaming\.ukt\.eus", r"/hls/test[a-zA-Z0-9._-]*\.m3u8")),
    "tv3cat": ("ES", "TV3CAT International", "https://www.3cat.cat/atencio/com-veure-i-escoltar/es/restriccions-area-geografica/",
               "https://www.3cat.cat/3cat/directes/tv3/",
               (r"directes3?-tv-int\.3catdirectes\.cat", r"/live-content/tvi-hls/[a-zA-Z0-9/._-]+\.m3u8")),
}

# Official documentation and browser-only leads. The runner never derives a
# playable URL from these rows. Country and access are separate from identity.
NOTES = (
    ("1", "official_service", "https://abc.com/watch-live", "ABC本放送。ABC News Liveは28位の別編成"),
    ("2", "subscription", "https://www.paramountplus.com/sneak-peak/how-to-watch-cbs-shows-on-paramount-plus/", "CBS本放送の公式Premium経路"),
    ("3", "official_service", "https://www.fox.com/live/", "FOX本放送。FOX NewsやFASTと区別"),
    ("4", "official_service", "https://www.nbc.com/live", "NBC本放送。NBC News NOWとは別"),
    ("5", "territory", "https://help.pbs.org/support/solutions/articles/12000069454-pbs-live-streaming-faq-and-troubleshooting", "米国内かつ加盟局の対象地域"),
    ("6", "official_service", "https://www.cwtv.com/thecw/the-cw-app/", "公式アプリの見逃しを本放送と扱わない"),
    ("8", "official_service", "https://www.event.nhk.or.jp/file/fukushi_info.pdf#page=6", "NHK ONEの国内向け契約条件"),
    ("9-12", "official_service", "https://help.tver.jp/hc/ja/articles/5108250007833", "TVerの同時配信は番組・配信時間ごと"),
    ("13", "territory", "https://help.channel5.com/hc/en-gb/articles/207354075-Can-I-watch-5-if-I-am-outside-the-UK", "5の公式配信は英国向け"),
    ("14", "territory", "https://help.bbc.com/hc/en-us/articles/42343579768851-Can-I-watch-the-BBC-News-channel-online-via-BBC-com-and-or-BBC-app", "BBC.comのライブは米国・豪州向け。英国版や日本の正規提供と分離"),
    ("15-17,27,59-62", "territory", "https://downloads.bbc.co.uk/usingthebbc/bbc_terms_of_use_19September2022english.pdf#page=33", "英国内BBC iPlayer。地域版を維持"),
    ("18", "official_service", "https://assets-corporate.channel4.com/_flysystem/s3/documents/2025-05/Channel4AnnualReport2024.pdf#page=109", "Channel 4本放送と国外向けFASTは別"),
    ("19", "territory", "https://www.s4c.cymru/en/international/", "国外向けは一部見逃し。ウェールズ語本放送と分離"),
    ("20", "prior_kodi_success", "https://help.abc.net.au/hc/en-us/articles/13845760226831-How-can-I-access-ABC-services-overseas", "作業47のKodi再生済み。世界向け24時間ニュース"),
    ("21", "territory", "https://help.abc.net.au/hc/en-us/articles/360001925176-How-can-I-access-my-local-ABC-news-via-live-streams-on-ABC-iview", "ABC iviewの地上波は豪州向け"),
    ("22", "territory", "https://help.9now.com.au/hc/en-au/articles/34084551005337-I-m-outside-of-Australia-Why-can-t-I-watch-9Now", "9Nowは豪州向けの公式経路"),
    ("23-24", "territory", "https://solutionsmedia.cbcrc.ca/media/3497/media_solutions_digital-best-of_cbc_radio-canada_2021.pdf#page=8", "CBC Gemのカナダ向け経路。CBC News Networkと本放送は別"),
    ("25", "official_service", "https://www.bellmedia.ca/the-lede/press/introducing-all-new-ctv-digital-experience/", "契約系の公式ライブと無料派生を区別"),
    ("26", "territory", "https://assistance.radio-canada.ca/hc/fr/articles/360037341892-Puis-je-regarder-ICI-TOU-TV-de-l-%C3%A9tranger", "ICI TOU.TVの国外向け条件"),
    ("28", "official_service", "https://abcnews.com/US/abc-news-live/story?id=65127516", "正式な無料ニュース編成。日本向け直接URLは保留"),
    ("33", "official_service", "https://www.nbcnews.com/now", "無料ニュースの公式サイト。NBC本放送は4位"),
    ("45", "site_only", "https://www.sakuranbo.co.jp/", "山形のさくらんぼテレビ。公式ウェブ入口"),
    ("46", "site_only", "https://www.tuy.co.jp/", "山形のテレビユー山形。公式ウェブ入口"),
    ("47", "site_only", "https://www.yts.co.jp/", "山形テレビ。公式ウェブ入口"),
    ("48-49", "official_service", "https://bnc.bilyonaryo.com/", "Abante TVとBNCの公式案内。同一編成として扱わない"),
    ("50", "official_service", "https://cltv36.tv/home/", "CLTV公式ライブ。標準HTTPSでの独立再生は保留"),
    ("51", "site_only", "https://livingasiachannel.tv/", "旅行・文化の専門局。現行プレーヤーの条件は保留"),
    ("53-55", "subscription", "https://cignal.tv/channels/assignments/postpaid/sports-action-basic-pack-300/all", "フィリピンの正規契約チャンネル。各編成は別"),
    ("66", "official_service", "https://www.bloomberg.com/live", "Bloomberg公式。TV、BTV+、Originalsは別編成"),
    ("91", "subscription", "https://plus.fuel.tv/content/about", "FUEL TV+の加入案内。地域別無料FASTは別途調査"),
    ("92", "official_service", "https://news.sky.com/watch-live", "Sky Newsの公式入口。日本向け直接URLは保留"),
    ("186-187,207", "official_service", "https://pluto.tv/", "FASTの番組編成・地域版を区別。一般トップページ参照"),
)
SUPPLEMENTS = (
    ("PH", "GMA / GTV", "https://aphrodite.gmanetwork.com/corporate/disclosures/1-gma_annual_report_-_2023_1715672418.pdf#page=18", "Kapuso Streamは選択番組"),
    ("PH", "TV5", "https://www.tv5.com.ph/index", "Kapatid Livestream"),
    ("PH", "A2Z", "https://corporate.abs-cbn.com/newsroom/news-releases/2026/5/18/abs-cbn-expands-global-digital-reach-launches-together-forever-campaign?lang=en", "Kapamilya Online LiveをA2Zの本放送に数えない"),
    ("PH", "PTV", "https://ptvnews.ph/on-demand/", "ニュース番組の公式案内"),
    ("PH", "NET25", "https://net25.com/live", "公式ライブ・番組表"),
    ("ID", "RCTI", "https://o-m.rctiplus.com/terms-%26-conditions", "RCTI+の利用条件"),
    ("ID", "SCTV / Indosiar", "https://www.vidio.com/live", "Vidioの正規経路。地域・契約条件は番組ごと"),
    ("ID", "Trans TV", "https://www.transtv.co.id/live", "公式ウェブ視聴"),
    ("ID", "TVRI Nasional", "https://klik.tvri.go.id/detailchannel/tvri_ch_00", "TVRI Yogyakartaとは別編成"),
    ("INT", "World Surf League", "https://www.worldsurfleague.com/", "競技イベント。24時間チャンネルと区別"),
    ("INT", "Red Bull TV", "https://www.redbull.tv/", "サーフィン・車・イベントの公式サービス"),
    ("INT", "RACER International", "https://racer.com/watch/how-to-watch", "各地域の正規配信先。日本での直接再生は保留"),
    ("INT", "Clubbing TV", "https://clubbingtv.com/pricing-plan/", "音楽チャンネルの公式加入条件"),
)


def url_key(url):
    try:
        p = urlsplit(url)
        if p.scheme not in {"http", "https"} or not p.hostname or p.username or p.password:
            return None
        default = 443 if p.scheme == "https" else 80
        port = f":{p.port}" if p.port not in (None, default) else ""
        return p.scheme, p.hostname.lower() + port, p.path or "/", p.query
    except ValueError:
        return None


def read_priority(path):
    if path.stat().st_size > 64_000:
        raise ValueError("正式一覧のサイズが上限を超えています")
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != ["rank", "representative_country", "name"]:
            raise ValueError("正式一覧の列が一致しません")
        rows = {}
        for i, row in enumerate(reader, 1):
            rank, country, name = row["rank"], row["representative_country"], row["name"]
            if (rank != str(i) or not country or not re.fullmatch(r"[A-Z]{2}", country)
                    or not name or len(name) > 120 or any(ord(c) < 32 for c in name) or None in row):
                raise ValueError("正式一覧の順位、局名または国コードが不正です")
            rows[rank] = country, name
    if len(rows) != 226:
        raise ValueError("正式一覧の226枠を確認できません")
    for key, (country, name, *_) in RULES.items():
        if key.isdecimal() and rows[key] != (country, name):
            raise ValueError("正式一覧の局名と取得先の対応が一致しません")
    return rows


def ranks(spec):
    for part in spec.split(","):
        start, _, stop = part.partition("-")
        yield from map(str, range(int(start), int(stop or start) + 1))


def csv_cell(value):
    return "'" + value if value.startswith(("=", "+", "-", "@")) else value


def write_ledger(directory, priority, outcomes):
    notes = {rank: (status, page, note) for spec, status, page, note in NOTES for rank in ranks(spec)}
    with (directory / "226-status.csv").open("x", encoding="utf-8-sig", newline="") as file:
        out = csv.writer(file)
        out.writerow(("rank", "country", "station", "status", "official_page", "notes"))
        for rank, (country, name) in priority.items():
            status, page, note = notes.get(rank, ("research_pending", "", ""))
            if rank in RULES:
                status, page, note = outcomes[rank], RULES[rank][2], "公式プレーヤーの公開HLSを調査"
            out.writerow((rank, country, csv_cell(name), status, page, note))
        for key, (country, name, evidence, _, _) in RULES.items():
            if not key.isdecimal():
                out.writerow(("", country, name, outcomes[key], evidence, "追加候補・公式プレーヤー"))
        for country, name, page, note in SUPPLEMENTS:
            out.writerow(("", country, name, "official_service", page, note))


def media_urls(page, document, host_pattern, path_pattern):
    for value in LITERAL.findall(html.unescape(document).replace(r"\/", "/")):
        if not value.startswith("https://") and not re.fullmatch(r"(?!//)[a-zA-Z0-9/._-]+", value):
            continue
        try:
            if any(segment in {"..", "."} for segment in urlsplit(value).path.split("/")):
                continue
            url = urljoin(page, value)
            parts = urlsplit(url)
        except ValueError:
            continue
        if (parts.scheme == "https" and re.fullmatch(host_pattern, parts.netloc)
                and re.fullmatch(path_pattern, parts.path)
                and not parts.query and not parts.fragment):
            yield url


def fetch_text(url, source_ip):
    from worldtv.http import Issue, PinnedConnection, parse_url, resolve

    scheme, host, port, target = parse_url(url)
    if scheme != "https":
        raise ValueError("HTTPSが必要です")

    def stop_read(_signum, _frame):
        raise TimeoutError("公式ページの取得上限に達しました")

    previous = signal.signal(signal.SIGALRM, stop_read)
    signal.setitimer(signal.ITIMER_REAL, 15)
    try:
        address = resolve(host, port, {})
        with closing(PinnedConnection(scheme, host, port, address, source_ip, ssl.create_default_context())) as conn:
            conn.request("GET", target, headers={"Accept": "text/html,application/json", "Accept-Encoding": "identity",
                                                  "User-Agent": "WorldTV-official-page-review/1"})
            with conn.getresponse() as response:
                kind = response.headers.get_content_type()
                if response.status != 200 or kind not in {"text/html", "application/json", "text/plain"}:
                    raise Issue("official_page_unavailable", "公式ページが取得条件を満たしません")
                data = response.read(MAX_PAGE + 1)
                if len(data) > MAX_PAGE:
                    raise Issue("official_page_too_large", "公式ページのサイズ上限を超えています")
                return data.decode("utf-8", errors="replace")
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def discover(source_ip, existing):
    from http.client import HTTPException
    from worldtv.http import Issue

    todo, outcomes, requests = [], {}, Counter()
    for key, (country, name, evidence, player, patterns) in RULES.items():
        host = urlsplit(player).hostname
        if requests[host]:
            time.sleep(2)
        requests[host] += 1
        try:
            if evidence != player and key != "tv3cat" and key != "30":
                parent = html.unescape(fetch_text(evidence, source_ip)).replace(r"\/", "/")
                player_ref = player if urlsplit(evidence).netloc != urlsplit(player).netloc else urlsplit(player).path
                if player_ref not in parent:
                    outcomes[key] = "official_player_link_changed"
                    continue
            content = fetch_text(player, source_ip)
            urls = list(dict.fromkeys(media_urls(player, content, *patterns)))
            available = [url for url in urls if url_key(url) not in existing]
            if not available:
                outcomes[key] = "known_url" if urls else "no_eligible_hls_in_page"
            elif len(available) != 1:
                outcomes[key] = "ambiguous_public_feed"
            elif len(todo) == MAX_BATCH:
                outcomes[key] = "batch_limit"
            else:
                url = available[0]
                existing.add(url_key(url))
                todo.append({"key": key, "country": country, "name": name, "url": url})
                outcomes[key] = "selected_for_probe"
        except (Issue, OSError, HTTPException):
            outcomes[key] = "official_page_unavailable"
        print(key, name, outcomes[key], flush=True)
    return todo, outcomes


def read_db(path, tested_only=False):
    with closing(sqlite3.connect(path.resolve(strict=True).as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        query = "SELECT url FROM streams"
        if tested_only:
            query += " WHERE EXISTS (SELECT 1 FROM checks WHERE stream_id=streams.id)"
        return {k for (url,) in db.execute(query) if (k := url_key(url))}


def read_playlist(path):
    if not path.is_file() or path.stat().st_size > MAX_PLAYLIST:
        return set(), 0
    keys, count = set(), 0
    with path.open(encoding="utf-8-sig", errors="replace") as file:
        for line in file:
            val = line.strip()
            if val.startswith("#EXTINF:"):
                count += 1
            elif (k := url_key(val.split("|", 1)[0])) is not None:
                keys.add(k)
    return keys, count


def baseline(args):
    db_paths = args.db or [args.app / "tv.sqlite3", args.app.parent / "ops/worldtv.sqlite3"]
    db_paths = [p for p in db_paths if p.is_file()]
    if not db_paths:
        raise ValueError("既存のSQLiteが見つかりません。元DBを --db で指定してください")
    existing = set().union(*(read_db(p) for p in db_paths))
    userdata = Path.home() / ".kodi/userdata"
    plugin = userdata / "addon_data/pvr.iptvsimple"
    local = set(plugin.glob("**/*.m3u*"))
    local.update((Path.home() / "Desktop/WorldTV-Phase1").glob("*.m3u*"))
    if not args.playlist:
        for p in plugin.glob("**/*settings*.xml"):
            if p.stat().st_size > 256_000:
                continue
            try:
                for item in ElementTree.parse(p).iter("setting"):
                    if (item.get("id") or "").lower() not in {"m3upath", "m3uurl"}:
                        continue
                    value = (item.text or item.get("value") or "").strip()
                    if value.startswith("special://userdata/"):
                        local.add(userdata / value.removeprefix("special://userdata/"))
                    elif value.startswith("file:///"):
                        local.add(Path(unquote(urlsplit(value).path)))
                    elif value.startswith("/"):
                        local.add(Path(value))
            except (OSError, ElementTree.ParseError):
                continue
    coverage = 0
    for p in args.playlist or sorted(local):
        keys, rows = read_playlist(p)
        if keys and (args.playlist or rows >= 10_000):
            coverage += rows
            existing.update(keys)
    if not coverage:
        print("Kodiの大規模ローカル一覧は未確認。元DBと試聴済み一覧の範囲で照合します。", flush=True)
    else:
        print("Kodiローカル一覧の照合行数", coverage, flush=True)
    direct = args.desktop / "33 Direct test"
    for p in direct.glob("**/*"):
        if p.is_file() and p.suffix.lower() in {".strm", ".m3u", ".m3u8"}:
            existing.update(read_playlist(p)[0])
    for prefix in ("external50-", "research-worldtv-"):
        for p in args.desktop.glob(prefix + "*/trial.sqlite3"):
            existing.update(read_db(p, tested_only=True))
    return existing


def run_cli(app, *args, deadline):
    return subprocess.run([sys.executable, "-B", "-m", "worldtv", *map(str, args)], cwd=app,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                          timeout=deadline, check=False).returncode


def make_m3u(rows):
    return "#EXTM3U\n" + "".join(
        f'#EXTINF:-1 tvg-id="{r["key"]}" group-title="World TV Research",{r["country"]} {r["name"]}\n{r["url"]}\n'
        for r in rows
    )


def emit_success(destination, good, row):
    destination.mkdir(mode=0o700, exist_ok=True)
    name = f'{row["country"]} {row["name"]} [{row["key"]}].strm'
    with (destination / name).open("x", encoding="utf-8") as f:
        f.write(row["url"] + "\n")
    good.append(row)
    temporary = destination / ".playlist.tmp"
    with temporary.open("x", encoding="utf-8") as f:
        f.write(make_m3u(good))
    temporary.replace(destination / "World TV Research.m3u")


def probe_batch(args, local, todo, outcomes):
    dest = args.desktop / "33 Direct test" / ("Research " + local.name.removeprefix("research-worldtv-"))
    if dest.parent.is_symlink():
        raise ValueError("試聴フォルダーがシンボリックリンクです")
    dest.parent.mkdir(mode=0o700, exist_ok=True)
    database = local / "trial.sqlite3"
    input_path = local / "Candidates.m3u"
    input_path.write_text(make_m3u(todo), encoding="utf-8")
    if run_cli(args.app, "--db", database, "import-m3u", input_path,
               "--source", "reviewed-publisher-research", "--namespace", "research-trial",
               "--source-kind", "official", deadline=30):
        raise RuntimeError("候補の試験用DBへの読込に失敗しました")
    good = []
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as check_db:
        stream_ids = dict(check_db.execute("SELECT url,id FROM streams"))
        if set(stream_ids) != {r["url"] for r in todo}:
            raise RuntimeError("配信IDの照合が一致しません")
        with (local / "HP-summary.csv").open("x", encoding="utf-8", newline="") as result:
            writer = csv.writer(result)
            writer.writerow(("key", "station", "country", "technical", "checked_at", "kodi"))
            for i, row in enumerate(todo):
                key = row["key"]
                stream = stream_ids[row["url"]]
                code = run_cli(args.app, "--db", database, "probe", "--stream-id", stream,
                               "--limit", 1, "--confirm-isolation", deadline=75)
                status = check_db.execute(
                    "SELECT status,checked_at,video_codec,audio_codec FROM checks WHERE stream_id=? ORDER BY id DESC LIMIT 1",
                    (stream,),
                ).fetchone()
                technical, checked_at, video, audio = status if status and not code else ("probe_stopped", "", "", "")
                if technical == "success" and video and audio:
                    emit_success(dest, good, row)
                    technical = "technical_av_success"
                elif technical == "success":
                    technical = "missing_reported_av"
                outcomes[key] = technical
                writer.writerow((key, row["name"], row["country"], technical, checked_at, "not_tested"))
                result.flush()
                os.fsync(result.fileno())
                print(key, row["name"], technical, flush=True)
                if technical == "probe_stopped":
                    raise RuntimeError("検証機能が停止しました")
                if i + 1 < len(todo):
                    time.sleep(10)
    print("映像と音声の技術試験成功", len(good), flush=True)
    if good:
        print("Kodiの試聴フォルダー", dest, flush=True)


def run_research(args):
    import fcntl

    os.umask(0o077)
    args.app = args.app.resolve(strict=True)
    args.desktop = args.desktop.resolve(strict=True)
    priority = read_priority(args.priority)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(args.app))
    from worldtv.hp import network_slot, preflight

    lock_path = args.app.parent / "research-pilot.lock"
    with os.fdopen(os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600), "r+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        existing = baseline(args)
        with network_slot():
            source_ip = preflight()["address"]
            todo, outcomes = discover(source_ip, existing)
        local = Path(tempfile.mkdtemp(prefix="research-worldtv-", dir=args.desktop))
        print("固定希望", len(priority), "公開プレーヤー照合", len(RULES), "新規検証", len(todo), flush=True)
        print("結果の保存先", local, flush=True)
        try:
            if todo:
                probe_batch(args, local, todo, outcomes)
        finally:
            write_ledger(local, priority, outcomes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--priority", type=Path, default=Path(__file__).with_name("work-research-priority-226.csv"))
    parser.add_argument("--app", type=Path, default=DEFAULT_APP)
    parser.add_argument("--desktop", type=Path, default=DEFAULT_DESK)
    parser.add_argument("--db", type=Path, action="append")
    parser.add_argument("--playlist", type=Path, action="append")
    args = parser.parse_args()
    if sys.platform != "linux":
        parser.exit(1, "実機検証は隔離済みHPのLinuxで実行してください。\n")
    try:
        run_research(args)
    except subprocess.TimeoutExpired:
        parser.exit(1, "既存検証コマンドの時間上限に達しました。\n")
    except (ImportError, ValueError, OSError, RuntimeError, KeyError, sqlite3.Error) as error:
        parser.exit(1, f"試験を停止しました（{type(error).__name__}）。World TVの導入先、元DB、実機チェック、別の検証の実行状況を確認してください。\n")


if __name__ == "__main__":
    main()
