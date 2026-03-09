let map;
let marker;

document.addEventListener('DOMContentLoaded', () => {
    initMap();
    setupEventListeners();
    fetchCharts();
});

async function fetchCharts() {
    try {
        // Trends
        const trendRes = await fetch('/api/charts/trends');
        const trendData = await trendRes.json();
        renderTrends(trendData);
    } catch (err) {
        console.error('Failed to load charts:', err);
    }
}

function renderTrends(payload) {
    const ctx = document.getElementById('trendChart').getContext('2d');
    new Chart(ctx, {
        type: 'line',
        data: {
            labels: payload.labels,
            datasets: [{
                label: 'Historical Events',
                data: payload.data,
                borderColor: '#58a6ff',
                backgroundColor: 'rgba(88, 166, 255, 0.1)',
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: { beginAtZero: true, grid: { color: '#30363d' }, ticks: { color: '#8b949e' } },
                x: { grid: { display: false }, ticks: { color: '#8b949e' } }
            },
            plugins: {
                legend: { display: false }
            }
        }
    });
}

function initMap() {
    // Initial coordinates (Japan area as shown in screenshot)
    const initialLat = 35.0000;
    const initialLon = 135.0000;

    map = L.map('map').setView([initialLat, initialLon], 5);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);

    // Initial marker
    marker = L.marker([initialLat, initialLon]).addTo(map);
}

function setupEventListeners() {
    const latInput = document.getElementById('lat');
    const lonInput = document.getElementById('lon');
    const form = document.getElementById('analysis-form');

    // Update map when coords change
    [latInput, lonInput].forEach(input => {
        input.addEventListener('input', updateMapPin);
    });

    // Plus/Minus Buttons
    document.querySelectorAll('.step-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const targetId = btn.getAttribute('data-target');
            const step = parseFloat(btn.getAttribute('data-step'));
            const input = document.getElementById(targetId);
            
            let val = parseFloat(input.value) || 0;
            input.value = (val + step).toFixed(4);
            
            // Trigger input event manually
            input.dispatchEvent(new Event('input'));
        });
    });

    // Run Analysis
    form.addEventListener('submit', handleAnalysis);
}

function updateMapPin() {
    const lat = parseFloat(document.getElementById('lat').value);
    const lon = parseFloat(document.getElementById('lon').value);

    if (!isNaN(lat) && !isNaN(lon)) {
        const newPos = [lat, lon];
        marker.setLatLng(newPos);
        map.panTo(newPos);
    }
}

async function handleAnalysis(e) {
    e.preventDefault();

    const lat = document.getElementById('lat').value;
    const lon = document.getElementById('lon').value;
    const depth = document.getElementById('depth').value;

    const resultsArea = document.getElementById('results-area');
    const resLoc = document.getElementById('res-loc');
    const resMag = document.getElementById('res-mag');
    const resEqRisk = document.getElementById('res-eq-risk');
    const resTsRisk = document.getElementById('res-ts-risk');

    try {
        // 1. Prediction for Earthquake Magnitude & Location
        const eqResponse = await fetch('/api/predict_earthquake', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ latitude: lat, longitude: lon, depth: depth })
        });
        const eqData = await eqResponse.json();

        // 2. Prediction for Tsunami (Using the predicted magnitude)
        const tsunamiResponse = await fetch('/api/predict', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                latitude: lat, 
                longitude: lon, 
                depth: depth, 
                magnitude: eqData.predicted_magnitude 
            })
        });
        const tsData = await tsunamiResponse.json();

        // Display Results
        resultsArea.classList.remove('hidden');
        
        resLoc.innerText = eqData.nearest_location || "Unknown Region";
        resMag.innerText = eqData.predicted_magnitude;
        resEqRisk.innerText = eqData.risk_level;
        resTsRisk.innerText = tsData.is_tsunami ? "🚨 HIGH" : "✅ LOW";

        // Styling based on risk
        resEqRisk.style.color = (eqData.predicted_magnitude >= 6) ? "#ff4b2b" : "#238636";
        resTsRisk.style.color = tsData.is_tsunami ? "#ff4b2b" : "#238636";

    } catch (error) {
        console.error('Analysis failed:', error);
        alert('Error connecting to backend API. Please ensure the server is running.');
    }
}
