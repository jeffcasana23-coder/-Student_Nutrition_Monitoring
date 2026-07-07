// NutriMate — landing page chatbot widget
// Talks to a real backend endpoint (assistant:ask) which matches the
// visitor's message against a FAQ knowledge base and returns an answer —
// this is a working inquiry tool, not a static/demo mockup.

(function () {
    function getCsrfToken() {
        const match = document.cookie.match(/(^|;)\s*csrftoken=([^;]+)/);
        return match ? decodeURIComponent(match[2]) : '';
    }

    document.addEventListener('DOMContentLoaded', function () {
        const toggle = document.getElementById('chatbotToggle');
        const panel = document.getElementById('chatbotPanel');
        const iconOpen = document.getElementById('chatbotIconOpen');
        const iconClose = document.getElementById('chatbotIconClose');
        const messages = document.getElementById('chatbotMessages');
        const suggestionsWrap = document.getElementById('chatbotSuggestions');
        const form = document.getElementById('chatbotForm');
        const input = document.getElementById('chatbotInput');

        if (!toggle || !panel || !form || !input) return;

        let open = false;

        function setOpen(next) {
            open = next;
            panel.classList.toggle('d-none', !open);
            iconOpen.classList.toggle('d-none', open);
            iconClose.classList.toggle('d-none', !open);
            toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
            if (open) input.focus();
        }

        toggle.addEventListener('click', function () { setOpen(!open); });

        function addMessage(text, who) {
            const bubble = document.createElement('div');
            bubble.className = 'chatbot-msg ' + (who === 'user' ? 'user' : 'bot');
            bubble.textContent = text;
            messages.appendChild(bubble);
            messages.scrollTop = messages.scrollHeight;
        }

        function addTyping() {
            const bubble = document.createElement('div');
            bubble.className = 'chatbot-msg bot chatbot-typing';
            bubble.id = 'chatbotTyping';
            bubble.innerHTML = '<span></span><span></span><span></span>';
            messages.appendChild(bubble);
            messages.scrollTop = messages.scrollHeight;
        }

        function removeTyping() {
            const el = document.getElementById('chatbotTyping');
            if (el) el.remove();
        }

        function renderSuggestions(list) {
            suggestionsWrap.innerHTML = '';
            (list || []).forEach(function (text) {
                const chip = document.createElement('button');
                chip.type = 'button';
                chip.className = 'chatbot-chip';
                chip.textContent = text;
                chip.addEventListener('click', function () { sendMessage(text); });
                suggestionsWrap.appendChild(chip);
            });
        }

        function sendMessage(prefilled) {
            const message = (prefilled || input.value).trim();
            if (!message) return;

            addMessage(message, 'user');
            input.value = '';
            addTyping();

            fetch(window.CHATBOT_ASK_URL, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCsrfToken(),
                },
                body: JSON.stringify({ message: message }),
            })
                .then(function (resp) { return resp.json(); })
                .then(function (data) {
                    removeTyping();
                    if (data.ok) {
                        addMessage(data.reply, 'bot');
                        renderSuggestions(data.suggestions);
                    } else {
                        addMessage(data.error || 'Sorry, something went wrong.', 'bot');
                    }
                })
                .catch(function () {
                    removeTyping();
                    addMessage('Sorry, I could not reach the server. Please try again.', 'bot');
                });
        }

        form.addEventListener('submit', function (e) {
            e.preventDefault();
            sendMessage();
        });

        renderSuggestions([
            'How do I create an account?',
            'How does BMI tracking work?',
            'How do I log a meal?',
            'How do I connect a fitness device?',
        ]);
    });
})();
