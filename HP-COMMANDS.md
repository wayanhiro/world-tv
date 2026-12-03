# HP COMMAND BOARD

更新：2026-12-03 / 作業27 — Kodi終了フリーズの記録と復旧

Exitで再度固まったため、終了時のログを保存してからKodiのみ停止します。既存IPTV設定、M3U、番組表、アドオンZIP、世界TVのDBは削除・初期化しません。作業26の配置はまだ行いません。

Alt+TabでFirefoxに切り替えてF5。診断用ターミナル（$が出ている方）で実行します。

~~~bash
(
echo '=== 作業27 終了診断 ==='
d=$(mktemp -d "$HOME/.local/share/worldtv/kodi-exit-XXXXXX") || exit 1
if [ -f "$HOME/.kodi/temp/kodi.log" ]; then
    cp -a "$HOME/.kodi/temp/kodi.log" "$d/kodi.log" || exit 1
fi
echo '--- Kodi process ---'
ps -C kodi.bin -C kodi -o pid,stat,etime,pcpu,wchan:24,comm
echo '--- Log tail ---'
if [ -f "$d/kodi.log" ]; then
    tail -60 "$d/kodi.log"
fi
echo '--- Kodi stop ---'
if pgrep -x kodi.bin >/dev/null; then
    pkill -TERM -x kodi.bin
    sleep 8
    if pgrep -x kodi.bin >/dev/null; then
        echo '通常停止に反応しないためKodiのみ強制終了'
        pkill -KILL -x kodi.bin
        sleep 2
    fi
fi
ps -C kodi.bin -C kodi -o pid,stat,comm
echo "保存先: $d"
echo '=== 作業27 完了 ==='
)
~~~

結果をGoogleフォームに送ります。ログに認証情報などがある場合は除いてください。停止後はLinuxのメニューから通常の再起動をして構いません。Kodiの起動は再起動後に行います。終了できないプロセスが残る場合は電源を強制遮断せず報告してください。
