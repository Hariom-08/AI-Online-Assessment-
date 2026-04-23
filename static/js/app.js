const API_BASE = window.location.origin;

let currentSessionId = null;
let currentInterviewId = null;
let currentQuestion = "";
let currentRole = "";
let interviewStartTime = null;
let timerInterval = null;
let mediaStream = null;
let recognition = null;
let finalTranscript = "";
let isListening = false;

const recognitionCtor = window.SpeechRecognition || window.webkitSpeechRecognition;

const elements = {
    setupScreen: document.getElementById("setup-screen"),
    interviewScreen: document.getElementById("interview-screen"),
    resultsScreen: document.getElementById("results-screen"),
    startForm: document.getElementById("start-form"),
    startBtn: document.getElementById("start-btn"),
    cameraCheckBtn: document.getElementById("camera-check-btn"),
    candidateName: document.getElementById("candidate-name"),
    candidateEmail: document.getElementById("candidate-email"),
    jobRole: document.getElementById("job-role"),
    maxQuestions: document.getElementById("max-questions"),
    templateId: document.getElementById("template-id"),
    setupNotice: document.getElementById("setup-notice"),
    timer: document.getElementById("timer"),
    roleHeading: document.getElementById("role-heading"),
    candidateBadge: document.getElementById("candidate-badge"),
    avatar: document.getElementById("avatar"),
    speechStatus: document.getElementById("speech-status"),
    candidateVideo: document.getElementById("candidate-video"),
    cameraStatus: document.getElementById("camera-status"),
    questionText: document.getElementById("question-text"),
    answerBox: document.getElementById("answer-box"),
    listenBtn: document.getElementById("listen-btn"),
    stopListenBtn: document.getElementById("stop-listen-btn"),
    submitBtn: document.getElementById("submit-btn"),
    repeatBtn: document.getElementById("repeat-btn"),
    endBtn: document.getElementById("end-btn"),
    recognitionStatus: document.getElementById("recognition-status"),
    questionsAsked: document.getElementById("questions-asked"),
    difficultyLevel: document.getElementById("difficulty-level"),
    scoreValue: document.getElementById("score-value"),
    behaviourValue: document.getElementById("behaviour-value"),
    feedbackText: document.getElementById("feedback-text"),
    historyLog: document.getElementById("history-log"),
    resultInterviewId: document.getElementById("result-interview-id"),
    resultDifficulty: document.getElementById("result-difficulty"),
    resultQuestions: document.getElementById("result-questions"),
    resultDuration: document.getElementById("result-duration"),
    resultFeedback: document.getElementById("result-feedback"),
};

function showNotice(message, isError = false) {
    elements.setupNotice.textContent = message;
    elements.setupNotice.classList.remove("hidden");
    elements.setupNotice.style.background = isError
        ? "rgba(244, 201, 168, 0.88)"
        : "rgba(207, 231, 245, 0.8)";
}

async function ensureCameraPreview() {
    try {
        mediaStream = await navigator.mediaDevices.getUserMedia({
            video: true,
            audio: false,
        });
        elements.candidateVideo.srcObject = mediaStream;
        elements.cameraStatus.textContent = "Camera active. Keep this preview visible during the interview.";
        showNotice("Camera preview is ready.");
    } catch (error) {
        showNotice(`Camera access failed: ${error.message}`, true);
        elements.cameraStatus.textContent = "Camera unavailable. Grant browser camera permission and retry.";
    }
}

function initRecognition() {
    if (!recognitionCtor) {
        elements.recognitionStatus.textContent =
            "This browser does not support the Web Speech API. You can still type answers manually.";
        elements.listenBtn.disabled = true;
        elements.stopListenBtn.disabled = true;
        return;
    }

    recognition = new recognitionCtor();
    recognition.lang = "en-US";
    recognition.continuous = true;
    recognition.interimResults = true;

    recognition.onstart = () => {
        isListening = true;
        finalTranscript = elements.answerBox.value.trim();
        elements.recognitionStatus.textContent = "Listening for your answer...";
    };

    recognition.onresult = (event) => {
        let interimTranscript = "";
        for (let i = event.resultIndex; i < event.results.length; i += 1) {
            const chunk = event.results[i][0].transcript;
            if (event.results[i].isFinal) {
                finalTranscript = `${finalTranscript} ${chunk}`.trim();
            } else {
                interimTranscript += chunk;
            }
        }
        elements.answerBox.value = `${finalTranscript} ${interimTranscript}`.trim();
    };

    recognition.onerror = (event) => {
        elements.recognitionStatus.textContent = `Speech recognition error: ${event.error}`;
    };

    recognition.onend = () => {
        isListening = false;
        elements.recognitionStatus.textContent = "Speech recognition stopped.";
    };
}

