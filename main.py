import streamlit as st
import streamlit.components.v1 as components
import random

# Настройка страницы
st.set_page_config(page_title="Голосовой Тренажер Счета", layout="centered")

# Инициализация состояния
if 'is_running' not in st.session_state:
    st.session_state.is_running = False
if 'question' not in st.session_state:
    st.session_state.question = ""
if 'answer' not in st.session_state:
    st.session_state.answer = ""

def generate_problem():
    """Генерирует случайный пример на однозначные числа (от 1 до 9)"""
    a = random.randint(1, 9)
    b = random.randint(1, 9)
    op = random.choice(['+', '-'])
    
    # Чтобы при вычитании не получалось отрицательное число
    if op == '-' and a < b:
        a, b = b, a

    ans = a + b if op == '+' else a - b
    return f"{a} {op} {b}", str(ans)

# Заголовок
st.title("🧠 Авто-Тренажер Счета")
st.markdown("### Примеры меняются автоматически каждые 5 секунд.")

# 1. Скрытая кнопка-триггер (JavaScript найдет её по тексту "Дальше" и скроет)
next_clicked = st.button("Дальше", key="next_btn")

# 2. Кнопка остановки (видимая)
if st.session_state.is_running:
    if st.button("⏹ Остановить тренажер", type="secondary"):
        st.session_state.is_running = False
        st.rerun()

# 3. Кнопка запуска (видимая)
if not st.session_state.is_running:
    if st.button("▶ Запустить авто-режим", type="primary"):
        st.session_state.is_running = True
        q, a = generate_problem()
        st.session_state.question = q
        st.session_state.answer = a
        st.rerun()

# 4. Основной цикл работы
if st.session_state.is_running:
    # Если была нажата скрытая кнопка "Дальше", генерируем новый пример
    if next_clicked:
        q, a = generate_problem()
        st.session_state.question = q
        st.session_state.answer = a
        st.rerun()

    # Отображение текущего примера крупно
    st.markdown(f"## <div style='text-align: center; font-size: 6rem; font-weight: bold; color: #2c3e50; margin: 30px 0;'>{st.session_state.question}</div>", unsafe_allow_html=True)

    # JavaScript для автоматической работы
    js_code = f"""
    <div style="text-align: center; font-family: sans-serif;">
        <div id="timer" style="font-size: 1.5rem; color: #7f8c8d; margin-top: 10px;"></div>
    </div>

    <script>
        const question = "{st.session_state.question}";
        const answer = "{st.session_state.answer}";
        const timerEl = document.getElementById('timer');
        let selectedVoice = null;

        // 1. Скрываем кнопку "Дальше", чтобы пользователь её не видел
        const buttons = window.parent.document.querySelectorAll('button');
        for (let btn of buttons) {{
            if (btn.innerText.includes('Дальше')) {{
                btn.style.display = 'none';
            }}
        }}

        // 2. Настройка голоса (ищем русский голос)
        function setVoice() {{
            const voices = window.speechSynthesis.getVoices();
            selectedVoice = voices.find(v => v.name.includes('Pavel') || v.name.includes('Павел') || v.lang.startsWith('ru'));
        }}
        if (speechSynthesis.onvoiceschanged !== undefined) {{
            speechSynthesis.onvoiceschanged = setVoice;
        }}
        setVoice();

        // 3. Функция озвучки с очисткой очереди
        function speak(text, callback) {{
            window.speechSynthesis.cancel(); // Очищаем очередь
            const utterance = new SpeechSynthesisUtterance(text);
            if (selectedVoice) utterance.voice = selectedVoice;
            utterance.lang = 'ru-RU';
            utterance.rate = 1.0; // Скорость речи (1.0 - нормально)
            utterance.pitch = 1.0; 
            
            if (callback) {{
                utterance.onend = callback;
            }}
            window.speechSynthesis.speak(utterance);
        }}

        // 4. Логика автоматического цикла
        function startCycle() {{
            let timeLeft = 15; // <-- ИЗМЕНИТЕ ЭТО ЧИСЛО, если нужно другое время (в секундах)
            timerEl.innerText = "До ответа: " + timeLeft + " сек";
            
            const interval = setInterval(() => {{
                timeLeft--;
                timerEl.innerText = "До ответа: " + timeLeft + " сек";
                
                if (timeLeft <= 0) {{
                    clearInterval(interval);
                    timerEl.innerText = "";
                    
                    // Озвучиваем ответ. Когда фраза закончится, запускаем следующий пример
                    speak("Ответ: " + answer, () => {{
                        setTimeout(() => {{
                            const btns = window.parent.document.querySelectorAll('button');
                            for (let btn of btns) {{
                                if (btn.innerText.includes('Дальше')) {{
                                    btn.click();
                                    break;
                                }}
                            }}
                        }}, 800); // Короткая пауза после ответа перед новым примером
                    }});
                }}
            }}, 1000);
        }}

        // 5. Старт: озвучиваем текущий пример и запускаем таймер
        setTimeout(() => {{
            speak(question, startCycle);
        }}, 500);
    </script>
    """
    components.html(js_code, height=100)