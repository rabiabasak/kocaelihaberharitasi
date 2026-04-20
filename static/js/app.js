/* ===== KOCAELI HABER HARITASI - FRONTEND JS ===== */

let map;
let markers = [];
let infoWindow;
let haberler = [];
let activeCategory = "Tümü";

// Haber türlerine göre marker renkleri
const MARKER_COLORS = {
    "Trafik Kazası": { bg: "#E74C3C", glyph: "🚗", label: "T" },
    "Yangın": { bg: "#E67E22", glyph: "🔥", label: "Y" },
    "Elektrik Kesintisi": { bg: "#F1C40F", glyph: "⚡", label: "E" },
    "Hırsızlık": { bg: "#9B59B6", glyph: "🔒", label: "H" },
    "Kültürel Etkinlikler": { bg: "#2ECC71", glyph: "🎭", label: "K" }
};

// Geçerli haber kategorileri
const VALID_CATEGORIES = new Set(Object.keys(MARKER_COLORS));

// ===== YARDIMCI FONKSİYONLAR =====

/**
 * Tarih formatla: "2026-03-20" -> "20.03.2026"
 */
function formatDate(dateStr) {
    if (!dateStr) return "Tarih bilinmiyor";

    // Zaten DD.MM.YYYY formatındaysa olduğu gibi döndür
    if (/^\d{2}\.\d{2}\.\d{4}$/.test(dateStr)) return dateStr;

    // YYYY-MM-DD formatından DD.MM.YYYY'ye çevir
    const match = dateStr.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (match) {
        return `${match[3]}.${match[2]}.${match[1]}`;
    }
    return dateStr;
}

/**
 * Konum metnini güzelleştir
 * "mahalle ve, İzmit, Kocaeli" -> "İzmit, Kocaeli"
 * "Yahya Kaptan, İzmit, Kocaeli" -> "Yahya Kaptan, İzmit, Kocaeli"
 */
function formatLocation(konumText) {
    if (!konumText) return "";

    // Anlamsız tekil kelimeler
    const noiseWords = new Set([
        "ve", "ile", "de", "da", "ki", "bir", "bu", "şu", "olan",
        "ise", "için", "olarak", "gibi", "kadar", "den", "dan",
        "ilçesi", "ilçe", "ilçesinde", "ilçelerinde", "ilçesine",
        "mevkii", "mevki", "bölgesi", "bölge",
        "semti", "semt", "semtinde",
        "köyü", "köy", "köyünde",
        "alt", "üst", "üzeri", "yan", "ön", "arka", "karşı", "yakın", "bitişik",
        "altında", "üstünde", "yanında", "önünde", "arkasında", "karşısında",
        "adres", "adresi", "adresinde", "adresindeki",
        "türkiye"
    ]);

    // Prefix temizleme
    const prefixes = ["ilçe ", "İlçe ", "mahalle ", "Mahalle ", "adres ", "Adres "];

    let parts = konumText.split(",").map(p => p.trim());

    // Her parçayı temizle
    parts = parts.map(part => {
        // Prefix temizle
        for (const prefix of prefixes) {
            if (part.startsWith(prefix)) {
                part = part.substring(prefix.length).trim();
            }
        }

        // Sondaki bağlaçları temizle (regex)
        part = part.replace(/\s+(ve|ile|de|da|ki|bir|bu|şu|olan|ise|için)$/i, "").trim();

        // Kelime kelime noise temizle
        const words = part.split(/\s+/);
        const cleanWords = words.filter(w => !noiseWords.has(w.toLowerCase()));
        return cleanWords.join(" ").trim();
    });

    // Boş, çok kısa, tek başına anlamsız ve tekrar eden parçaları kaldır
    const seen = new Set();
    const clean = [];
    for (const p of parts) {
        if (!p || p.length < 2) continue;
        const lower = p.toLowerCase();
        // Tek başına kalan anlamsız fragment'ları filtrele
        if (noiseWords.has(lower)) continue;
        if (!seen.has(lower)) {
            seen.add(lower);
            clean.push(p);
        }
    }

    return clean.join(", ");
}