function setSpeakingState(isSpeaking) {
    elements.avatar.classList.toggle("avatar-speaking", isSpeaking);
    elements.speechStatus.textContent = isSpeaking ? "Avatar speaking" : "Avatar idle";
    elements.speechStatus.classList.toggle("speaking", isSpeaking);
}

function speakQuestion(question) {
    currentQuestion = question;
    elements.questionText.textContent = question;

    if (!("speechSynthesis" in window)) {
        return;
    }

    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(question);
    utterance.rate = 0.98;
    utterance.pitch = 1.02;
    utterance.onstart = () => setSpeakingState(true);
    utterance.onend = () => setSpeakingState(false);
    utterance.onerror = () => setSpeakingState(false);
    window.speechSynthesis.speak(utterance);
}

function addHistoryEntry(question, answer, score, behaviourScore) {
    const entry = document.createElement("div");
    entry.className = "log-entry";
    entry.innerHTML = `
        <strong>Question</strong>
        <div>${question}</div>
        <strong style="margin-top:10px;">Answer</strong>
        <div>${answer}</div>
        <div class="muted" style="margin-top:10px;">Score ${score} • Behaviour ${behaviourScore}</div>
    `;
    elements.historyLog.prepend(entry);
}

function startTimer() {
    if (timerInterval) clearInterval(timerInterval);
    interviewStartTime = Date.now();
    timerInterval = setInterval(() => {
        const elapsed = Math.floor((Date.now() - interviewStartTime) / 1000);
        const minutes = String(Math.floor(elapsed / 60)).padStart(2, "0");
        const seconds = String(elapsed % 60).padStart(2, "0");
        elements.timer.textContent = `${minutes}:${seconds}`;
    }, 1000);
}

function stopTimer() {
    if (timerInterval) {
        clearInterval(timerInterval);
        timerInterval = null;
    }
}

function formatElapsedTime() {
    if (!interviewStartTime) return "00:00";
    const elapsed = Math.floor((Date.now() - interviewStartTime) / 1000);
    const minutes = String(Math.floor(elapsed / 60)).padStart(2, "0");
    const seconds = String(elapsed % 60).padStart(2, "0");
    return `${minutes}:${seconds}`;
}

async function loadTemplates() {
    try {
        const response = await fetch("/api/templates");
        const data = await response.json();
        if (!data.templates) return;

        data.templates.forEach((template) => {
            const option = document.createElement("option");
            option.value = template.id;
            option.textContent = `${template.template_name} (${template.role_title})`;
            elements.templateId.appendChild(option);
        });
    } catch {
        // Keep the UI usable even if templates are unavailable.
    }
}

async function startInterview(event) {
    event.preventDefault();

    const formData = new FormData();
    formData.append("candidate_name", elements.candidateName.value.trim());
    formData.append("candidate_email", elements.candidateEmail.value.trim());
    formData.append("job_role", elements.jobRole.value.trim());
    formData.append("max_questions", elements.maxQuestions.value.trim());
    if (elements.templateId.value) {
        formData.append("template_id", elements.templateId.value);
    }

    elements.startBtn.disabled = true;
    showNotice("Starting interview. This can take a few seconds while the first question is prepared.");
    try {
        const healthResponse = await fetch(`${API_BASE}/health`);
        if (!healthResponse.ok) {
            throw new Error("Backend is not reachable right now. Please refresh the page and try again.");
        }

        const response = await fetch(`${API_BASE}/start-interview`, {
            method: "POST",
            body: formData,
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || "Could not start the interview.");
        }

        currentSessionId = data.session_id;
        currentInterviewId = data.interview_id;
        currentRole = elements.jobRole.value.trim();

        elements.setupScreen.classList.add("hidden");
        elements.interviewScreen.classList.add("active");
        elements.roleHeading.textContent = currentRole;
        elements.candidateBadge.textContent = `Interviewing ${elements.candidateName.value.trim()}`;
        elements.questionsAsked.textContent = data.questions_asked ?? "0";
        elements.difficultyLevel.textContent = data.difficulty_level ?? "1";
        elements.scoreValue.textContent = data.score ?? "0";
        elements.behaviourValue.textContent = data.behaviour_score ?? "0";
        elements.feedbackText.textContent = "The interview has started. Listen to the first question.";
        if (data.warning) {
            elements.feedbackText.textContent = data.warning;
        }

        startTimer();
        await ensureCameraPreview();
        speakQuestion(data.question);
    } catch (error) {
        const message = error.message === "Failed to fetch"
            ? "Could not reach the local backend. Please refresh the page and try again."
            : error.message;
        showNotice(message, true);
    } finally {
        elements.startBtn.disabled = false;
    }
}

