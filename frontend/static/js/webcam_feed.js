const webcamVideo = document.getElementById('webcamVideo');
const emotionVal = document.getElementById('emotionVal');
const poseVal = document.getElementById('poseVal');
const eyeVal = document.getElementById('eyeVal');
let analysisInterval = null;
let currentStream = null;

function startCamera() {
    navigator.mediaDevices.getUserMedia({ video: true, audio: false }).then(stream => {
        currentStream = stream;
        webcamVideo.srcObject = stream;
        document.getElementById('videoOverlay').style.display = 'none';
        
        // Start Analysis Loop
        analysisInterval = setInterval(analyzeFrame, 4000);
    }).catch(err => {
        console.error("Camera error:", err);
    });
}

function stopCamera() {
    if (analysisInterval) clearInterval(analysisInterval);
    if (currentStream) {
        currentStream.getTracks().forEach(track => track.stop());
    }
    webcamVideo.srcObject = null;
    emotionVal.innerText = 'None';
    poseVal.innerText = 'None';
    if(eyeVal) eyeVal.innerText = 'None';
    document.getElementById('videoOverlay').innerText = '';
    document.getElementById('videoOverlay').style.display = 'block';
}

function updateMetric(el, text) {
    if (!el) return;
    el.innerText = text;
    
    // Reset classes
    el.classList.remove('status-good', 'status-warning', 'status-poor');
    
    const val = text.toLowerCase();
    if (val.includes('good') || val.includes('perfect') || val.includes('camera')) {
        el.classList.add('status-good');
    } else if (val.includes('low') || val.includes('limited') || val.includes('unknown')) {
        el.classList.add('status-warning');
    } else if (val.includes('slouching') || val.includes('away') || val.includes('no')) {
        el.classList.add('status-poor');
    }
}

async function analyzeFrame() {
    if(!ChatUI.startBtn.disabled) return; // Wait until interview starts
    
    const canvas = document.createElement('canvas');
    canvas.width = webcamVideo.videoWidth;
    canvas.height = webcamVideo.videoHeight;
    canvas.getContext('2d').drawImage(webcamVideo, 0, 0);
    const frameB64 = canvas.toDataURL('image/jpeg');

    try {
        const res = await fetch('/api/analyze_frame', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ image: frameB64 })
        });
        const data = await res.json();
        
        updateMetric(emotionVal, data.emotion || 'None');
        updateMetric(poseVal, data.pose || 'None');
        updateMetric(eyeVal, data.eye_contact || 'None');
        
    } catch(err) {
        console.error("Frame analysis failed");
    }
}

window.WebcamController = {
    start: startCamera,
    stop: stopCamera
};