/**
 * Bir haberin harita üzerinde gösterilmeye uygun olup olmadığını kontrol et
 */
function isValidMapHaber(haber) {
    return (
        haber.locations &&
        haber.locations.length > 0 &&
        haber.haber_turu &&
        VALID_CATEGORIES.has(haber.haber_turu)
    );
}

// ===== TEMA YÖNETİMİ =====
let currentTheme = "dark";

function initTheme() {
    const saved = localStorage.getItem("theme") || "dark";
    applyTheme(saved);
}

function toggleTheme() {
    const newTheme = currentTheme === "dark" ? "light" : "dark";
    applyTheme(newTheme);
    localStorage.setItem("theme", newTheme);
}

function applyTheme(theme) {
    currentTheme = theme;

    if (theme === "light") {
        document.documentElement.setAttribute("data-theme", "light");
        document.getElementById("theme-icon").textContent = "dark_mode";
    } else {
        document.documentElement.removeAttribute("data-theme");
        document.getElementById("theme-icon").textContent = "light_mode";
    }

    // Harita stilini güncelle
    if (map) {
        map.setOptions({ styles: getMapStyles() });
    }
}

// Temayı sayfa yüklendiğinde hemen uygula
initTheme();

// ===== GOOGLE MAPS =====
function initMap() {
    map = new google.maps.Map(document.getElementById("map"), {
        center: { lat: CONFIG.centerLat, lng: CONFIG.centerLng },
        zoom: 11,
        styles: getMapStyles(),
        disableDefaultUI: false,
        zoomControl: true,
        mapTypeControl: false,
        streetViewControl: false,
        fullscreenControl: true
    });

    infoWindow = new google.maps.InfoWindow();

    // Haritayı yükle
    loadHaberler();
}

function getMapStyles() {
    if (currentTheme === "light") {
        return [
            { elementType: "geometry", stylers: [{ color: "#f5f5f5" }] },
            { elementType: "labels.text.fill", stylers: [{ color: "#616161" }] },
            { elementType: "labels.text.stroke", stylers: [{ color: "#f5f5f5" }] },
            { featureType: "administrative.land_parcel", elementType: "labels.text.fill", stylers: [{ color: "#bdbdbd" }] },
            { featureType: "poi", elementType: "geometry", stylers: [{ color: "#eeeeee" }] },
            { featureType: "poi", elementType: "labels.text.fill", stylers: [{ color: "#757575" }] },
            { featureType: "poi.park", elementType: "geometry", stylers: [{ color: "#c8e6c9" }] },
            { featureType: "road", elementType: "geometry", stylers: [{ color: "#ffffff" }] },
            { featureType: "road.arterial", elementType: "labels.text.fill", stylers: [{ color: "#757575" }] },
            { featureType: "road.highway", elementType: "geometry", stylers: [{ color: "#dadada" }] },
            { featureType: "road.local", elementType: "labels.text.fill", stylers: [{ color: "#9e9e9e" }] },
            { featureType: "transit.line", elementType: "geometry", stylers: [{ color: "#e5e5e5" }] },
            { featureType: "water", elementType: "geometry", stylers: [{ color: "#b3d9ff" }] },
            { featureType: "water", elementType: "labels.text.fill", stylers: [{ color: "#5b8cb5" }] }
        ];
    }
    // Dark theme
    return [
        { elementType: "geometry", stylers: [{ color: "#1d2c4d" }] },
        { elementType: "labels.text.fill", stylers: [{ color: "#8ec3b9" }] },
        { elementType: "labels.text.stroke", stylers: [{ color: "#1a3646" }] },
        { featureType: "administrative.country", elementType: "geometry.stroke", stylers: [{ color: "#4b6878" }] },
        { featureType: "administrative.province", elementType: "geometry.stroke", stylers: [{ color: "#4b6878" }] },
        { featureType: "administrative.land_parcel", elementType: "labels.text.fill", stylers: [{ color: "#64779e" }] },
        { featureType: "landscape.man_made", elementType: "geometry.stroke", stylers: [{ color: "#334e87" }] },
        { featureType: "landscape.natural", elementType: "geometry", stylers: [{ color: "#023e58" }] },
        { featureType: "poi", elementType: "geometry", stylers: [{ color: "#283d6a" }] },
        { featureType: "poi", elementType: "labels.text.fill", stylers: [{ color: "#6f9ba5" }] },
        { featureType: "poi.park", elementType: "geometry.fill", stylers: [{ color: "#023e58" }] },
        { featureType: "road", elementType: "geometry", stylers: [{ color: "#304a7d" }] },
        { featureType: "road", elementType: "labels.text.fill", stylers: [{ color: "#98a5be" }] },
        { featureType: "road.highway", elementType: "geometry", stylers: [{ color: "#2c6675" }] },
        { featureType: "road.highway", elementType: "geometry.stroke", stylers: [{ color: "#255763" }] },
        { featureType: "transit", elementType: "labels.text.fill", stylers: [{ color: "#98a5be" }] },
        { featureType: "transit.line", elementType: "geometry.fill", stylers: [{ color: "#283d6a" }] },
        { featureType: "water", elementType: "geometry", stylers: [{ color: "#0e1626" }] },
        { featureType: "water", elementType: "labels.text.fill", stylers: [{ color: "#4e6d70" }] }
    ];
}

