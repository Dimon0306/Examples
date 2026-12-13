import streamlit as st
from streamlit_js_eval import streamlit_js_eval
import random

# --- Настройка страницы ---
st.set_page_config(page_title="Тренажер Счета", layout="centered")

# --- CSS ---
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(-45deg, #ee7752, #e73c7e, #23a6d5, #23d5ab);
        background-size: 400% 400%;
        animation: gradientBG 15s ease infinite;
    }
    @keyframes gradientBG {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    .glass-card {
        background: rgba(255, 255, 255, 0.25);
        box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.37);
        backdrop-filter: blur(12px);
        border-radius: 20px;
        border: 1px solid rgba(255, 255, 255, 0.4);
        padding: 30px;
        width: 95%;
        max-width: 800px;
        text-align: center;
        margin: 0 auto;
    }
    #MainMenu, footer, header {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# --- Инициализация ---
if 'mode' not in st.session_state:
    st.session_state.mode = 'auto_1'

# --- Выбор режима ---
st.markdown('<div class="glass-card">', unsafe_allow_html=True)
st.markdown("### ⚙️ Выберите режим:")
cols = st.columns(4)
modes = [("1 знак", 'auto_1'), ("2 знака", 'auto_2'), ("3 знака", 'auto_3'), ("🎤 Диктовка", 'voice_dictation')]

for i, (label, key) in enumerate(modes):
    with cols[i]:
        if st.button(label, use_container_width=True, type="primary" if st.session_state.mode == key else "secondary"):
            st.session_state.mode = key
            st.rerun()

st.markdown("---")

# --- Активация микрофона ---
if 'mic_active' not in st.session_state:
    st.session_state.mic_active = False

if not st.session_state.mic_active:
    st.warning("⚠️ Нажмите кнопку для активации микрофона:")
    if st.button("🎤 РАЗРЕШИТЬ МИКРОФОН", type="primary", use_container_width=True):
        st.session_state.mic_active = True
        st.rerun()
else:
    st.success("✅ Микрофон активен")

st.markdown('</div>', unsafe_allow_html=True)

# --- ГЛАВНЫЙ HTML С ВСЕЙ ЛОГИКОЙ ---
# Вся логика работает в браузере. Streamlit только рендерит этот HTML.

