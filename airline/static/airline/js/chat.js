// AI аялал зөвлөх: хүсэлтийг AJAX-аар илгээж, зөвлөмжийн картуудыг хуудас дахин ачааллахгүйгээр харуулна.
(function () {
  const form = document.getElementById('chatForm');
  if (!form) return;
  const box = document.getElementById('chatBox');
  const input = document.getElementById('chatInput');
  const send = document.getElementById('chatSend');
  const csrf = form.querySelector('[name=csrfmiddlewaretoken]').value;

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    return node;
  }

  function addMsg(text, cls) {
    const div = el('div', 'chat-msg ' + cls, text);
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
    return div;
  }

  function resultCard(r) {
    const a = el('a', 'rec-card');
    a.href = r.url;
    if (r.image) {
      const img = el('img');
      img.src = r.image;
      img.alt = r.city;
      a.appendChild(img);
    } else {
      a.appendChild(el('div', 'img-placeholder', r.code));
    }
    const body = el('div', 'rec-body');
    body.appendChild(el('strong', '', r.city));
    body.appendChild(el('small', '', r.country + ' · ' + r.price));
    if (r.match > 0) body.appendChild(el('span', 'rec-match', 'Тохирол ' + r.match + '%'));
    if (r.reasons.length) body.appendChild(el('small', 'rec-reasons', '✓ ' + r.reasons.join(', ')));
    a.appendChild(body);
    return a;
  }

  async function ask(question) {
    addMsg(question, 'user');
    const typing = addMsg('Хайж байна…', 'bot typing');
    input.value = '';
    send.disabled = true;
    try {
      const res = await fetch(form.action, {
        method: 'POST',
        headers: { 'X-CSRFToken': csrf },
        body: new URLSearchParams({ question }),
      });
      const data = await res.json();
      typing.remove();
      const msg = addMsg(data.answer, data.ok ? 'bot' : 'bot error');
      if (data.results && data.results.length) {
        const grid = el('div', 'rec-grid');
        data.results.forEach(r => grid.appendChild(resultCard(r)));
        msg.appendChild(grid);
        box.scrollTop = box.scrollHeight;
      }
    } catch (e) {
      typing.remove();
      addMsg('Сервертэй холбогдож чадсангүй. Дахин оролдоно уу.', 'bot error');
    } finally {
      send.disabled = false;
      input.focus();
    }
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    const q = input.value.trim();
    if (q) ask(q);
  });

  document.querySelectorAll('.chat-suggest button').forEach(function (btn) {
    btn.addEventListener('click', function () { ask(btn.dataset.q); });
  });

  box.scrollTop = box.scrollHeight;
})();