// ===== VERİ YÜKLEME =====
async function loadHaberler() {
    try {
        const response = await fetch("/api/haberler");
        haberler = await response.json();

        // Sadece geçerli haberleri filtrele
        const validHaberler = haberler.filter(isValidMapHaber);

        updateMarkers(validHaberler);
        // Sayaç = marker sayısı (her zaman senkronize)
        updateTotalCount(markers.length);
        // Son Haberler'i haritadaki veriden türet (sadece marker'ı olanlar)
        updateSonHaberler(validHaberler);
    } catch (error) {
        console.error("Haberler yüklenirken hata:", error);
    }
}

function updateSonHaberler(data) {
    const container = document.getElementById("son-haberler-list");

    if (!data || data.length === 0) {
        container.innerHTML = '<div class="loading-placeholder">Henüz haber verisi yok. "Haberleri Çek" butonuna tıklayın.</div>';
        return;
    }

    // Sadece harita üzerinde marker'ı olan haberleri kullan
    const mapHaberler = data.filter(isValidMapHaber);

    // Her kategori için en son tarihli haberi bul
    const categories = ["Trafik Kazası", "Yangın", "Elektrik Kesintisi", "Hırsızlık", "Kültürel Etkinlikler"];
    const turIcons = {
        "Trafik Kazası": "🚗",
        "Yangın": "🔥",
        "Elektrik Kesintisi": "⚡",
        "Hırsızlık": "🔒",
        "Kültürel Etkinlikler": "🎭"
    };

    const sonHaberler = [];
    for (const cat of categories) {
        const catHaberler = mapHaberler.filter(h => h.haber_turu === cat);
        if (catHaberler.length === 0) continue;

        catHaberler.sort((a, b) => (b.tarih || "").localeCompare(a.tarih || ""));
        sonHaberler.push(catHaberler[0]);
    }

    if (sonHaberler.length === 0) {
        container.innerHTML = '<div class="loading-placeholder">Henüz haber verisi yok.</div>';
        return;
    }

    let html = "";
    for (const haber of sonHaberler) {
        const color = MARKER_COLORS[haber.haber_turu]?.bg || "#667eea";
        const icon = turIcons[haber.haber_turu] || "📰";
        const tarih = formatDate(haber.tarih);
        const firstLoc = haber.locations && haber.locations[0];
        const konum = firstLoc ? formatLocation(firstLoc.konum_text) : "Kocaeli";
        const baslik = haber.baslik && haber.baslik.length > 50
            ? haber.baslik.substring(0, 50) + "..."
            : haber.baslik;

        html += `
            <div class="son-haber-card">
                <div class="son-haber-icon" style="background: ${color}">${icon}</div>
                <div class="son-haber-content">
                    <div class="son-haber-title">${baslik}</div>
                    <div class="son-haber-meta">
                        <span>📍 ${konum}</span>
                        <span>📅 ${tarih}</span>
                    </div>
                </div>
            </div>
        `;
    }

    container.innerHTML = html;
}

