from flask import Flask, render_template_string, request, jsonify, Response, send_from_directory
import yt_dlp
import urllib.request
import urllib.parse
import json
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
    <script src="https://jsdelivr.net"></script>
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
                    <div style="font-size: 12px; opacity: 0.9;">Без цензуры • Работает без ВПН</div>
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
                <img id="pCover" class="track-cover" style="width:40px;height:40px;" src="/cover?title=KRON">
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
        const CACHE_NAME = 'kron-audio-cache-v5';

        let likedTracks = JSON.parse(localStorage.getItem('kron_likes') || '[]');
        let offlineMeta = JSON.parse(localStorage.getItem('kron_offline') || '[]');

        document.getElementById('qualitySelect').value = localStorage.getItem('kron_quality') || 'med';

        function saveQuality() {
            localStorage.setItem('kron_quality', document.getElementById('qualitySelect').value);
        }

        function getCoverUrl(track) {
            return `/cover?u=${encodeURIComponent(track.cover || '')}&title=${encodeURIComponent(track.title || 'K')}`;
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
            document.getElementById('status').innerText = "Ищу оригиналы без цензуры...";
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
                row.innerHTML = `
                    <div class="track-info" onclick='playTrack(${safeTrack})'>
                        <img class="track-cover" src="${getCoverUrl(t)}" loading="lazy">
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
            document.getElementById('pArtist').innerText = "Загружаю через сервер KRON...";
            document.getElementById('pCover').src = getCoverUrl(track);

            const audio = document.getElementById('audio');
            if (hlsInstance) {
                hlsInstance.destroy();
                hlsInstance = null;
            }

            // 1. Проверяем офлайн-кэш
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

            // 2. Получаем прокси-ссылку через наш сервер Render
            try {
                const quality = document.getElementById('qualitySelect').value;
                const res = await fetch('/play', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({url: track.webpage_url, q: quality})
                });
                const data = await res.json();

                if (!data.stream_url) {
                    document.getElementById('pArtist').innerText = "Трек недоступен, выбери соседний";
                    return;
                }

                if (data.is_hls && window.Hls && Hls.isSupported()) {
                    hlsInstance = new Hls();
                    hlsInstance.loadSource(data.stream_url);
                    hlsInstance.attachMedia(audio);
                    hlsInstance.on(Hls.Events.MANIFEST_PARSED, function() {
                        audio.play().then(() => {
                            document.getElementById('pArtist').innerText = track.artist;
                        }).catch(() => {
                            document.getElementById('pArtist').innerText = "Нажми ▶ в плеере";
                        });
                    });
                    hlsInstance.on(Hls.Events.ERROR, function(event, errData) {
                        if (errData.fatal) {
                            // Запасной прямой режим, если HLS сбоит
                            audio.src = `/download_file?url=${encodeURIComponent(track.webpage_url)}&q=${quality}`;
                            audio.play();
                            document.getElementById('pArtist').innerText = track.artist;
                        }
                    });
                } else {
                    audio.src = data.stream_url;
                    audio.play().then(() => {
                        document.getElementById('pArtist').innerText = track.artist;
                    }).catch(() => {
                        document.getElementById('pArtist').innerText = "Нажми ▶ в плеере";
                    });
                }
                setupMediaSession(track);
            } catch (e) {
                document.getElementById('pArtist').innerText = "Ошибка загрузки, попробуй другой трек";
            }
        }

        async function downloadOffline(track, btn) {
            if (offlineMeta.some(x => x.id === track.id)) return;
            if (btn) btn.innerText = "⏳";
            try {
                const quality = document.getElementById('qualitySelect').value;
                const dlUrl = `/download_file?url=${encodeURIComponent(track.webpage_url)}&q=${quality}`;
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
                    artwork: [{ src: window.location.origin + getCoverUrl(track), sizes: '512x512', type: 'image/png' }]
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

def make_svg_cover(title):
    letter = (title.strip()[0].upper() if title and title.strip() else "K")
    if not letter.isalnum():
        letter = "K"
    svg = f'''<svg xmlns="http://w3.org" width="300" height="300" viewBox="0 0 300 300">
        <defs>
            <linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="#ff3b30"/>
                <stop offset="100%" stop-color="#1c1c1e"/>
            </linearGradient>
        </defs>
        <rect width="300" height="300" fill="url(#g)"/>
        <text x="50%" y="54%" dominant-baseline="middle" text-anchor="middle" fill="#ffffff" font-family="sans-serif" font-weight="900" font-size="130">{letter}</text>
        <text x="50%" y="86%" dominant-baseline="middle" text-anchor="middle" fill="rgba(255,255,255,0.6)" font-family="sans-serif" font-weight="700" font-size="22" letter-spacing="4">KRON</text>
    </svg>'''
    return Response(svg, content_type='image/svg+xml')

@app.route('/cover')
def cover():
    img_url = urllib.parse.unquote(request.args.get('u', '')).strip()
    title = urllib.parse.unquote(request.args.get('title', 'KRON')).strip()

    # 1. Пробуем загрузить оригинальную обложку трека через сервер Render (без блокировок РФ)
    if img_url and img_url.startswith('http'):
        try:
            high_res = img_url.replace('-large.', '-t500x500.')
            req = urllib.request.Request(high_res, headers={'User-Agent': 'Mozilla/5.0'})
            resp = urllib.request.urlopen(req, timeout=4)
            return Response(resp.read(), content_type=resp.headers.get('Content-Type', 'image/jpeg'))
        except Exception:
            pass

    # 2. Если у трека не было своей картинки — ищем официальную обложку по названию
    if title and title != 'KRON':
        try:
            clean_q = title.replace('.mp3', '').replace('(zaycev.net)', '').split('(')[0].strip()
            api_url = f"https://apple.com{urllib.parse.quote(clean_q)}&media=music&limit=1"
            req = urllib.request.urlopen(api_url, timeout=3)
            data = json.loads(req.read().decode('utf-8'))
            if data.get('results'):
                art_url = data['results'][0].get('artworkUrl100', '').replace('100x100', '300x300')
                if art_url:
                    img_resp = urllib.request.urlopen(art_url, timeout=3)
                    return Response(img_resp.read(), content_type='image/jpeg')
        except Exception:
            pass

    # 3. Если нигде нет обложки — отдаем фирменную генерируемую обложку KRON
    return make_svg_cover(title)

def get_audio_info(page_url, q):
    opts = {'quiet': True, 'noplaylist': True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(page_url, download=False)
        formats = info.get('formats', [])
        
        direct_formats = [
            f for f in formats 
            if f.get('acodec') != 'none' and f.get('url') 
            and 'm3u8' not in f.get('protocol', '') and '.m3u8' not in f.get('url', '')
        ]
        if direct_formats:
            idx = 0 if q == 'low' else (-1 if q == 'high' else len(direct_formats)//2)
            return direct_formats[idx].get('url'), False

        hls_formats = [f for f in formats if f.get('acodec') != 'none' and f.get('url')]
        if hls_formats:
            return hls_formats[-1].get('url'), True

    return None, False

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
            dur = entry.get('duration') or 0
            if dur and dur < 45:
                continue
            thumb = entry.get('thumbnail')
            if not thumb and entry.get('thumbnails'):
                thumb = entry['thumbnails'][-1].get('url')
            tracks.append({
                'id': str(entry.get('id') or entry.get('url')),
                'title': entry.get('title'),
                'artist': entry.get('uploader') or 'KRON Artist',
                'webpage_url': entry.get('url'),
                'cover': thumb or '',
                'duration': format_duration(dur)
            })
    return jsonify({'tracks': tracks})

@app.route('/play', methods=['POST'])
def play():
    data = request.json
    raw_url, is_hls = get_audio_info(data.get('url'), data.get('q', 'med'))
    if not raw_url:
        return jsonify({'stream_url': None})
    encoded = urllib.parse.quote(raw_url, safe='')
    if is_hls:
        return jsonify({'stream_url': f'/proxy_m3u8?u={encoded}', 'is_hls': True})
    return jsonify({'stream_url': f'/proxy_file?u={encoded}', 'is_hls': False})

@app.route('/proxy_m3u8')
def proxy_m3u8():
    m3u8_url = urllib.parse.unquote(request.args.get('u', ''))
    req = urllib.request.Request(m3u8_url, headers={'User-Agent': 'Mozilla/5.0'})
    content = urllib.request.urlopen(req, timeout=10).read().decode('utf-8')
    
    lines = []
    for line in content.splitlines():
        line = line.strip()
        if line and not line.startswith('#'):
            abs_url = urllib.parse.urljoin(m3u8_url, line)
            lines.append(f'/proxy_seg?u={urllib.parse.quote(abs_url, safe="")}')
        else:
            lines.append(line)
            
    return Response('\n'.join(lines), content_type='application/vnd.apple.mpegurl')

@app.route('/proxy_seg')
def proxy_seg():
    seg_url = urllib.parse.unquote(request.args.get('u', ''))
    req = urllib.request.Request(seg_url, headers={'User-Agent': 'Mozilla/5.0'})
    data = urllib.request.urlopen(req, timeout=10).read()
    return Response(data, content_type='audio/mpeg')

@app.route('/proxy_file')
def proxy_file():
    file_url = urllib.parse.unquote(request.args.get('u', ''))
    headers = {'User-Agent': 'Mozilla/5.0'}
    if request.headers.get('Range'):
        headers['Range'] = request.headers.get('Range')
    req = urllib.request.Request(file_url, headers=headers)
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
            if not chunk: break
            yield chunk
    return Response(generate(), status=resp.getcode(), headers=resp_headers)

@app.route('/download_file')
def download_file():
    page_url = request.args.get('url')
    q = request.args.get('q', 'med')
    raw_url, is_hls = get_audio_info(page_url, q)
    if not raw_url:
        return Response("Error", status=400)
    if not is_hls:
        req = urllib.request.Request(raw_url, headers={'User-Agent': 'Mozilla/5.0'})
        return Response(urllib.request.urlopen(req, timeout=15).read(), content_type='audio/mpeg')
    req = urllib.request.Request(raw_url, headers={'User-Agent': 'Mozilla/5.0'})
    m3u8_text = urllib.request.urlopen(req, timeout=10).read().decode('utf-8')
    audio_bytes = bytearray()
    for line in m3u8_text.splitlines():
        line = line.strip()
        if line and not line.startswith('#'):
            seg_url = urllib.parse.urljoin(raw_url, line)
            seg_req = urllib.request.Request(seg_url, headers={'User-Agent': 'Mozilla/5.0'})
            audio_bytes.extend(urllib.request.urlopen(seg_req, timeout=10).read())
    return Response(bytes(audio_bytes), content_type='audio/mpeg')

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
            thumb = entry.get('thumbnail')
            if not thumb and entry.get('thumbnails'):
                thumb = entry['thumbnails'][-1].get('url')
            tracks.append({
                'id': str(entry.get('id') or entry.get('url')),
                'title': entry.get('title'),
                'artist': entry.get('uploader') or 'KRON Wave',
                'webpage_url': entry.get('url'),
                'cover': thumb or '',
                'duration': format_duration(entry.get('duration'))
            })
    return jsonify({'tracks': tracks})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
