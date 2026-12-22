from flask import Flask, render_template_string, request, jsonify, Response, send_from_directory
import yt_dlp
import urllib.request
import urllib.parse
import json
import random
import os

app = Flask(__name__)

ITUNES_HOST = "itunes." + "apple.com"
DEEZER_HOST = "api." + "deezer.com"

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
    <link rel="manifest" href="/manifest.json">
    <title>KRON Music</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; -webkit-tap-highlight-color: transparent; }
        body { background: #0a0a0a; color: #fff; display: flex; flex-direction: column; height: 100vh; overflow: hidden; }
        
        .header { padding: 16px 20px; background: #111; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #1f1f1f; }
        .logo { font-size: 22px; font-weight: 900; letter-spacing: 2px; }
        .logo span { color: #ff3b30; }
        .quality-select { background: #222; color: #fff; border: 1px solid #333; padding: 6px 10px; border-radius: 8px; font-size: 13px; font-weight: 600; outline: none; }

        .tabs { display: flex; background: #111; padding: 0 16px 10px; gap: 8px; border-bottom: 1px solid #1f1f1f; overflow-x: auto; }
        .tab { padding: 8px 14px; border-radius: 20px; background: #1c1c1c; color: #aaa; font-size: 13px; font-weight: 600; cursor: pointer; white-space: nowrap; }
        .tab.active { background: #ff3b30; color: #fff; }

        .main { flex: 1; padding: 16px; overflow-y: auto; padding-bottom: 150px; }
        .search-bar { display: flex; gap: 8px; margin-bottom: 16px; }
        .search-bar input { flex: 1; padding: 12px 16px; border-radius: 12px; border: none; background: #1e1e1e; color: #fff; font-size: 15px; outline: none; }
        .search-bar button { padding: 12px 20px; border-radius: 12px; border: none; background: #ff3b30; color: #fff; font-weight: bold; cursor: pointer; }

        .wave-card { background: linear-gradient(135deg, #ff3b30, #7a140e); padding: 20px; border-radius: 16px; margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center; }
        .wave-btn { background: #fff; color: #000; border: none; padding: 10px 18px; border-radius: 25px; font-weight: 800; font-size: 14px; cursor: pointer; }

        .track-list { display: flex; flex-direction: column; gap: 8px; }
        .track-row { display: flex; align-items: center; justify-content: space-between; padding: 10px; border-radius: 12px; background: #141414; }
        .track-row:active { background: #1f1f1f; }
        .track-info { display: flex; align-items: center; gap: 12px; flex: 1; min-width: 0; cursor: pointer; }
        
        .cover-wrap { position: relative; width: 48px; height: 48px; border-radius: 8px; background: linear-gradient(135deg, #ff3b30, #2c1616); display: flex; align-items: center; justify-content: center; font-weight: 900; font-size: 20px; color: #fff; overflow: hidden; flex-shrink: 0; }
        .cover-wrap img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }

        .track-text { min-width: 0; }
        .track-name { font-weight: 600; font-size: 14px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .track-artist { font-size: 12px; color: #888; margin-top: 2px; }
        .actions { display: flex; gap: 10px; align-items: center; padding-left: 8px; }
        .icon-btn { background: none; border: none; font-size: 18px; cursor: pointer; color: #777; }
        .icon-btn.active { color: #ff3b30; }
        .icon-btn.saved { color: #34c759; }

        .bottom-player { position: fixed; bottom: 0; left: 0; right: 0; background: #161616; border-top: 1px solid #282828; padding: 10px 16px 20px; z-index: 100; }
        .player-top { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
        .now-playing { display: flex; align-items: center; gap: 10px; flex: 1; min-width: 0; }
        .player-controls { display: flex; align-items: center; gap: 16px; }
        .p-btn { background: none; border: none; color: #fff; font-size: 20px; cursor: pointer; }
        audio { width: 100%; height: 36px; filter: invert(1) hue-rotate(180deg); }
        .status { color: #ff3b30; font-size: 13px; margin-bottom: 10px; font-weight: 500; }
    </style>
</head>
<body>

    <div class="header">
        <div class="logo">KRON <span>//</span></div>
        <select id="qualitySelect" class="quality-select" onchange="saveQuality()">
            <option value="low">⚡ Эконом (Трасса / Плохой инет)</option>
            <option value="med" selected>🎵 Стандарт (Баланс)</option>
            <option value="high">🎧 Высокое (Макс. звук)</option>
        </select>
    </div>

    <div class="tabs">
        <div class="tab active" onclick="switchTab('search', this)">🔍 Поиск и Волна</div>
        <div class="tab" onclick="switchTab('offline', this)">📥 Скачанное (Офлайн)</div>
        <div class="tab" onclick="switchTab('likes', this)">❤️ Любимое</div>
    </div>

    <div class="main">
        <div id="searchView">
            <div class="search-bar">
                <input type="text" id="query" placeholder="Трек или исполнитель..." onkeypress="if(event.key==='Enter') searchTracks()">
                <button onclick="searchTracks()">Найти</button>
            </div>
            <div class="wave-card">
                <div>
                    <div style="font-weight: 800; font-size: 18px;">Моя волна v4</div>
                    <div style="font-size: 12px; opacity: 0.9;">Умный подбор • Без цензуры и ВПН</div>
                </div>
                <button class="wave-btn" onclick="startWave()">▶ Поток</button>
            </div>
            <div class="status" id="status"></div>
            <div class="track-list" id="trackList"></div>
        </div>

        <div id="offlineView" style="display:none;">
            <div style="font-size: 13px; color: #888; margin-bottom: 12px;">Сохранено в телефон — играет в машине даже без интернета:</div>
            <div class="track-list" id="offlineList"></div>
        </div>

        <div id="likesView" style="display:none;">
            <div class="track-list" id="likesList"></div>
        </div>
    </div>

    <div class="bottom-player">
        <div class="player-top">
            <div class="now-playing">
                <div class="cover-wrap" style="width:42px;height:42px;">
                    <span id="pLetter">K</span>
                    <img id="pCoverImg" style="display:none;" onerror="this.style.display='none'">
                </div>
                <div class="track-text">
                    <div class="track-name" id="pTitle">KRON Music</div>
                    <div class="track-artist" id="pArtist">Готов к работе</div>
                </div>
            </div>
            <div class="player-controls">
                <button class="p-btn" onclick="playPrev()">⏮</button>
                <button class="p-btn" onclick="playNext()">⏭</button>
            </div>
        </div>
        <audio id="audio" controls playsinline onended="playNext()"></audio>
    </div>

    <script>
        let queue = [];
        let currentTrack = null;
        const CACHE_NAME = 'kron-audio-v10';

        let likedTracks = JSON.parse(localStorage.getItem('kron_likes') || '[]');
        let offlineMeta = JSON.parse(localStorage.getItem('kron_offline') || '[]');

        document.getElementById('qualitySelect').value = localStorage.getItem('kron_quality') || 'med';

        function saveQuality() {
            localStorage.setItem('kron_quality', document.getElementById('qualitySelect').value);
        }

        function getLetter(title) {
            if (!title || !title.trim()) return 'K';
            const ch = title.trim()[0].toUpperCase();
            return /[A-ZА-ЯЁ0-9]/.test(ch) ? ch : 'K';
        }

        function switchTab(tab, el) {
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            el.classList.add('active');
            document.getElementById('searchView').style.display = tab === 'search' ? 'block' : 'none';
            document.getElementById('offlineView').style.display = tab === 'offline' ? 'block' : 'none';
            document.getElementById('likesView').style.display = tab === 'likes' ? 'block' : 'none';
            if (tab === 'offline') renderList(offlineMeta, 'offlineList');
            if (tab === 'likes') renderList(likedTracks, 'likesList');
        }

        async function searchTracks() {
            const q = document.getElementById('query').value.trim();
            if (!q) return;
            document.getElementById('status').innerText = "Ищу треки и обложки...";
            try {
                const res = await fetch('/search', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({query: q})
                });
                const data = await res.json();
                document.getElementById('status').innerText = "";
                queue = data.tracks || [];
                renderList(queue, 'trackList');
            } catch (e) {
                document.getElementById('status').innerText = "Нет сети. Открой вкладку «Скачанное (Офлайн)»!";
            }
        }
"""
HTML_TEMPLATE += """
        function renderList(tracks, containerId) {
            const box = document.getElementById(containerId);
            box.innerHTML = '';
            tracks.forEach(t => {
                const isLiked = likedTracks.some(x => x.id === t.id);
                const isSaved = offlineMeta.some(x => x.id === t.id);
                const row = document.createElement('div');
                row.className = 'track-row';
                const safeTrack = JSON.stringify(t).replace(/'/g, "&#39;");
                const letter = getLetter(t.title);
                const imgHtml = t.cover 
                    ? `<img src="/cover_proxy?u=${encodeURIComponent(t.cover)}" onerror="this.style.display='none'">` 
                    : '';

                row.innerHTML = `
                    <div class="track-info" onclick='playTrack(${safeTrack})'>
                        <div class="cover-wrap">${letter}${imgHtml}</div>
                        <div class="track-text">
                            <div class="track-name">${t.title}</div>
                            <div class="track-artist">${t.artist} • ${t.duration}</div>
                        </div>
                    </div>
                    <div class="actions">
                        <button class="icon-btn ${isSaved ? 'saved' : ''}" onclick='downloadOffline(${safeTrack}, this)' title="Скачать в телефон">⬇️</button>
                        <button class="icon-btn ${isLiked ? 'active' : ''}" onclick='toggleLike(${safeTrack}, this)'>${isLiked ? '❤️' : '🤍'}</button>
                    </div>
                `;
                box.appendChild(row);
            });
        }

        async function playTrack(track) {
            currentTrack = track;
            document.getElementById('pTitle').innerText = track.title;
            document.getElementById('pArtist').innerText = "Ищу аудиопоток...";
            document.getElementById('pLetter').innerText = getLetter(track.title);
            
            const pImg = document.getElementById('pCoverImg');
            if (track.cover) {
                pImg.src = `/cover_proxy?u=${encodeURIComponent(track.cover)}`;
                pImg.style.display = 'block';
            } else {
                pImg.style.display = 'none';
            }

            const audio = document.getElementById('audio');

            if ('caches' in window) {
                const cache = await caches.open(CACHE_NAME);
                const cachedResponse = await cache.match(track.id);
                if (cachedResponse) {
                    const blob = await cachedResponse.blob();
                    if (blob.size > 15000) {
                        audio.src = URL.createObjectURL(blob);
                        audio.play();
                        document.getElementById('pArtist').innerText = track.artist + " (Офлайн)";
                        setupMediaSession(track);
                        return;
                    }
                }
            }

            try {
                const quality = document.getElementById('qualitySelect').value;
                const searchQuery = `${track.artist} - ${track.title}`;
                
                const prepRes = await fetch('/prepare_stream', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({q_text: searchQuery, sc_url: track.sc_url || '', q: quality})
                });
                const prep = await prepRes.json();

                if (!prep.ok) {
                    document.getElementById('pArtist').innerText = "Ошибка: " + (prep.error || "трек не найден");
                    return;
                }

                document.getElementById('pArtist').innerText = "Запускаю звук...";
                audio.onplaying = () => {
                    document.getElementById('pArtist').innerText = track.artist;
                };
                audio.onerror = () => {
                    document.getElementById('pArtist').innerText = "Браузер не смог открыть поток";
                };

                audio.src = prep.proxy_url;
                audio.load();
                await audio.play();
                setupMediaSession(track);
            } catch (e) {
                document.getElementById('pArtist').innerText = "Нажми ▶ в плеере ниже";
            }
        }

        async function downloadOffline(track, btn) {
            if (offlineMeta.some(x => x.id === track.id)) return;
            if (btn) btn.innerText = "⏳";
            try {
                const quality = document.getElementById('qualitySelect').value;
                const searchQuery = `${track.artist} - ${track.title}`;
                const prepRes = await fetch('/prepare_stream', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({q_text: searchQuery, sc_url: track.sc_url || '', q: quality})
                });
                const prep = await prepRes.json();
                if (!prep.ok) { if (btn) btn.innerText = "❌"; return; }

                const response = await fetch(prep.proxy_url);
                if (response.ok && 'caches' in window) {
                    const clone = response.clone();
                    const blob = await clone.blob();
                    if (blob.size > 15000) {
                        const cache = await caches.open(CACHE_NAME);
                        await cache.put(track.id, response);
                        offlineMeta.push(track);
                        localStorage.setItem('kron_offline', JSON.stringify(offlineMeta));
                        if (btn) { btn.innerText = "✅"; btn.classList.add('saved'); }
                    } else if (btn) {
                        btn.innerText = "❌";
                    }
                }
            } catch (e) {
                if (btn) btn.innerText = "⬇️";
            }
        }

        function toggleLike(track, btn) {
            const idx = likedTracks.findIndex(x => x.id === track.id);
            if (idx > -1) { likedTracks.splice(idx, 1); btn.innerText = '🤍'; btn.classList.remove('active'); }
            else { likedTracks.push(track); btn.innerText = '❤️'; btn.classList.add('active'); }
            localStorage.setItem('kron_likes', JSON.stringify(likedTracks));
        }

        async function startWave() {
            const baseTrack = likedTracks.length > 0 
                ? likedTracks[Math.floor(Math.random() * likedTracks.length)] 
                : (currentTrack || {artist: 'Miyagi'});

            document.getElementById('status').innerText = "Подбираю похожие треки...";
            const res = await fetch('/smart_wave', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({artist: baseTrack.artist})
            });
            const data = await res.json();
            document.getElementById('status').innerText = "";
            queue = data.tracks || [];
            renderList(queue, 'trackList');
            if (queue.length > 0) playTrack(queue[0]);
        }

        function playNext() {
            const list = queue.length > 0 ? queue : offlineMeta;
            if (!currentTrack || list.length === 0) return startWave();
            const idx = list.findIndex(t => t.id === currentTrack.id);
            if (idx > -1 && idx + 1 < list.length) playTrack(list[idx + 1]);
            else startWave();
        }

        function playPrev() {
            const list = queue.length > 0 ? queue : offlineMeta;
            const idx = list.findIndex(t => t.id === currentTrack.id);
            if (idx > 0) playTrack(list[idx - 1]);
        }

        function setupMediaSession(track) {
            if ('mediaSession' in navigator) {
                navigator.mediaSession.metadata = new MediaMetadata({
                    title: track.title,
                    artist: track.artist,
                    album: 'KRON Music'
                });
                navigator.mediaSession.setActionHandler('nexttrack', playNext);
                navigator.mediaSession.setActionHandler('previoustrack', playPrev);
            }
        }
    </script>
</body>
</html>
"""

def format_duration(sec):
    if not sec: return ""
    m, s = divmod(int(sec), 60)
    return f"{m}:{s:02d}"

def fetch_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return json.loads(urllib.request.urlopen(req, timeout=6).read().decode('utf-8'))

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/manifest.json')
def manifest():
    return send_from_directory('.', 'manifest.json')

@app.route('/cover_proxy')
def cover_proxy():
    img_url = urllib.parse.unquote(request.args.get('u', '')).strip()
    if not img_url.startswith('http'):
        return Response("No image", status=404)
    try:
        req = urllib.request.Request(img_url, headers={'User-Agent': 'Mozilla/5.0'})
        resp = urllib.request.urlopen(req, timeout=5)
        return Response(resp.read(), content_type=resp.headers.get('Content-Type', 'image/jpeg'))
    except Exception:
        return Response("Error", status=404)

@app.route('/search', methods=['POST'])
def search():
    query = request.json.get('query', '').strip()
    tracks = []

    try:
        url = "https://" + ITUNES_HOST + "/search?" + urllib.parse.urlencode({"term": query, "media": "music", "limit": 8})
        data = fetch_json(url)
        for item in data.get('results', []):
            art = item.get('artworkUrl100', '').replace('100x100bb', '300x300bb')
            tracks.append({
                'id': f"it_{item.get('trackId')}",
                'title': item.get('trackName'),
                'artist': item.get('artistName', 'KRON Artist'),
                'cover': art,
                'duration': format_duration((item.get('trackTimeMillis') or 0) // 1000),
                'sc_url': ''
            })
    except Exception:
        pass

    if not tracks:
        try:
            url = "https://" + DEEZER_HOST + "/search?" + urllib.parse.urlencode({"q": query, "limit": 8})
            data = fetch_json(url)
            for item in data.get('data', []):
                tracks.append({
                    'id': f"dz_{item.get('id')}",
                    'title': item.get('title'),
                    'artist': item.get('artist', {}).get('name', 'KRON Artist'),
                    'cover': item.get('album', {}).get('cover_medium', ''),
                    'duration': format_duration(item.get('duration', 0)),
                    'sc_url': ''
                })
        except Exception:
            pass

    if not tracks:
        try:
            opts = {'quiet': True, 'extract_flat': True, 'socket_timeout': 8}
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(f"scsearch6:{query}", download=False)
                for entry in info.get('entries', []):
                    dur = entry.get('duration') or 0
                    if dur and dur < 45:
                        continue
                    tracks.append({
                        'id': f"sc_{entry.get('id')}",
                        'title': entry.get('title'),
                        'artist': entry.get('uploader') or 'KRON Underground',
                        'cover': entry.get('thumbnail') or '',
                        'duration': format_duration(dur),
                        'sc_url': entry.get('url')
                    })
        except Exception:
            pass

    return jsonify({'tracks': tracks})

def resolve_direct_audio(page_url, q):
    opts = {'quiet': True, 'noplaylist': True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(page_url, download=False)
        formats = info.get('formats', [])
        
        direct = [
            f for f in formats 
            if f.get('acodec') != 'none' 
            and f.get('url') 
            and 'm3u8' not in f.get('protocol', '') 
            and '.m3u8' not in f.get('url', '')
        ]
        if direct:
            idx = 0 if q == 'low' else (-1 if q == 'high' else len(direct) // 2)
            chosen = direct[idx]
            ext = chosen.get('ext', 'mp3')
            mime = 'audio/mp4' if ext in ('m4a', 'mp4') else ('audio/ogg' if ext in ('opus', 'ogg') else 'audio/mpeg')
            return chosen['url'], mime
    return None, None

@app.route('/prepare_stream', methods=['POST'])
def prepare_stream():
    data = request.json
    q_text = data.get('q_text', '').strip()
    sc_url = data.get('sc_url', '').strip()
    q = data.get('q', 'med')

    opts = {'quiet': True, 'extract_flat': True, 'socket_timeout': 8}
    try:
        if sc_url:
            direct_url, mime = resolve_direct_audio(sc_url, q)
            if direct_url:
                return jsonify({'ok': True, 'proxy_url': f"/pipe?u={urllib.parse.quote(direct_url, safe='')}&m={urllib.parse.quote(mime)}"})

        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"scsearch5:{q_text}", download=False)
            for entry in info.get('entries', []):
                dur = entry.get('duration') or 0
                if dur and dur < 50:
                    continue
                if entry.get('url'):
                    try:
                        direct_url, mime = resolve_direct_audio(entry['url'], q)
                        if direct_url:
                            return jsonify({'ok': True, 'proxy_url': f"/pipe?u={urllib.parse.quote(direct_url, safe='')}&m={urllib.parse.quote(mime)}"})
                    except Exception:
                        continue

        with yt_dlp.YoutubeDL(opts) as ydl:
            yt_info = ydl.extract_info(f"ytsearch3:{q_text} audio", download=False)
            for entry in yt_info.get('entries', []):
                if entry.get('url'):
                    try:
                        direct_url, mime = resolve_direct_audio(entry['url'], q)
                        if direct_url:
                            return jsonify({'ok': True, 'proxy_url': f"/pipe?u={urllib.parse.quote(direct_url, safe='')}&m={urllib.parse.quote(mime)}"})
                    except Exception:
                        continue

        return jsonify({'ok': False, 'error': 'Источники не отдали прямой поток'})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)[:60]})

@app.route('/pipe')
def pipe():
    target_url = urllib.parse.unquote(request.args.get('u', ''))
    mime = urllib.parse.unquote(request.args.get('m', 'audio/mpeg'))
    if not target_url.startswith('http'):
        return Response("Bad URL", status=400)

    headers = {'User-Agent': 'Mozilla/5.0'}
    if request.headers.get('Range'):
        headers['Range'] = request.headers.get('Range')

    try:
        req = urllib.request.Request(target_url, headers=headers)
        resp = urllib.request.urlopen(req, timeout=10)
        
        resp_headers = {
            'Content-Type': resp.headers.get('Content-Type', mime),
            'Accept-Ranges': 'bytes'
        }
        if resp.headers.get('Content-Length'):
            resp_headers['Content-Length'] = resp.headers.get('Content-Length')
        if resp.headers.get('Content-Range'):
            resp_headers['Content-Range'] = resp.headers.get('Content-Range')

        def generate():
            while True:
                chunk = resp.read(32768)
                if not chunk:
                    break
                yield chunk

        return Response(generate(), status=resp.getcode(), headers=resp_headers)
    except Exception as e:
        return Response(str(e), status=502)

@app.route('/smart_wave', methods=['POST'])
def smart_wave():
    artist = request.json.get('artist', 'Miyagi').strip()
    tracks = []
    try:
        url = "https://" + ITUNES_HOST + "/search?" + urllib.parse.urlencode({"term": artist, "media": "music", "limit": 15})
        data = fetch_json(url)
        results = data.get('results', [])
        random.shuffle(results)
        for item in results[:8]:
            art = item.get('artworkUrl100', '').replace('100x100bb', '300x300bb')
            tracks.append({
                'id': f"it_{item.get('trackId')}",
                'title': item.get('trackName'),
                'artist': item.get('artistName', artist),
                'cover': art,
                'duration': format_duration((item.get('trackTimeMillis') or 0) // 1000),
                'sc_url': ''
            })
    except Exception:
        pass
    return jsonify({'tracks': tracks})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