function updateTotalCount(count) {
    document.getElementById("total-count").textContent = count;
}

// ===== MARKER YÖNETİMİ =====
function clearMarkers() {
    markers.forEach(m => m.setMap(null));
    markers = [];
}

function createMarkerIcon(haberTuru) {
    const config = MARKER_COLORS[haberTuru] || { bg: "#667eea", label: "?" };

    return {
        path: google.maps.SymbolPath.CIRCLE,
        fillColor: config.bg,
        fillOpacity: 0.9,
        strokeColor: "#ffffff",
        strokeWeight: 2,
        scale: 10
    };
}

function updateMarkers(data) {
    clearMarkers();

    // Koordinat çakışma haritası: tüm locations üzerinden
    const coordMap = {};
    data.forEach(haber => {
        if (!isValidMapHaber(haber)) return;
        haber.locations.forEach(loc => {
            const key = `${loc.lat}_${loc.lng}`;
            if (!coordMap[key]) coordMap[key] = 0;
            coordMap[key]++;
        });
    });

    const coordCounter = {};

    data.forEach(haber => {
        if (!isValidMapHaber(haber)) return;

        // Her location için ayrı marker oluştur
        haber.locations.forEach(loc => {
            let lat = loc.lat;
            let lng = loc.lng;
            const key = `${lat}_${lng}`;

            // Jittering
            if (coordMap[key] > 1) {
                if (!coordCounter[key]) coordCounter[key] = 0;
                coordCounter[key]++;
                if (coordCounter[key] > 1) {
                    lat += (Math.random() - 0.5) * 0.002;
                    lng += (Math.random() - 0.5) * 0.002;
                }
            }

            const marker = new google.maps.Marker({
                position: { lat: lat, lng: lng },
                map: map,
                icon: createMarkerIcon(haber.haber_turu),
                title: haber.baslik,
                animation: google.maps.Animation.DROP
            });

            // Marker'a tıklanınca o spesifik lokasyonun bilgisini göster
            marker.addListener("click", () => {
                showInfoWindow(marker, haber, loc);
            });

            markers.push(marker);
        });
    });
}

function showInfoWindow(marker, haber, loc) {
    const color = MARKER_COLORS[haber.haber_turu]?.bg || "#667eea";
    const formattedDate = formatDate(haber.tarih);
    // Tıklanan marker'ın spesifik konum bilgisini göster
    const formattedLocation = formatLocation(loc ? loc.konum_text : (haber.locations[0]?.konum_text || ""));
    const ilce = loc ? loc.ilce : (haber.locations[0]?.ilce || null);

    // Kaynaklar listesi
    let sourcesHtml = "";
    if (haber.kaynaklar && haber.kaynaklar.length > 0) {
        sourcesHtml = `
            <div class="info-window-sources">
                <div class="info-window-sources-title">Kaynaklar</div>
                ${haber.kaynaklar.map(k => `
                    <a href="${k.link}" target="_blank" rel="noopener">${k.site_adi}</a>
                `).join("")}
            </div>
        `;
    }

    const firstLink = haber.kaynaklar && haber.kaynaklar.length > 0 ? haber.kaynaklar[0].link : "#";

    // Çoklu konum bilgisi
    let locCountHtml = "";
    if (haber.locations && haber.locations.length > 1) {
        locCountHtml = `<span style="color:var(--accent-primary);font-size:11px;"></span>`;
    }

    const content = `
        <div class="info-window">
            <div class="info-window-header">
                <span class="info-window-badge" style="background: ${color}">${haber.haber_turu}</span>
            </div>
            <h3>${haber.baslik}</h3>
            <div class="info-window-meta">
                <span>📅 ${formattedDate}</span>
                <span>📍 ${formattedLocation}</span>
                ${ilce ? `<span>🏘️ ${ilce}</span>` : ""}
                ${locCountHtml}
            </div>
            ${sourcesHtml}
            <a href="${firstLink}" target="_blank" rel="noopener" class="info-window-btn">
                Habere Git →
            </a>
        </div>
    `;

    infoWindow.setContent(content);
    infoWindow.open(map, marker);
}

