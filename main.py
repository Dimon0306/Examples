import streamlit as st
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
    st.success("✅ Микрофон активен (Режим постоянной записи)")

st.markdown('</div>', unsafe_allow_html=True)

# --- ГЛАВНЫЙ HTML ---
html_code = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body {{ font-family: sans-serif; margin: 0; padding: 20px; color: white; }}
        .container {{ max-width: 800px; margin: 0 auto; }}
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
            font-size: 5rem; font-weight: 900; text-shadow: 4px 4px 8px rgba(0,0,0,0.5);
            margin: 20px 0; transition: all 0.3s ease;
        }}
        .question.correct {{ color: #00ff00 !important; transform: scale(1.1); }}
        .question.wrong {{ color: #ff6b6b !important; }}
        .dictation-box {{
            background: rgba(0, 0, 0, 0.3); padding: 15px; border-radius: 15px;
            margin: 15px 0; min-height: 80px; border: 2px dashed rgba(255,255,255,0.6);
            font-size: 1.5rem; font-weight: bold; word-wrap: break-word;
        }}
        .result {{
            font-size: 4rem; color: #ffd700; font-weight: bold;
            text-shadow: 2px 2px 4px black; margin-top: 20px; animation: popIn 0.4s ease;
        }}
        @keyframes popIn {{ 0% {{ transform: scale(0); opacity: 0; }} 100% {{ transform: scale(1); opacity: 1; }} }}
        button {{
            background: rgba(255, 255, 255, 0.9); color: #333; border: none;
            padding: 15px 30px; font-size: 1.2rem; font-weight: bold;
            border-radius: 50px; cursor: pointer; margin: 10px; transition: transform 0.2s;
        }}
        button:hover {{ transform: scale(1.05); background: white; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="card">
            <div id="content"></div>
        </div>
    </div>

    <script>
        // --- КОНФИГУРАЦИЯ ---
        const MODE = '{st.session_state.mode}';
        const MIC_ACTIVE = {str(st.session_state.mic_active).lower()};
        
        // --- СОСТОЯНИЕ ---
        let isRunning = false;
        let currentQuestion = '';
        let currentAnswer = '';
        let dictationText = '';
        let calculatedResult = null;
        
        // Защита от дублей
        let processedHashes = new Set();
        let lastProcessTime = 0;
        let restartTimeout; // Таймер для перезапуска

        // --- НОРМАЛИЗАЦИЯ (Слова -> Цифры) ---
        function normalizeText(text) {{
            let normalized = text.toLowerCase();
            const numWords = {{
                'ноль': '0', 'один': '1', 'два': '2', 'три': '3', 'четыре': '4',
                'пять': '5', 'шесть': '6', 'семь': '7', 'восемь': '8', 'девять': '9',
                'десять': '10', 'одиннадцать': '11', 'двенадцать': '12', 'тринадцать': '13',
                'четырнадцать': '14', 'пятнадцать': '15', 'шестнадцать': '16', 'семнадцать': '17',
                'восемнадцать': '18', 'девятнадцать': '19', 'двадцать': '20',
                'тридцать': '30', 'сорок': '40', 'пятьдесят': '50', 'шестьдесят': '60',
                'семьдесят': '70', 'восемьдесят': '80', 'девяносто': '90', 'сто': '100'
            }};
            
            for (let [word, num] of Object.entries(numWords)) {{
                const regex = new RegExp('\\\\b' + word + '\\\\b', 'g');
                normalized = normalized.replace(regex, num);
            }}
            
            return normalized
                .replace(/плюс/g, '+').replace(/минус/g, '-')
                .replace(/x/g, '*').replace(/умножить на/g, '*').replace(/умножить/g, '*')
                .replace(/разделить на/g, '/').replace(/разделить/g, '/')
                .replace(/равно/g, '').replace(/ответ/g, '').replace(/посчитай/g, '').replace(/итог/g, '')
                .replace(/\\s+/g, ' ').trim();
        }}
        
        // --- ГЕНЕРАЦИЯ ПРИМЕРОВ ---
        function generateProblem(digits) {{
            const maxVal = Math.pow(10, digits) - 1;
            const minVal = digits === 1 ? 1 : Math.pow(10, digits - 1);
            let a = Math.floor(Math.random() * (maxVal - minVal + 1)) + minVal;
            let b = Math.floor(Math.random() * (maxVal - minVal + 1)) + minVal;
            const op = Math.random() > 0.5 ? '+' : '-';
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
        function loadVoices() {{ voices = synth.getVoices(); }}
        if (speechSynthesis.onvoiceschanged !== undefined) speechSynthesis.onvoiceschanged = loadVoices;
        loadVoices();
        
        function speak(text) {{
            if (!MIC_ACTIVE) return;
            synth.cancel();
            const u = new SpeechSynthesisUtterance(text);
            const ruVoice = voices.find(v => v.lang.includes('ru'));
            if (ruVoice) u.voice = ruVoice;
            u.pitch = 1.4; u.rate = 1.1;
            synth.speak(u);
        }}
        
        function speakQuestion() {{
            setTimeout(() => {{
                const q = currentQuestion.replace(/\\+/g, ' плюс ').replace(/-/g, ' минус ');
                speak(q);
            }}, 500);
        }}
        
        // --- РАСПОЗНАВАНИЕ (С ТИХИМ РЕСТАРТОМ) ---
        let recognition;
        if (MIC_ACTIVE && ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) {{
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            recognition = new SpeechRecognition();
            
            recognition.interimResults = false; 
            recognition.continuous = true; 
            recognition.lang = 'ru-RU';
            
            recognition.onresult = (event) => {{
                const currentTime = Date.now();
                if (currentTime - lastProcessTime < 300) return;
                
                for (let i = 0; i < event.results.length; ++i) {{
                    if (event.results[i].isFinal) {{
                        const transcript = event.results[i][0].transcript.trim();
                        const hash = transcript + event.results[i][0].confidence;
                        
                        if (!processedHashes.has(hash)) {{
                            processedHashes.add(hash);
                            lastProcessTime = currentTime;
                            handleVoiceInput(transcript.toLowerCase());
                            
                            if (processedHashes.size > 20) processedHashes.clear();
                        }}
                    }}
                }}
            }};
            
            // ВАЖНО: Тихий рестарт при остановке
            recognition.onend = () => {{
                if (MIC_ACTIVE) {{
                    // Небольшая задержка перед рестартом, чтобы избежать цикла ошибок
                    clearTimeout(restartTimeout);
                    restartTimeout = setTimeout(() => {{
                        try {{
                            recognition.start();
                        }} catch(e) {{
                            // Игнорируем ошибку, если уже запущено
                        }}
                    }}, 100); 
                }}
            }};
            
            recognition.onerror = (event) => {{
                console.log("Mic status:", event.error);
                // При ошибке 'no-speech' или 'aborted' мы ничего не делаем, 
                // так как onend сработает следом и перезапустит микрофон.
            }};
            
            try {{ recognition.start(); }} catch(e) {{}}
        }}
        
        // --- ОБРАБОТКА ВВОДА ---
        function handleVoiceInput(text) {{
            console.log("Heard:", text);
            
            if (MODE === 'voice_dictation') {{
                const isCalc = text.includes('равно') || text.includes('ответ') || text.includes('посчитай');
                const norm = normalizeText(text);
                
                if (norm && !dictationText.endsWith(norm)) {{
                    dictationText += ' ' + norm;
                    dictationText = dictationText.trim();
                    updateDictationDisplay();
                }}
                
                if (isCalc) setTimeout(() => calculateDictation(), 300);
            }} 
            else if (isRunning) {{
                const normSpoken = normalizeText(text);
                const numbers = normSpoken.match(/\\d+/g);
                
                if (numbers) {{
                    const correctNum = parseInt(currentAnswer);
                    let isCorrect = false;
                    
                    for (let num of numbers) {{
                        if (parseInt(num) === correctNum) {{
                            isCorrect = true; break;
                        }}
                    }}
                    
                    const qEl = document.getElementById('question');
                    if (isCorrect) {{
                        speak("Верно!");
                        if (qEl) {{
                            qEl.classList.add('correct');
                            qEl.innerText = currentQuestion + ' = ' + currentAnswer;
                        }}
                        setTimeout(() => nextProblem(), 1500);
                    }} else {{
                        if (qEl) {{
                            qEl.classList.add('wrong');
                            setTimeout(() => qEl.classList.remove('wrong'), 800);
                        }}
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
                <p>Называйте пример. Скажите <strong>'Равно'</strong>.</p>
                <div class="dictation-box" id="dictation-display">${{dictationText || '...'}}</div>
                ${{calculatedResult !== null ? `<div class="result">= ${{calculatedResult}}</div>` : ''}}
                <button onclick="resetDictation()">🗑 Сброс</button>
                <button onclick="calculateDictation()">🧮 Посчитать</button>
            `;
        }}
        
        function updateDictationDisplay() {{
            const d = document.getElementById('dictation-display');
            if (d) d.innerText = dictationText || '...';
        }}
        
        function calculateDictation() {{
            let expr = dictationText.replace(/[^0-9+\\-*/.\\s]/g, '').trim();
            if (expr) {{
                try {{ calculatedResult = eval(expr); }} catch(e) {{ calculatedResult = 'Ошибка'; }}
            }} else {{ calculatedResult = 'Пусто'; }}
            renderDictation();
        }}
        
        function resetDictation() {{
            dictationText = ''; calculatedResult = null; processedHashes.clear();
            renderDictation();
        }}
        
        function toggleRunning() {{
            isRunning = !isRunning;
            if (isRunning) nextProblem();
            else {{ currentQuestion = 'Пауза'; renderQuestion(); }}
        }}
        
        if (MODE === 'voice_dictation') renderDictation();
        else renderQuestion();
    </script>
</body>
</html>
"""

st.components.v1.html(html_code, height=600, scrolling=True)