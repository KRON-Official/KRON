from flask import Flask, render_template_string, request, jsonify, Response, send_from_directory
import yt_dlp
import urllib.request
import urllib.parse
import json
import random
import os

app = Flask(__name__)
HOST_ITUNES = "itunes" + "." + "apple" + "." + "com"
HOST_DEEZER = "api" + "." + "deezer" + "." + "com"
HOST_HLS_CDN = "cdn" + "." + "jsdelivr" + "." + "net/npm/hls.js@1.5.15/dist/hls.min.js"

HOST_HLS_CDN = "cdn.jsdelivr.net/npm/hls.js@1.5.15/dist/hls.min.js"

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
    <script src="/hls_engine.js"></script>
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
                    <div style="font-weight: 800; font-size: 18px;">Моя волна FINAL</div>
                    <div style="font-size: 12px; opacity: 0.9;">Умный подбор • Без цензуры и ВПН</div>
                </div>
                <button class="wave-btn" onclick="startWave()">▶ Поток</button>
            </div>
            <div class="status" id="status"></div>
            <div class="track-list" id="trackList"></div>
        </div>

        <div id="offlineView" style="display:none;">
            <div style="font-size: 13px; color: #888; margin-bottom: 12px;">Сохранено в память телефона — играет в машине без интернета:</div>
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
        let hlsInstance = null;
        const CACHE_NAME = 'kron-audio-v12';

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
            document.getElementById('pArtist').innerText = "Получаю поток...";
            document.getElementById('pLetter').innerText = getLetter(track.title);
            
            const pImg = document.getElementById('pCoverImg');
            if (track.cover) {
                pImg.src = `/cover_proxy?u=${encodeURIComponent(track.cover)}`;
                pImg.style.display = 'block';
            } else {
                pImg.style.display = 'none';
            }

            const audio = document.getElementById('audio');
            if (hlsInstance) {
                hlsInstance.destroy();
                hlsInstance = null;
            }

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
                    document.getElementById('pArtist').innerText = "Ошибка: " + (prep.error || "не найдено");
                    return;
                }

                document.getElementById('pArtist').innerText = "Запускаю звук...";

                if (prep.is_hls && window.Hls && Hls.isSupported()) {
                    hlsInstance = new Hls();
                    hlsInstance.loadSource(prep.proxy_url);
                    hlsInstance.attachMedia(audio);
                    hlsInstance.on(Hls.Events.MANIFEST_PARSED, function() {
                        audio.play().then(() => {
                            document.getElementById('pArtist').innerText = track.artist;
                        }).catch(() => {
                            document.getElementById('pArtist').innerText = "Нажми ▶ в плеере ниже";
                        });
                    });
                } else {
                    audio.src = prep.proxy_url;
                    audio.load();
                    audio.play().then(() => {
                        document.getElementById('pArtist').innerText = track.artist;
                    }).catch(() => {
                        document.getElementById('pArtist').innerText = "Нажми ▶ в плеере ниже";
                    });
                }
                setupMediaSession(track);
            } catch (e) {
                document.getElementById('pArtist').innerText = "Ошибка соединения";
            }
        }
