let recognition;
let isAiSpeaking = false;
const ttsPlayer = document.getElementById('ttsPlayer');
const indicatorBtn = document.getElementById('recordingIndicator');

if ('webkitSpeechRecognition' in window) {
    recognition = new webkitSpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = false;
    recognition.lang = 'en-US';

    recognition.onstart = () => {
        if (!isAiSpeaking) {
            indicatorBtn.classList.add('recording');
            indicatorBtn.innerHTML = '<span class="icon">👂</span> Listening...';
        }
    };

    recognition.onresult = async (event) => {
        // Prevent listening if AI is speaking or session ended
        if (isAiSpeaking || !ChatUI.isSessionActive) return;

        // Get the latest sentence
        const transcript = event.results[event.results.length - 1][0].transcript.trim();
        if(!transcript) return;

        // Briefly stop listening while AI thinks and speaks
        isAiSpeaking = true;
        try { recognition.stop(); } catch(e){}
        
        indicatorBtn.classList.remove('recording');
        indicatorBtn.innerHTML = '<span class="icon">🤖</span> AI Processing...';
        
        ChatUI.addMessage('user', transcript);
        ChatUI.addMessage('system', 'Generating response...', 'sysTyping');

        // Show evaluation loading in side panel
        if (window.Evaluator) {
            window.Evaluator.showLoading();
        }

        try {
            const res = await fetch('/api/text_chat', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ answer: transcript })
            });
            const data = await res.json();

            document.getElementById('sysTyping').remove();

            if(data.error) {
                ChatUI.addMessage('system', "Error: " + data.error);
                resumeListening();
                return;
            }

            ChatUI.addMessage('system', data.ai_text);
            
            // Update Real-time Evaluator panel
            if (window.Evaluator) {
                window.Evaluator.update(data);
            }

            // Play TTS Audio
            if(data.audio_file) {
                 ttsPlayer.src = `/api/get_audio/${data.audio_file}`;
                 ttsPlayer.volume = 1.0; 
                 
                 const playPromise = ttsPlayer.play();
                 if (playPromise !== undefined) {
                     playPromise.catch(error => {
                         console.error("Audio playback blocked or failed:", error);
                         resumeListening();
                     });
                 }
                 
                 indicatorBtn.innerHTML = '<span class="icon">🔊</span> AI Speaking...';
                 
                 // Wait for AI to finish speaking before listening again
                 ttsPlayer.onended = () => {
                     resumeListening();
                 };
            } else {
                 resumeListening();
            }


        } catch (err) {
            console.error(err);
            resumeListening();
        }
    };

    recognition.onerror = (e) => {
        console.error("Speech error:", e.error);
        if(e.error === 'no-speech') {
             // Safe to ignore, we want to keep listening basically forever
        }
    };

    recognition.onend = () => {
        // If it disconnected unintentionally, and AI isn't speaking, reboot it
        if (!isAiSpeaking && ChatUI.startBtn.disabled) {
             recognition.start();
        }
    };
} else {
    alert("Speech Recognition is not supported in this browser. Please use Chrome/Edge.");
}

function resumeListening() {
    isAiSpeaking = false;
    indicatorBtn.innerHTML = '<span class="icon">🎙️</span> Waiting for speech...';
    if(ChatUI.startBtn.disabled) {
        try { recognition.start(); } catch(e){} // Catch Already started errors
    }
}

// Attach starting STT to the ChatUI Start mechanism
window.VoiceController = {
    startListening: () => {
        if(recognition) {
            try { recognition.start(); } catch(e){}
        }
    },
    stop: () => {
        if (recognition) {
            isAiSpeaking = true; // Block auto-restart
            recognition.stop();
            indicatorBtn.classList.remove('recording');
            indicatorBtn.innerHTML = '<span class="icon">⏹️</span> Interview Stopped';
        }
    }
};
