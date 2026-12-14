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
    
    // ЗАЩИТА ОТ ДУБЛИРОВАНИЯ НА МОБИЛЬНЫХ
    let processedResults = new Set(); // Храним хэши уже обработанных результатов
    let lastProcessTime = 0; // Время последней обработки
    
    // --- НОРМАЛИЗАЦИЯ ТЕКСТА ---
    function normalizeText(text) {{
        let normalized = text.toLowerCase();
        
        const numberWords = {{
            'ноль': '0', 'один': '1', 'два': '2', 'три': '3', 'четыре': '4',
            'пять': '5', 'шесть': '6', 'семь': '7', 'восемь': '8', 'девять': '9',
            'десять': '10', 'одиннадцать': '11', 'двенадцать': '12', 'тринадцать': '13',
            'четырнадцать': '14', 'пятнадцать': '15', 'шестнадцать': '16', 'семнадцать': '17',
            'восемнадцать': '18', 'девятнадцать': '19', 'двадцать': '20',
            'тридцать': '30', 'сорок': '40', 'пятьдесят': '50', 'шестьдесят': '60',
            'семьдесят': '70', 'восемьдесят': '80', 'девяносто': '90', 'сто': '100'
        }};
        
        for (let [word, num] of Object.entries(numberWords)) {{
            const regex = new RegExp('\\\\b' + word + '\\\\b', 'g');
            normalized = normalized.replace(regex, num);
        }}
        
        normalized = normalized
            .replace(/плюс/g, '+')
            .replace(/минус/g, '-')
            .replace(/x/g, '*')
            .replace(/умножить на/g, '*')
            .replace(/умножить/g, '*')
            .replace(/разделить на/g, '/')
            .replace(/разделить/g, '/')
            .replace(/равно/g, '')
            .replace(/ответ/g, '')
            .replace(/посчитай/g, '')
            .replace(/итог/g, '');
        
        normalized = normalized.replace(/\\s+/g, ' ').trim();
        
        return normalized;
    }}
    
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
    
    // --- РАСПОЗНАВАНИЕ РЕЧИ (ИСПРАВЛЕНО ДЛЯ МОБИЛЬНЫХ) ---
    let recognition;
    if (MIC_ACTIVE && ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) {{
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        recognition = new SpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = false; // ВАЖНО: false для мобильных!
        recognition.lang = 'ru-RU';
        
        recognition.onresult = (event) => {{
            const currentTime = Date.now();
            
            // Защита от слишком частых вызовов (менее 300мс)
            if (currentTime - lastProcessTime < 300) {{
                return;
            }}
            
            for (let i = 0; i < event.results.length; ++i) {{
                if (event.results[i].isFinal) {{
                    const transcript = event.results[i][0].transcript.trim();
                    
                    // Создаем уникальный хэш для этого результата
                    const resultHash = `${{i}}_${{transcript}}_${{event.results[i][0].confidence}}`;
                    
                    // Проверяем, не обрабатывали ли мы уже этот результат
                    if (!processedResults.has(resultHash)) {{
                        processedResults.add(resultHash);
                        lastProcessTime = currentTime;
                        
                        console.log("New result:", transcript);
                        handleVoiceInput(transcript.toLowerCase());
                    }}
                }}
            }}
            
            // Очищаем старые результаты из Set (оставляем только последние 10)
            if (processedResults.size > 10) {{
                const arr = Array.from(processedResults);
                processedResults = new Set(arr.slice(-10));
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
    console.log("Processing:", text);
    
    if (MODE === 'voice_dictation') {{
        const isCalculateCommand = text.includes('равно') || text.includes('ответ') || text.includes('посчитай') || text.includes('итог');
        
        const normalizedText = normalizeText(text);
        
        if (normalizedText && !dictationText.endsWith(normalizedText)) {{
            dictationText += ' ' + normalizedText;
            dictationText = dictationText.trim();
            updateDictationDisplay();
        }}
        
        if (isCalculateCommand) {{
            setTimeout(() => calculateDictation(), 300);
        }}
    }} 
    else if (isRunning) {{
        // НОРМАЛИЗУЕМ произнесенный текст (заменяем слова на цифры)
        const normalizedSpoken = normalizeText(text);
        console.log("Normalized spoken:", normalizedSpoken);
        
        // Извлекаем все числа из нормализованного текста
        const numbers = normalizedSpoken.match(/\\d+/g);
        
        if (numbers && numbers.length > 0) {{
            // Проверяем, есть ли правильный ответ среди названных чисел
            const correctAnswerNum = parseInt(currentAnswer);
            let isCorrect = false;
            
            for (let num of numbers) {{
                if (parseInt(num) === correctAnswerNum) {{
                    isCorrect = true;
                    break;
                }}
            }}
            
            if (isCorrect) {{
                // ПРАВИЛЬНЫЙ ОТВЕТ!
                speak("Верно!");
                const qEl = document.getElementById('question');
                if (qEl) {{
                    qEl.classList.add('correct');
                    qEl.innerText = currentQuestion + ' = ' + currentAnswer;
                }}
                
                setTimeout(() => {{
                    nextProblem();
                }}, 1500);
            }} else {{
                // НЕПРАВИЛЬНЫЙ ОТВЕТ - показываем подсказку
                console.log("Wrong answer. Said:", numbers, "Expected:", currentAnswer);
                const qEl = document.getElementById('question');
                if (qEl) {{
                    qEl.style.color = '#ff6b6b';
                    setTimeout(() => {{
                        qEl.style.color = '#fff';
                    }}, 1000);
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
        expr = expr.replace(/[^0-9+\\-*/.\\s]/g, '');
        expr = expr.trim();
        
        console.log("Calculating:", expr);
        
        if (expr) {{
            try {{
                calculatedResult = eval(expr);
                renderDictation();
            }} catch(e) {{
                console.error("Calculation error:", e);
                calculatedResult = 'Ошибка в выражении';
                renderDictation();
            }}
        }} else {{
            calculatedResult = 'Нет данных для расчета';
            renderDictation();
        }}
    }}
    
    function resetDictation() {{
        dictationText = '';
        calculatedResult = null;
        processedResults.clear(); // Очищаем кэш обработанных результатов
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