async function submitAnswer() {
    const answer = elements.answerBox.value.trim();
    if (!answer) {
        elements.recognitionStatus.textContent = "Please speak or type an answer before submitting.";
        return;
    }
    if (!currentSessionId) {
        elements.recognitionStatus.textContent = "No active interview session was found.";
        return;
    }

    elements.submitBtn.disabled = true;
    try {
        const response = await fetch(`${API_BASE}/submit-answer`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-Session-ID": currentSessionId,
            },
            body: JSON.stringify({ answer }),
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || "Could not submit answer.");
        }

        addHistoryEntry(currentQuestion, answer, data.score, data.behaviour_score);
        elements.questionsAsked.textContent = data.questions_asked;
        elements.difficultyLevel.textContent = data.difficulty_level;
        elements.scoreValue.textContent = data.score;
        elements.behaviourValue.textContent = data.behaviour_score;
        elements.feedbackText.textContent =
            `Technical: ${data.feedback || "No feedback"} | Behaviour: ${data.behaviour_feedback || "No feedback"}`;
        elements.answerBox.value = "";
        finalTranscript = "";

        if (data.interview_completed) {
            endInterviewFlow(data);
            return;
        }

        speakQuestion(data.next_question);
    } catch (error) {
        elements.recognitionStatus.textContent = error.message;
    } finally {
        elements.submitBtn.disabled = false;
    }
}

async function endInterviewFlow(data = null) {
    stopTimer();
    window.speechSynthesis.cancel();
    setSpeakingState(false);

    if (currentSessionId) {
        try {
            await fetch(`${API_BASE}/end-interview`, {
                method: "POST",
                headers: { "X-Session-ID": currentSessionId },
            });
        } catch {
            // UI should still close out gracefully.
        }
    }

    elements.interviewScreen.classList.remove("active");
    elements.resultsScreen.classList.add("active");
    elements.resultInterviewId.textContent = currentInterviewId || "-";
    elements.resultDifficulty.textContent = data?.difficulty_level ?? elements.difficultyLevel.textContent;
    elements.resultQuestions.textContent = data?.questions_asked ?? elements.questionsAsked.textContent;
    elements.resultDuration.textContent = formatElapsedTime();
    elements.resultFeedback.textContent =
        data?.interview_completed
            ? "The interview finished successfully and the backend marked the session complete."
            : "The interview was ended manually.";
}

function startListening() {
    if (!recognition) return;
    if (isListening) return;
    finalTranscript = elements.answerBox.value.trim();
    recognition.start();
}

function stopListening() {
    if (recognition && isListening) {
        recognition.stop();
    }
}

document.addEventListener("DOMContentLoaded", async () => {
    initRecognition();
    await loadTemplates();
});

elements.startForm.addEventListener("submit", startInterview);
elements.cameraCheckBtn.addEventListener("click", ensureCameraPreview);
elements.listenBtn.addEventListener("click", startListening);
elements.stopListenBtn.addEventListener("click", stopListening);
elements.submitBtn.addEventListener("click", submitAnswer);
elements.repeatBtn.addEventListener("click", () => {
    if (currentQuestion) {
        speakQuestion(currentQuestion);
    }
});
elements.endBtn.addEventListener("click", () => endInterviewFlow());