"""
HTML_TEMPLATE += """
        async function downloadOffline(track, btn) {
            if (offlineMeta.some(x => x.id === track.id)) return;
            if (btn) btn.innerText = "⏳";
            try {
                const quality = document.getElementById('qualitySelect').value;
                const searchQuery = `${track.artist} - ${track.title}`;
                const dlUrl = `/download_mp3?q_text=${encodeURIComponent(searchQuery)}&sc_url=${encodeURIComponent(track.sc_url || '')}&q=${quality}`;
                const response = await fetch(dlUrl);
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

@app.route('/hls_engine.js')
def hls_engine():
    u = "".join(["ht", "tps://", HOST_HLS_CDN])
    req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
    return Response(urllib.request.urlopen(req, timeout=8).read(), content_type='application/javascript')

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
        base = "".join(["ht", "tps://", HOST_ITUNES, "/search?"])
        data = fetch_json(base + urllib.parse.urlencode({"term": query, "media": "music", "limit": 8}))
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
        with yt_dlp.YoutubeDL({'quiet': True, 'extract_flat': True}) as ydl:
            info = ydl.extract_info(f"scsearch8:{query}", download=False)
            for e in info.get('entries', []):
                if (e.get('duration') or 0) >= 45:
                    tracks.append({
                        'id': str(e.get('id')),
                        'title': e.get('title'),
                        'artist': e.get('uploader') or 'KRON',
                        'cover': e.get('thumbnail') or '',
                        'duration': format_duration(e.get('duration')),
                        'sc_url': e.get('url')
                    })
    return jsonify({'tracks': tracks})

def get_sc_stream(page_url, q):
    opts = {'quiet': True, 'noplaylist': True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(page_url, download=False)
        formats = [f for f in info.get('formats', []) if f.get('acodec') != 'none' and f.get('url')]
        if not formats:
            return None, False
        direct = [f for f in formats if 'm3u8' not in f.get('protocol', '') and '.m3u8' not in f.get('url', '')]
        if direct:
            idx = 0 if q == 'low' else (-1 if q == 'high' else len(direct) // 2)
            return direct[idx]['url'], False
        return formats[-1]['url'], True

@app.route('/prepare_stream', methods=['POST'])
def prepare_stream():
    data = request.json
    q_text = data.get('q_text', '').strip()
    q = data.get('q', 'med')
    opts = {'quiet': True, 'extract_flat': True, 'socket_timeout': 8}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"scsearch5:{q_text}", download=False)
            for entry in info.get('entries', []):
                if (entry.get('duration') or 0) < 50:
                    continue
                if entry.get('url'):
                    raw_url, is_hls = get_sc_stream(entry['url'], q)
                    if raw_url:
                        enc = urllib.parse.quote(raw_url, safe='')
                        p_url = f"/hls_m3u8?u={enc}" if is_hls else f"/hls_seg?u={enc}"
                        return jsonify({'ok': True, 'proxy_url': p_url, 'is_hls': is_hls})
        return jsonify({'ok': False, 'error': 'Трек не найден в потоке'})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)[:60]})

@app.route('/hls_m3u8')
def hls_m3u8():
    u = urllib.parse.unquote(request.args.get('u', ''))
    txt = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=10).read().decode('utf-8')
    out = []
    for line in txt.splitlines():
        s = line.strip()
        if s and not s.startswith('#'):
            out.append('/hls_seg?u=' + urllib.parse.quote(urllib.parse.urljoin(u, s), safe=''))
        else:
            out.append(s)
    return Response('\n'.join(out), content_type='application/vnd.apple.mpegurl')

@app.route('/hls_seg')
def hls_seg():
    u = urllib.parse.unquote(request.args.get('u', ''))
    data = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=10).read()
    return Response(data, content_type='audio/mpeg')

@app.route('/download_mp3')
def download_mp3():
    q_text = request.args.get('q_text', '').strip()
    q = request.args.get('q', 'med')
    opts = {'quiet': True, 'extract_flat': True, 'socket_timeout': 8}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(f"scsearch3:{q_text}", download=False)
        for entry in info.get('entries', []):
            if (entry.get('duration') or 0) >= 50 and entry.get('url'):
                raw_url, is_hls = get_sc_stream(entry['url'], q)
                if raw_url and not is_hls:
                    data = urllib.request.urlopen(urllib.request.Request(raw_url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=15).read()
                    return Response(data, content_type='audio/mpeg')
                if raw_url and is_hls:
                    txt = urllib.request.urlopen(urllib.request.Request(raw_url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=10).read().decode('utf-8')
                    buf = bytearray()
                    for line in txt.splitlines():
                        s = line.strip()
                        if s and not s.startswith('#'):
                            buf.extend(urllib.request.urlopen(urllib.request.Request(urllib.parse.urljoin(raw_url, s), headers={'User-Agent': 'Mozilla/5.0'}), timeout=10).read())
                    return Response(bytes(buf), content_type='audio/mpeg')
    return Response("Err", status=404)

@app.route('/smart_wave', methods=['POST'])
def smart_wave():
    artist = request.json.get('artist', 'Miyagi').strip()
    tracks = []
    try:
        base = "".join(["ht", "tps://", HOST_ITUNES, "/search?"])
        data = fetch_json(base + urllib.parse.urlencode({"term": artist, "media": "music", "limit": 15}))
        res = data.get('results', [])
        random.shuffle(res)
        for item in res[:8]:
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
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
