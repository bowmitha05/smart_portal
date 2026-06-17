document.addEventListener("DOMContentLoaded", function () {
    const input = document.getElementById("search-input");
    const btn = document.getElementById("mic-btn");

    let recognition;
    let recognizing = false;

    // Browser compatibility
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
        btn.addEventListener("click", function () {
            alert("Voice search is not supported in this browser");
        });
        btn.disabled = true;
        return;
    }

    recognition = new SpeechRecognition();
    recognition.lang = "en-US";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    function startRecognition() {
        if (recognizing) return;
        try {
            recognition.start();
        } catch (e) {
            // Already started
        }
    }

    function stopRecognition() {
        if (recognizing) recognition.stop();
    }

    btn.addEventListener("click", function () {
        if (recognizing) {
            stopRecognition();
        } else {
            startRecognition();
        }
    });

    recognition.onstart = function () {
        recognizing = true;
        btn.textContent = "🔴"; // Show recording indicator
    };

    recognition.onresult = function (event) {
        let transcript = event.results[0][0].transcript;
        
        // Normalize: lowercase, remove punctuation, trim whitespace
        transcript = transcript
            .toLowerCase()
            .replace(/[^\w\s]/gi, '')  // remove all punctuation
            .trim();

        input.value = transcript;
        btn.textContent = "🎤";

        // Submit the form with the normalized text
        document.getElementById("search-form").submit();
    };

    recognition.onerror = function (event) {
        alert("Voice error: " + event.error);
        btn.textContent = "🎤";
    };

    recognition.onend = function () {
        recognizing = false;
        btn.textContent = "🎤";
    };
});