// ===== FİLTRELEME =====
function toggleCategory(btn) {
    document.querySelectorAll(".category-btn").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    activeCategory = btn.dataset.category;
    applyFilters();
}

async function applyFilters() {
    const ilce = document.getElementById("filter-ilce").value;
    const baslangic = document.getElementById("filter-start").value;
    const bitis = document.getElementById("filter-end").value;

    let url = "/api/haberler/filtrele?";
    const params = new URLSearchParams();

    if (activeCategory && activeCategory !== "Tümü") {
        params.append("tur", activeCategory);
    }
    if (ilce && ilce !== "Tümü") {
        params.append("ilce", ilce);
    }
    if (baslangic) {
        params.append("baslangic", baslangic);
    }
    if (bitis) {
        params.append("bitis", bitis);
    }

    try {
        const response = await fetch(url + params.toString());
        const filtered = await response.json();

        // Sadece geçerli haberleri filtrele
        const validFiltered = filtered.filter(isValidMapHaber);

        updateMarkers(validFiltered);
        // Sayaç = gerçek marker sayısı
        updateTotalCount(markers.length);
        // Son haberler listesini de güncelle
        updateSonHaberler(validFiltered);
    } catch (error) {
        console.error("Filtreleme hatası:", error);
    }
}

function clearFilters() {
    activeCategory = "Tümü";
    document.querySelectorAll(".category-btn").forEach(b => {
        b.classList.remove("active");
        if (b.dataset.category === "Tümü") b.classList.add("active");
    });
    document.getElementById("filter-ilce").value = "Tümü";
    document.getElementById("filter-start").value = "";
    document.getElementById("filter-end").value = "";
    loadHaberler();
}

// ===== SCRAPING (Son 3 gün otomatik) =====
async function triggerScrape() {
    const btn = document.getElementById("btn-scrape");
    if (btn.disabled) return;

    // Scrape paneli göster
    document.getElementById("scrape-panel").style.display = "block";
    btn.disabled = true;

    try {
        // Otomatik olarak son 3 günün haberlerini çek
        const response = await fetch("/api/scrape", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ days: 3 })
        });

        const result = await response.json();
        if (result.status === "ok") {
            pollScrapeStatus();
        } else {
            document.getElementById("scrape-message").textContent = result.message || "Hata oluştu";
            btn.disabled = false;
        }
    } catch (error) {
        console.error("Scraping başlatılamadı:", error);
        document.getElementById("scrape-message").textContent = "Bağlantı hatası";
        btn.disabled = false;
    }
}

function pollScrapeStatus() {
    const interval = setInterval(async () => {
        try {
            const response = await fetch("/api/scrape/status");
            const status = await response.json();

            document.getElementById("scrape-message").textContent = status.progress;

            if (status.total > 0 && status.processed > 0) {
                const pct = Math.round((status.processed / status.total) * 100);
                document.getElementById("progress-fill").style.width = pct + "%";
            }

            if (!status.is_running) {
                clearInterval(interval);
                document.getElementById("btn-scrape").disabled = false;
                document.getElementById("progress-fill").style.width = "100%";

                // Verileri yenile
                setTimeout(() => {
                    loadHaberler();
                }, 1000);

                // 5 saniye sonra paneli gizle
                setTimeout(() => {
                    document.getElementById("scrape-panel").style.display = "none";
                    document.getElementById("progress-fill").style.width = "0%";
                }, 8000);
            }
        } catch (error) {
            console.error("Durum kontrolü hatası:", error);
        }
    }, 2000);
}

window.initMap = initMap;
