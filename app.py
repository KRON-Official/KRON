from flask import Flask, render_template_string, request, jsonify, Response, send_from_directory
import yt_dlp
import urllib.request
import random
import os

app = Flask(__name__)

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

        .main { flex: 1; padding: 16px; overflow-y: auto; padding-bottom: 140px; }
        .search-bar { display: flex; gap: 8px; margin-bottom: 16px; }
        .search-bar input { flex: 1; padding: 12px 16px; border-radius: 12px; border: none; background: #1e1e1e; color: #fff; font-size: 15px; outline: none; }
        .search-bar button { padding: 12px 20px; border-radius: 12px; border: none; background: #ff3b30; color: #fff; font-weight: bold; cursor: pointer; }

        .wave-card { background: linear-gradient(135deg, #ff3b30, #7a140e); padding: 20px; border-radius: 16px; margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center; }
        .wave-btn { background: #fff; color: #000; border: none; padding: 10px 18px; border-radius: 25px; font-weight: 800; font-size: 14px; cursor: pointer; }

        .track-list { display: flex; flex-direction: column; gap: 8px; }
        .track-row { display: flex; align-items: center; justify-content: space-between; padding: 10px; border-radius: 12px; background: #141414; }
        .track-info { display: flex; align-items: center; gap: 12px; flex: 1; min-width: 0; cursor: pointer; }
        .track-cover { width: 48px; height: 48px; border-radius: 8px; background: #252525; object-fit: cover; flex-shrink: 0; }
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
        audio { width: 100%; height: 34px; filter: invert(1) hue-rotate(180deg); }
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
                    <div style="font-weight: 800; font-size: 18px;">Моя волна</div>
                    <div style="font-size: 12px; opacity: 0.9;">Без цензуры • Умный поток</div>
                </div>
                <button class="wave-btn" onclick="startWave()">▶ Поток</button>
            </div>
            <div class="status" id="status"></div>
            <div class="track-list" id="trackList"></div>
        </div>

        <div id="offlineView" style="display:none;">
            <div style="font-size: 13px; color: #888; margin-bottom: 12px;">Эти треки сохранены в память телефона и играют в машине без интернета:</div>
            <div class="track-list" id="offlineList"></div>
        </div>

        <div id="likesView" style="display:none;">
            <div class="track-list" id="likesList"></div>
        </div>
    </div>

    <div class="bottom-player">
        <div class="player-top">
            <div class="now-playing">
                <img id="pCover" class="track-cover" style="width:40px;height:40px;" src="https://flaticon.com">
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
        const CACHE_NAME = 'kron-audio-cache-v2';

        // Очищаем старый битый кэш v1 при запуске
        if ('caches' in window) {
            caches.delete('kron-audio-cache-v1');
        }
        if (!localStorage.getItem('kron_cache_v2_ready')) {
            localStorage.removeItem('kron_offline');
            localStorage.setItem('kron_cache_v2_ready', '1');
        }

        let likedTracks = JSON.parse(localStorage.getItem('kron_likes') || '[]');
        let offlineMeta = JSON.parse(localStorage.getItem('kron_offline') || '[]');

        document.getElementById('qualitySelect').value = localStorage.getItem('kron_quality') || 'med';

        function saveQuality() {
            localStorage.setItem('kron_quality', document.getElementById('qualitySelect').value);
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
            document.getElementById('status').innerText = "Ищу треки без цензуры...";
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
                document.getElementById('status').innerText = "Нет сети. Перейди во вкладку «Скачанное (Офлайн)»!";
            }
        }

        function renderList(tracks, containerId) {
            const box = document.getElementById(containerId);
            box.innerHTML = '';
            tracks.forEach(t => {
                const isLiked = likedTracks.some(x => x.id === t.id);
                const isSaved = offlineMeta.some(x => x.id === t.id);
                const row = document.createElement('div');
                row.className = 'track-row';
                const safeTrack = JSON.stringify(t).replace(/'/g, "&#39;");
                row.innerHTML = `
                    <div class="track-info" onclick='playTrack(${safeTrack})'>
                        <img class="track-cover" src="${t.cover || 'https://flaticon.com'}">
                        <div class="track-text">
                            <div class="track-name">${t.title}</div>
                            <div class="track-artist">${t.artist} • ${t.duration}</div>
                        </div>
                    </div>
                    <div class="actions">
                        <button class="icon-btn ${isSaved ? 'saved' : ''}" onclick='downloadOffline(${safeTrack}, this)' title="Сохранить в телефон">⬇️</button>
                        <button class="icon-btn ${isLiked ? 'active' : ''}" onclick='toggleLike(${safeTrack}, this)'>${isLiked ? '❤️' : '🤍'}</button>
                    </div>
                `;
                box.appendChild(row);
            });
        }

        async function playTrack(track) {
            currentTrack = track;
            document.getElementById('pTitle').innerText = track.title;
            document.getElementById('pArtist').innerText = "Загружаю поток...";
            if (track.cover) document.getElementById('pCover').src = track.cover;

            const audio = document.getElementById('audio');
            const quality = document.getElementById('qualitySelect').value;
            const streamUrl = `/proxy_audio?url=${encodeURIComponent(track.webpage_url)}&q=${quality}`;

            // Проверяем валидный офлайн-кэш
            if ('caches' in window) {
                const cache = await caches.open(CACHE_NAME);
                const cachedResponse = await cache.match(track.id);
                if (cachedResponse) {
                    const blob = await cachedResponse.blob();
                    if (blob.size > 10000) {
                        audio.src = URL.createObjectURL(blob);
                        audio.play();
                        document.getElementById('pArtist').innerText = track.artist + " (Офлайн)";
                        setupMediaSession(track);
                        return;
                    } else {
                        await cache.delete(track.id);
                    }
                }
            }

            audio.onerror = () => {
                document.getElementById('pArtist').innerText = "Трек недоступен, выбери другой";
            };

            audio.onplaying = () => {
                document.getElementById('pArtist').innerText = track.artist;
                downloadOffline(track, null, true);
            };

            audio.src = streamUrl;
            audio.load();
            audio.play().catch(() => {
                document.getElementById('pArtist').innerText = "Нажми ▶ в плеере ниже";
            });
            setupMediaSession(track);
        }

        async function downloadOffline(track, btn, silent = false) {
            if (offlineMeta.some(x => x.id === track.id)) return;
            if (!silent && btn) btn.innerText = "⏳";
            try {
                const quality = document.getElementById('qualitySelect').value;
                const streamUrl = `/proxy_audio?url=${encodeURIComponent(track.webpage_url)}&q=${quality}`;
                const response = await fetch(streamUrl);
                if (response.ok && 'caches' in window) {
                    const clone = response.clone();
                    const blob = await clone.blob();
                    // Сохраняем ТОЛЬКО если файл реально скачался (больше 15 КБ)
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
            const seed = likedTracks.length > 0 ? likedTracks[Math.floor(Math.random() * likedTracks.length)].title : "phonk";
            document.getElementById('status').innerText = "Запускаю волну...";
            const res = await fetch('/recommend', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({seed: seed})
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
                    album: 'KRON Music',
                    artwork: [{ src: track.cover || 'https://flaticon.com', sizes: '512x512', type: 'image/png' }]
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

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/manifest.json')
def manifest():
    return send_from_directory('.', 'manifest.json')

@app.route('/search', methods=['POST'])
def search():
    query = request.json.get('query', '')
    opts = {'quiet': True, 'extract_flat': True, 'socket_timeout': 8}
    tracks = []
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(f"scsearch8:{query}", download=False)
        for entry in info.get('entries', []):
            # Пропускаем превью-отрывки по 30 сек, берем полные треки
            dur = entry.get('duration') or 0
            if dur and dur < 45:
                continue
            tracks.append({
                'id': str(entry.get('id') or entry.get('url')),
                'title': entry.get('title'),
                'artist': entry.get('uploader') or 'KRON Artist',
                'webpage_url': entry.get('url'),
                'cover': entry.get('thumbnail'),
                'duration': format_duration(dur)
            })
    return jsonify({'tracks': tracks})

@app.route('/proxy_audio')
def proxy_audio():
    page_url = request.args.get('url')
    q = request.args.get('q', 'med')
    if not page_url:
        return Response("No URL", status=400)

    opts = {'quiet': True, 'noplaylist': True}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(page_url, download=False)
            formats = info.get('formats', [])
            headers = info.get('http_headers', {'User-Agent': 'Mozilla/5.0'})
            
            # Берем только прямые прогрессивные MP3/M4A потоки (не m3u8)
            direct_formats = [
                f for f in formats 
                if f.get('acodec') != 'none' 
                and f.get('url') 
                and 'm3u8' not in f.get('protocol', '')
                and '.m3u8' not in f.get('url', '')
            ]
            
            if direct_formats:
                if q == 'low':
                    chosen = direct_formats[0]
                elif q == 'high':
                    chosen = direct_formats[-1]
                else:
                    chosen = direct_formats[len(direct_formats) // 2]
                direct_url = chosen.get('url')
            else:
                direct_url = info.get('url')

        # Пробрасываем Range-заголовок (критично для iPhone Safari и перемотки)
        range_header = request.headers.get('Range')
        if range_header:
            headers['Range'] = range_header

        req = urllib.request.Request(direct_url, headers=headers)
        resp = urllib.request.urlopen(req, timeout=10)
        
        resp_headers = {
            'Content-Type': resp.headers.get('Content-Type', 'audio/mpeg'),
            'Accept-Ranges': 'bytes'
        }
        if resp.headers.get('Content-Length'):
            resp_headers['Content-Length'] = resp.headers.get('Content-Length')
        if resp.headers.get('Content-Range'):
            resp_headers['Content-Range'] = resp.headers.get('Content-Range')

        def generate():
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                yield chunk

        return Response(generate(), status=resp.getcode(), headers=resp_headers)
    except Exception as e:
        return Response(str(e), status=502)

@app.route('/recommend', methods=['POST'])
def recommend():
    seed = request.json.get('seed', 'phonk').split('-')[0].strip()
    opts = {'quiet': True, 'extract_flat': True, 'socket_timeout': 8}
    tracks = []
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(f"scsearch10:{seed}", download=False)
        entries = [e for e in info.get('entries', []) if (e.get('duration') or 0) >= 45]
        random.shuffle(entries)
        for entry in entries[:6]:
            tracks.append({
                'id': str(entry.get('id') or entry.get('url')),
                'title': entry.get('title'),
                'artist': entry.get('uploader') or 'KRON Wave',
                'webpage_url': entry.get('url'),
                'cover': entry.get('thumbnail'),
                'duration': format_duration(entry.get('duration'))
            })
    return jsonify({'tracks': tracks})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