html_code = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            color: white;
        }}
        .container {{
            max-width: 800px;
            margin: 0 auto;
        }}
        .card {{
            background: rgba(255, 255, 255, 0.25);
            box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.37);
            backdrop-filter: blur(12px);
            border-radius: 20px;
            border: 1px solid rgba(255, 255, 255, 0.4);
            padding: 30px;
            text-align: center;
            margin-bottom: 20px;
        }}
        .question {{
            font-size: 5rem;
            font-weight: 900;
            text-shadow: 4px 4px 8px rgba(0,0,0,0.5);
            margin: 20px 0;
            transition: all 0.3s ease;
        }}
        .question.correct {{
            color: #00ff00 !important;
            transform: scale(1.1);
        }}
        .dictation-box {{
            background: rgba(0, 0, 0, 0.3);
            padding: 15px;
            border-radius: 15px;
            margin: 15px 0;
            min-height: 80px;
            border: 2px dashed rgba(255,255,255,0.6);
            font-size: 1.5rem;
            font-weight: bold;
        }}
        .result {{
            font-size: 4rem;
            color: #ffd700;
            font-weight: bold;
            text-shadow: 2px 2px 4px black;
            margin-top: 20px;
            animation: popIn 0.4s ease;
        }}
        @keyframes popIn {{
            0% {{ transform: scale(0); opacity: 0; }}
            100% {{ transform: scale(1); opacity: 1; }}
        }}
        button {{
            background: rgba(255, 255, 255, 0.9);
            color: #333;
            border: none;
            padding: 15px 30px;
            font-size: 1.2rem;
            font-weight: bold;
            border-radius: 50px;
            cursor: pointer;
            margin: 10px;
            transition: transform 0.2s;
        }}
        button:hover {{
            transform: scale(1.05);
            background: white;
        }}
        .hidden {{
            display: none;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="card">
            <div id="content"></div>
        </div>
    </div>

    <script>
        // --- КОНФИГУРАЦИЯ ИЗ PYTHON ---
        const MODE = '{st.session_state.mode}';
        const MIC_ACTIVE = {str(st.session_state.mic_active).lower()};
        
        // --- СОСТОЯНИЕ ---
        let isRunning = false;
        let currentQuestion = '';
        let currentAnswer = '';
        let dictationText = '';
        let calculatedResult = null;
        
        // --- ГЕНЕРАЦИЯ ПРИМЕРОВ ---
        function generateProblem(digits) {{
            const maxVal = Math.pow(10, digits) - 1;
            const minVal = digits === 1 ? 1 : Math.pow(10, digits - 1);
            
            let a = Math.floor(Math.random() * (maxVal - minVal + 1)) + minVal;
            let b = Math.floor(Math.random() * (maxVal - minVal + 1)) + minVal;
            const ops = ['+', '-'];
            const op = ops[Math.floor(Math.random() * ops.length)];
            
            if (op === '-' && a < b) [a, b] = [b, a];
            
            const answer = op === '+' ? a + b : a - b;
            return {{ question: `${{a}} ${{op}} ${{b}}`, answer: String(answer) }};
        }}
        
        function nextProblem() {{
            const digits = parseInt(MODE.split('_')[1]);
            const problem = generateProblem(digits);
            currentQuestion = problem.question;
            currentAnswer = problem.answer;
            renderQuestion();
            speakQuestion();
        }}
        
        // --- ГОЛОС ---
        const synth = window.speechSynthesis;
        let voices = [];
        
        function loadVoices() {{
            voices = synth.getVoices();
        }}
        if (speechSynthesis.onvoiceschanged !== undefined) {{
            speechSynthesis.onvoiceschanged = loadVoices;
        }}
        loadVoices();
        
        function speak(text) {{
            if (!MIC_ACTIVE) return;
            synth.cancel();
            const u = new SpeechSynthesisUtterance(text);
            const ruVoice = voices.find(v => v.lang.includes('ru'));
            if (ruVoice) u.voice = ruVoice;
            u.pitch = 1.4;
            u.rate = 1.1;
            synth.speak(u);
        }}
        
        function speakQuestion() {{
            setTimeout(() => {{
                const q = currentQuestion.replace(/\\+/g, ' плюс ').replace(/-/g, ' минус ');
                speak(q);
            }}, 500);
        }}
        
        // --- РАСПОЗНАВАНИЕ РЕЧИ ---
        let recognition;
        if (MIC_ACTIVE && ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) {{
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            recognition = new SpeechRecognition();
            recognition.continuous = true;
            recognition.interimResults = true;
            recognition.lang = 'ru-RU';
            
            recognition.onresult = (event) => {{
                let finalTranscript = '';
                for (let i = event.resultIndex; i < event.results.length; ++i) {{
                    if (event.results[i].isFinal) {{
                        finalTranscript += event.results[i][0].transcript;
                    }}
                }}
                if (finalTranscript) {{
                    handleVoiceInput(finalTranscript.trim().toLowerCase());
                }}
            }};
            
            recognition.onend = () => {{
                if (MIC_ACTIVE) {{
                    try {{ recognition.start(); }} catch(e) {{}}
                }}
            }};
            
            recognition.onerror = (event) => {{
                console.error("Mic error:", event.error);
            }};
            
            try {{ recognition.start(); }} catch(e) {{}}
        }}
        
        // --- ОБРАБОТКА ГОЛОСОВОГО ВВОДА ---
        function handleVoiceInput(text) {{
            console.log("Heard:", text);
            
            if (MODE === 'voice_dictation') {{
                // Добавляем текст к диктовке
                dictationText += ' ' + text;
                dictationText = dictationText.trim();
                updateDictationDisplay();
                
                // Проверяем команду "Равно"
                if (text.includes('равно') || text.includes('ответ') || text.includes('посчитай') || text.includes('итог')) {{
                    calculateDictation();
                }}
            }} 
            else if (isRunning) {{
                // Авто-режим: проверяем ответ
                const numbers = text.match(/\\d+/g);
                if (numbers) {{
                    const spokenAnswer = numbers[numbers.length - 1];
                    if (spokenAnswer === currentAnswer) {{
                        speak("Верно!");
                        const qEl = document.getElementById('question');
                        if (qEl) {{
                            qEl.classList.add('correct');
                            qEl.innerText = currentQuestion + ' = ' + currentAnswer;
                        }}
                        
                        // Через 1.5 секунд переходим к следующему примеру
                        setTimeout(() => {{
                            nextProblem();
                        }}, 1500);
                    }}
                }}
            }}
        }}
        
        // --- РЕНДЕРИНГ ---
        function renderQuestion() {{
            const content = document.getElementById('content');
            content.innerHTML = `
                <h2>⚡ Быстрый Счет</h2>
                <div class="question" id="question">${{currentQuestion}}</div>
                <p>Назовите ответ вслух...</p>
                <button onclick="toggleRunning()">${{isRunning ? '⏹ ПАУЗА' : '▶ ЗАПУСТИТЬ'}}</button>
            `;
        }}
        
        function renderDictation() {{
            const content = document.getElementById('content');
            content.innerHTML = `
                <h2>🗣 Режим диктовки</h2>
                <p>Называйте пример. Скажите <strong>'Равно'</strong> для расчета.</p>
                <div class="dictation-box" id="dictation-display">${{dictationText || 'Начните говорить...'}}</div>
                ${{calculatedResult !== null ? `<div class="result">= ${{calculatedResult}}</div>` : ''}}
                <button onclick="resetDictation()">🗑 Сбросить</button>
                <button onclick="calculateDictation()">🧮 Посчитать</button>
            `;
        }}
        
        function updateDictationDisplay() {{
            const display = document.getElementById('dictation-display');
            if (display) {{
                display.innerText = dictationText || 'Начните говорить...';
            }}
        }}
        
        function calculateDictation() {{
            let expr = dictationText;
            expr = expr.replace(/плюс/g, '+').replace(/минус/g, '-').replace(/x/g, '*').replace(/умножить/g, '*');
            expr = expr.replace(/[^0-9+\\-*/.]/g, '');
            
            if (expr) {{
                try {{
                    calculatedResult = eval(expr);
                    renderDictation();
                }} catch(e) {{
                    calculatedResult = 'Ошибка';
                    renderDictation();
                }}
            }}
        }}
        
        function resetDictation() {{
            dictationText = '';
            calculatedResult = null;
            renderDictation();
        }}
        
        function toggleRunning() {{
            isRunning = !isRunning;
            if (isRunning) {{
                nextProblem();
            }} else {{
                currentQuestion = 'Пауза';
                renderQuestion();
            }}
        }}
        
        // --- ИНИЦИАЛИЗАЦИЯ ---
        if (MODE === 'voice_dictation') {{
            renderDictation();
        }} else {{
            renderQuestion();
        }}
    </script>
</body>
</html>
"""

# Отображаем HTML
st.components.v1.html(html_code, height=600, scrolling=True)
