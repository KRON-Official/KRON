from flask import Flask, render_template_string, request, jsonify, Response, send_from_directory
import yt_dlp
import urllib.request
import urllib.parse
import json
import random
import os

app = Flask(__name__)

# Конструируем домены безопасно, чтобы ни одна ссылка не повредилась при копировании
DEEZER_API = "https://" + "deezer.com"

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
                    <div style="font-weight: 800; font-size: 18px;">Моя волна</div>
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
                <img id="pCover" class="track-cover" style="width:42px;height:42px;" src="">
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
        const CACHE_NAME = 'kron-audio-v7';

        let likedTracks = JSON.parse(localStorage.getItem('kron_likes') || '[]');
        let offlineMeta = JSON.parse(localStorage.getItem('kron_offline') || '[]');

        document.getElementById('qualitySelect').value = localStorage.getItem('kron_quality') || 'med';

        // Встроенный генератор красивой обложки KRON (работает всегда, даже без интернета)
        function makeFallbackCover(title) {
            const letter = (title && title.trim() ? title.trim()[0].toUpperCase() : 'K');
            const svg = `<svg xmlns='http://w3.org' width='200' height='200' viewBox='0 0 200 200'>
                <defs><linearGradient id='g' x1='0%' y1='0%' x2='100%' y2='100%'>
                    <stop offset='0%' stop-color='#ff3b30'/><stop offset='100%' stop-color='#18181b'/>
                </linearGradient></defs>
                <rect width='200' height='200' fill='url(#g)'/>
                <text x='50%' y='54%' dominant-baseline='middle' text-anchor='middle' fill='#ffffff' font-family='sans-serif' font-weight='900' font-size='90'>${letter}</text>
                <text x='50%' y='86%' dominant-baseline='middle' text-anchor='middle' fill='rgba(255,255,255,0.65)' font-family='sans-serif' font-weight='700' font-size='15' letter-spacing='3'>KRON</text>
            </svg>`;
            return 'data:image/svg+xml;utf8,' + encodeURIComponent(svg);
        }

        document.getElementById('pCover').src = makeFallbackCover('KRON');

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

        function renderList(tracks, containerId) {
            const box = document.getElementById(containerId);
            box.innerHTML = '';
            tracks.forEach(t => {
                const isLiked = likedTracks.some(x => x.id === t.id);
                const isSaved = offlineMeta.some(x => x.id === t.id);
                const row = document.createElement('div');
                row.className = 'track-row';
                const safeTrack = JSON.stringify(t).replace(/'/g, "&#39;");
                const fallback = makeFallbackCover(t.title);
                const coverSrc = t.cover ? `/cover_proxy?u=${encodeURIComponent(t.cover)}` : fallback;

                row.innerHTML = `
                    <div class="track-info" onclick='playTrack(${safeTrack})'>
                        <img class="track-cover" src="${coverSrc}" onerror="this.onerror=null;this.src='${fallback}';">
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
            document.getElementById('pArtist').innerText = "Ищу оригинал без цензуры (3-5 сек)...";
            
            const fallback = makeFallbackCover(track.title);
            const pCover = document.getElementById('pCover');
            pCover.onerror = () => { pCover.src = fallback; };
            pCover.src = track.cover ? `/cover_proxy?u=${encodeURIComponent(track.cover)}` : fallback;

            const audio = document.getElementById('audio');

            // 1. Проверяем офлайн-кэш
            if ('caches' in window) {
                const cache = await caches.open(CACHE_NAME);
                const cachedResponse = await cache.match(track.id);
                if (cachedResponse) {
                    const blob = await cachedResponse.blob();
                    if (blob.size > 20000) {
                        audio.src = URL.createObjectURL(blob);
                        audio.play();
                        document.getElementById('pArtist').innerText = track.artist + " (Офлайн)";
                        setupMediaSession(track);
                        return;
                    }
                }
            }

            // 2. Грузим чистый MP3 через сервер Render
            const quality = document.getElementById('qualitySelect').value;
            const searchQuery = `${track.artist} - ${track.title}`;
            const streamUrl = `/get_mp3?q_text=${encodeURIComponent(searchQuery)}&sc_url=${encodeURIComponent(track.sc_url || '')}&q=${quality}`;

            audio.oncanplay = () => {
                document.getElementById('pArtist').innerText = track.artist;
            };
            audio.onerror = () => {
                document.getElementById('pArtist').innerText = "Не удалось загрузить этот трек, выбери другой";
            };

            audio.src = streamUrl;
            audio.load();
            audio.play().catch(() => {
                document.getElementById('pArtist').innerText = "Нажми ▶ в плеере ниже";
            });
            setupMediaSession(track);
        }

        async function downloadOffline(track, btn) {
            if (offlineMeta.some(x => x.id === track.id)) return;
            if (btn) btn.innerText = "⏳";
            try {
                const quality = document.getElementById('qualitySelect').value;
                const searchQuery = `${track.artist} - ${track.title}`;
                const dlUrl = `/get_mp3?q_text=${encodeURIComponent(searchQuery)}&sc_url=${encodeURIComponent(track.sc_url || '')}&q=${quality}`;
                const response = await fetch(dlUrl);
                if (response.ok && 'caches' in window) {
                    const clone = response.clone();
                    const blob = await clone.blob();
                    if (blob.size > 20000) {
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
                : (currentTrack || {artist: 'Miyagi', artist_id: ''});

            document.getElementById('status').innerText = "Умный алгоритм подбирает волну...";
            const res = await fetch('/smart_wave', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({artist: baseTrack.artist, artist_id: baseTrack.artist_id || ''})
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
    return json.loads(urllib.request.urlopen(req, timeout=5).read().decode('utf-8'))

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
        resp = urllib.request.urlopen(req, timeout=4)
        return Response(resp.read(), content_type=resp.headers.get('Content-Type', 'image/jpeg'))
    except Exception:
        return Response("Error", status=404)

@app.route('/search', methods=['POST'])
def search():
    query = request.json.get('query', '').strip()
    tracks = []
    
    # 1. Ищем через Deezer API (точные названия, артисты, обложки и ID для рекомендаций)
    try:
        data = fetch_json(f"{DEEZER_API}/search?q={urllib.parse.quote(query)}&limit=8")
        for item in data.get('data', []):
            tracks.append({
                'id': f"dz_{item['id']}",
                'title': item.get('title'),
                'artist': item.get('artist', {}).get('name', 'KRON Artist'),
                'artist_id': str(item.get('artist', {}).get('id', '')),
                'cover': item.get('album', {}).get('cover_medium', ''),
                'duration': format_duration(item.get('duration', 0)),
                'sc_url': ''
            })
    except Exception:
        pass

    # 2. Если редкий ремикс/андеграунд и в Deezer нет — ищем напрямую на SoundCloud
    if not tracks:
        opts = {'quiet': True, 'extract_flat': True, 'socket_timeout': 8}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"scsearch8:{query}", download=False)
            for entry in info.get('entries', []):
                dur = entry.get('duration') or 0
                if dur and dur < 45:
                    continue
                tracks.append({
                    'id': f"sc_{entry.get('id')}",
                    'title': entry.get('title'),
                    'artist': entry.get('uploader') or 'KRON Underground',
                    'artist_id': '',
                    'cover': entry.get('thumbnail') or '',
                    'duration': format_duration(dur),
                    'sc_url': entry.get('url')
                })

    return jsonify({'tracks': tracks})

def download_sc_mp3(page_url, q):
    opts = {'quiet': True, 'noplaylist': True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(page_url, download=False)
        formats = info.get('formats', [])
        headers = info.get('http_headers', {'User-Agent': 'Mozilla/5.0'})
        
        # Строго отбираем только MP3 форматы (исключаем Opus, который не играет в Safari/Chrome как MP3)
        mp3_direct = [
            f for f in formats 
            if f.get('ext') == 'mp3' and 'm3u8' not in f.get('protocol', '') and f.get('url')
        ]
        if mp3_direct:
            idx = 0 if q == 'low' else (-1 if q == 'high' else len(mp3_direct)//2)
            req = urllib.request.Request(mp3_direct[idx]['url'], headers=headers)
            return urllib.request.urlopen(req, timeout=15).read()

        mp3_hls = [
            f for f in formats 
            if ('mp3' in f.get('format_id', '') or f.get('ext') == 'mp3') and f.get('url')
        ]
        if mp3_hls:
            m3u8_url = mp3_hls[-1]['url']
            req = urllib.request.Request(m3u8_url, headers=headers)
            m3u8_text = urllib.request.urlopen(req, timeout=10).read().decode('utf-8')
            audio_bytes = bytearray()
            for line in m3u8_text.splitlines():
                line = line.strip()
                if line and not line.startswith('#'):
                    seg_url = urllib.parse.urljoin(m3u8_url, line)
                    seg_req = urllib.request.Request(seg_url, headers=headers)
                    audio_bytes.extend(urllib.request.urlopen(seg_req, timeout=10).read())
            return bytes(audio_bytes)
    return None

@app.route('/get_mp3')
def get_mp3():
    q_text = request.args.get('q_text', '').strip()
    sc_url = request.args.get('sc_url', '').strip()
    q = request.args.get('q', 'med')

    try:
        # Если прямая ссылка SoundCloud уже известна — качаем сразу
        if sc_url:
            data = download_sc_mp3(sc_url, q)
            if data and len(data) > 20000:
                return Response(data, content_type='audio/mpeg', headers={'Accept-Ranges': 'bytes', 'Content-Length': str(len(data))})

        # Иначе ищем полный трек без цензуры на SoundCloud по названию
        opts = {'quiet': True, 'extract_flat': True, 'socket_timeout': 8}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"scsearch5:{q_text}", download=False)
            for entry in info.get('entries', []):
                dur = entry.get('duration') or 0
                # Пропускаем 30-секундные ознакомительные отрывки (Go+ previews)
                if dur and dur < 50:
                    continue
                candidate_url = entry.get('url')
                if candidate_url:
                    data = download_sc_mp3(candidate_url, q)
                    if data and len(data) > 20000:
                        return Response(data, content_type='audio/mpeg', headers={'Accept-Ranges': 'bytes', 'Content-Length': str(len(data))})

        return Response("Track not found", status=404)
    except Exception as e:
        return Response(str(e), status=502)

@app.route('/smart_wave', methods=['POST'])
def smart_wave():
    data = request.json
    artist_name = data.get('artist', 'Miyagi').strip()
    artist_id = data.get('artist_id', '').strip()
    tracks = []

    try:
        # Если ID артиста не передан — находим его в Deezer
        if not artist_id:
            s_data = fetch_json(f"{DEEZER_API}/search/artist?q={urllib.parse.quote(artist_name)}&limit=1")
            if s_data.get('data'):
                artist_id = str(s_data['data'][0]['id'])

        if artist_id:
            # 1. Берем похожих артистов (алгоритм рекомендаций Deezer)
            rel_data = fetch_json(f"{DEEZER_API}/artist/{artist_id}/related?limit=6")
            related_artists = rel_data.get('data', [])
            random.shuffle(related_artists)

            # 2. Собираем топ-треки похожих артистов и самого исполнителя
            target_ids = [artist_id] + [str(a['id']) for a in related_artists[:3]]
            for tid in target_ids:
                top_data = fetch_json(f"{DEEZER_API}/artist/{tid}/top?limit=4")
                for item in top_data.get('data', []):
                    tracks.append({
                        'id': f"dz_{item['id']}",
                        'title': item.get('title'),
                        'artist': item.get('artist', {}).get('name', artist_name),
                        'artist_id': tid,
                        'cover': item.get('album', {}).get('cover_medium', ''),
                        'duration': format_duration(item.get('duration', 0)),
                        'sc_url': ''
                    })
            random.shuffle(tracks)
    except Exception:
        pass

    # Резерв, если артист совсем андеграундный
    if not tracks:
        with app.test_request_context(json={'query': artist_name}):
            return search()

    return jsonify({'tracks': tracks[:8]})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
