document.querySelectorAll('#year').forEach((el) => { el.textContent = new Date().getFullYear(); });

// Barra de leitura (só nas páginas de texto)
const progressBar = document.getElementById('progress-bar');
if (progressBar) {
  const updateProgress = () => {
    const total = document.documentElement.scrollHeight - window.innerHeight;
    progressBar.style.width = `${total > 0 ? (window.scrollY / total) * 100 : 0}%`;
  };
  window.addEventListener('scroll', updateProgress, { passive: true });
  updateProgress();
}

// Menu do celular
const navToggle = document.getElementById('nav-toggle');
const mobileMenu = document.getElementById('mobile-menu');
if (navToggle && mobileMenu) {
  const setMenuOpen = (open) => {
    mobileMenu.classList.toggle('open', open);
    navToggle.setAttribute('aria-expanded', String(open));
    navToggle.setAttribute('aria-label', open ? 'Fechar menu' : 'Abrir menu');
  };
  navToggle.addEventListener('click', () => setMenuOpen(!mobileMenu.classList.contains('open')));
  mobileMenu.addEventListener('click', (e) => { if (e.target.closest('a')) setMenuOpen(false); });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && mobileMenu.classList.contains('open')) {
      setMenuOpen(false);
      navToggle.focus();
    }
  });
}

// Seção atual no menu
const navLinks = document.querySelectorAll('.nav-links a[href^="#"]');
if (navLinks.length) {
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(({ isIntersecting, target }) => {
      const link = document.querySelector(`.nav-links a[href="#${target.id}"]`);
      if (link) link.classList.toggle('active', isIntersecting);
    });
  }, { rootMargin: '-45% 0px -54% 0px' });
  document.querySelectorAll('section[id]').forEach((el) => observer.observe(el));
}

// Simulador: a resposta do ERP se perde e a integração tenta de novo
const sim = document.getElementById('sim');
if (sim) {
  const log = sim.querySelector('.sim-log');
  const orders = sim.querySelector('.sim-orders');
  const end = sim.querySelector('.sim-end');
  const packet = sim.querySelector('.packet');
  const key = sim.querySelector('#sim-key');
  const still = window.matchMedia('(prefers-reduced-motion: reduce)');
  let run = 0;

  const wait = (ms) => new Promise((done) => setTimeout(done, still.matches ? 0 : ms));
  const say = (text) => {
    const li = document.createElement('li');
    li.textContent = text;
    log.append(li);
  };
  const addOrder = (number, duplicated) => {
    const li = document.createElement('li');
    const b = document.createElement('b');
    b.textContent = number;
    li.append(b);
    if (duplicated) {
      li.className = 'dup';
      li.append('duplicado');
    }
    orders.append(li);
    return li;
  };
  const travel = async (from, to, lost = false) => {
    if (still.matches) return;
    packet.getAnimations().forEach((a) => a.cancel());
    await packet.animate(
      [
        { left: `${from}%`, opacity: 1, transform: 'scale(1)' },
        { left: `${to}%`, opacity: 1, transform: 'scale(1)', offset: lost ? 0.75 : 1 },
        ...(lost ? [{ left: `${to}%`, opacity: 0, transform: 'scale(2.4)' }] : []),
      ],
      { duration: lost ? 800 : 620, easing: 'ease-in-out' },
    ).finished.catch(() => {});
  };

  const play = async () => {
    const id = ++run;
    const useKey = key.checked;
    const stale = () => id !== run;
    log.replaceChildren();
    orders.replaceChildren();
    end.textContent = '';
    end.removeAttribute('data-state');

    say('Envia o pedido PV-481');
    await travel(0, 100); if (stale()) return;
    const first = addOrder('000731');
    await wait(350); if (stale()) return;
    await travel(100, 45, true); if (stale()) return;
    say('Tempo esgotado. O ERP gravou ou não?');
    await wait(1000); if (stale()) return;

    say(useKey ? 'Consulta a chave PV-481 antes de reenviar' : 'Tenta de novo');
    await travel(0, 100); if (stale()) return;
    if (useKey) first.classList.add('hit');
    else addOrder('000732', true);
    await wait(350); if (stale()) return;
    await travel(100, 0); if (stale()) return;
    say(useKey ? 'Já existe: 000731. Não reenvia' : 'Recebe 000732 e segue a vida');
    end.dataset.state = useKey ? 'ok' : 'bad';
    end.textContent = useKey
      ? 'Um pedido. A segunda tentativa encontrou o primeiro.'
      : 'Dois pedidos no ERP. Para a integração, deu tudo certo.';
  };

  sim.querySelector('button').addEventListener('click', play);
  key.addEventListener('change', play);
}

const calm = window.matchMedia('(prefers-reduced-motion: reduce)');

// O ponto acompanha a seção atual no menu
const navList = document.querySelector('.nav-links');
if (navList && navLinks.length) {
  const dot = document.createElement('li');
  dot.className = 'nav-dot';
  dot.setAttribute('aria-hidden', 'true');
  navList.append(dot);
  const follow = () => {
    const link = navList.querySelector('a.active');
    dot.style.opacity = link ? 1 : 0;
    if (link) dot.style.transform = `translateX(${link.offsetLeft + link.offsetWidth / 2}px)`;
  };
  new MutationObserver(follow).observe(navList, { subtree: true, attributeFilter: ['class'] });
  window.addEventListener('resize', follow);
}

// Bola que dá para pegar e arremessar
document.querySelectorAll('[data-ball]').forEach((box) => {
  const ball = document.createElement('div');
  ball.className = 'ball';
  ball.setAttribute('aria-hidden', 'true');
  box.append(ball);
  let x = 0, y = 0, vx = 0, vy = 0, held = null, frame = 0, last = 0;
  const maxX = () => box.clientWidth - ball.offsetWidth;
  const maxY = () => box.clientHeight - ball.offsetHeight;
  const draw = () => { ball.style.transform = `translate(${x}px, ${y}px)`; };
  const tick = (now) => {
    const dt = Math.min((now - last) / 1000, 0.032);
    last = now;
    vy += 2200 * dt;
    x += vx * dt;
    y += vy * dt;
    if (x < 0 || x > maxX()) { x = Math.max(0, Math.min(x, maxX())); vx *= -0.75; }
    if (y < 0) { y = 0; vy *= -0.5; }
    if (y >= maxY()) { y = maxY(); vy = Math.abs(vy) < 70 ? 0 : vy * -0.72; vx *= 0.985; }
    draw();
    const resting = y >= maxY() && vy === 0 && Math.abs(vx) < 6;
    frame = resting ? 0 : requestAnimationFrame(tick);
  };
  const release = () => {
    if (calm.matches) { y = maxY(); draw(); return; }
    if (!frame) { last = performance.now(); frame = requestAnimationFrame(tick); }
  };
  const place = () => { x = maxX() * 0.82; y = calm.matches ? maxY() : 0; draw(); };
  place();
  ball.addEventListener('pointerdown', (e) => {
    ball.setPointerCapture(e.pointerId);
    cancelAnimationFrame(frame);
    frame = 0; vx = 0; vy = 0;
    held = { dx: e.clientX - x, dy: e.clientY - y, px: e.clientX, py: e.clientY, t: e.timeStamp };
  });
  ball.addEventListener('pointermove', (e) => {
    if (!held) return;
    const dt = Math.max((e.timeStamp - held.t) / 1000, 0.008);
    vx = 0.6 * vx + 0.4 * ((e.clientX - held.px) / dt);
    vy = 0.6 * vy + 0.4 * ((e.clientY - held.py) / dt);
    Object.assign(held, { px: e.clientX, py: e.clientY, t: e.timeStamp });
    x = Math.max(0, Math.min(e.clientX - held.dx, maxX()));
    y = Math.max(0, Math.min(e.clientY - held.dy, maxY()));
    draw();
  });
  const drop = () => { if (held) { held = null; release(); } };
  ball.addEventListener('pointerup', drop);
  ball.addEventListener('pointercancel', drop);
  window.addEventListener('resize', () => { x = Math.min(x, maxX()); release(); });
  new IntersectionObserver(([entry], io) => {
    if (entry.isIntersecting) { io.disconnect(); release(); }
  }, { threshold: 0.35 }).observe(box);
});

// Carga por comparação: só grava o que mudou
const sync = document.getElementById('sync');
if (sync) {
  const source = [...sync.querySelectorAll('.cells button')];
  const copy = [...sync.querySelectorAll('.cells span')];
  const status = sync.querySelector('[role="status"]');
  const go = sync.querySelector('.toy-go');
  const differs = (i) => source[i].textContent !== copy[i].textContent;
  source.forEach((cell, i) => cell.addEventListener('click', () => {
    cell.textContent = String(100 + ((Number(cell.textContent) + 37) % 900));
    cell.classList.toggle('changed', differs(i));
    const n = source.filter((_, j) => differs(j)).length;
    status.textContent = n === 1 ? '1 registro mudou no ERP.' : `${n} registros mudaram no ERP.`;
  }));
  go.addEventListener('click', async () => {
    const changed = source.map((_, i) => i).filter(differs);
    go.disabled = true;
    for (const i of changed) {
      copy[i].textContent = source[i].textContent;
      copy[i].classList.add('wrote');
      source[i].classList.remove('changed');
      await new Promise((done) => setTimeout(done, calm.matches ? 0 : 220));
      copy[i].classList.remove('wrote');
    }
    go.disabled = false;
    status.textContent = changed.length
      ? `Leu 12, gravou ${changed.length}. O resto já estava igual.`
      : 'Leu 12, gravou 0. Mude algum número do ERP.';
  });
}

// Mini Kanban: clique ou arraste
const board = document.getElementById('board');
if (board) {
  const cols = [...board.querySelectorAll('.board-col')];
  const cards = [...board.querySelectorAll('.board-card')];
  const status = document.getElementById('board-status');
  let dragged = null;
  const label = (card) => {
    const col = card.parentElement.querySelector('h4').textContent;
    card.setAttribute('aria-label', `${card.textContent}, em ${col}. Mover`);
  };
  const move = (card, col) => {
    const from = card.getBoundingClientRect();
    const hadFocus = document.activeElement === card;
    col.append(card);
    if (hadFocus) card.focus();
    label(card);
    const to = card.getBoundingClientRect();
    if (!calm.matches) {
      card.animate(
        [{ transform: `translate(${from.left - to.left}px, ${from.top - to.top}px) rotate(3deg)` }, { transform: 'none' }],
        { duration: 320, easing: 'cubic-bezier(0.3, 1.3, 0.5, 1)' },
      );
    }
    const left = cards.filter((c) => c.parentElement !== cols[2]).length;
    status.textContent = left
      ? `Falta${left > 1 ? 'm' : ''} ${left} para cancelar as licenças.`
      : 'Tudo pronto: R$ 180 mil por ano a menos em licenças.';
  };
  cards.forEach((card) => {
    label(card);
    card.draggable = true;
    card.addEventListener('click', () => move(card, cols[(cols.indexOf(card.parentElement) + 1) % cols.length]));
    card.addEventListener('dragstart', (e) => { dragged = card; e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', card.textContent); });
    card.addEventListener('dragend', () => { dragged = null; cols.forEach((c) => c.classList.remove('over')); });
  });
  cols.forEach((col) => {
    col.addEventListener('dragover', (e) => { if (dragged) { e.preventDefault(); col.classList.add('over'); } });
    col.addEventListener('dragleave', (e) => { if (!col.contains(e.relatedTarget)) col.classList.remove('over'); });
    col.addEventListener('drop', (e) => {
      e.preventDefault();
      col.classList.remove('over');
      if (dragged && dragged.parentElement !== col) move(dragged, col);
    });
  });
}

// CNAB 400, posições 109 a 139: o que é gravado e o que o banco lê
const record = document.getElementById('record');
if (record) {
  const value = record.querySelector('#cnab-value');
  const due = record.querySelector('#cnab-due');
  const push = record.querySelector('button');
  const fields = [...record.querySelectorAll('dd')];
  const reads = record.querySelector('.bank-reads');
  const money = (digits) => (Number(digits) / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
  const readDate = (raw) => {
    const [d, m, y] = [raw.slice(0, 2), raw.slice(2, 4), raw.slice(4)].map(Number);
    const date = new Date(2000 + y, m - 1, d);
    return date.getMonth() === m - 1 && date.getDate() === d
      ? `com vencimento em ${date.toLocaleDateString('pt-BR')}`
      : `com vencimento no dia ${raw.slice(0, 2)} do mês ${raw.slice(2, 4)}`;
  };
  const render = () => {
    const cents = value.value.replace(/\D/g, '').slice(-9);
    const [y, m, d] = (due.value || '2027-01-15').split('-');
    const broken = push.getAttribute('aria-pressed') === 'true';
    let line = `010000000481${d}${m}${y.slice(-2)}${cents.padStart(13, '0')}`;
    if (broken) line = ` ${line}`.slice(0, 31);
    const parts = [line.slice(0, 2), line.slice(2, 12), line.slice(12, 18), line.slice(18, 31)];
    parts.forEach((part, i) => { fields[i].textContent = part; });
    record.classList.toggle('broken', broken);
    push.textContent = broken ? 'Consertar' : 'Empurrar uma posição';
    reads.textContent = `O banco lê: boleto de ${money(parts[3])}, ${readDate(parts[2])}.`;
  };
  value.addEventListener('input', () => {
    const cents = value.value.replace(/\D/g, '').slice(0, 9);
    value.value = (Number(cents) / 100).toLocaleString('pt-BR', { minimumFractionDigits: 2 });
    render();
  });
  due.addEventListener('input', render);
  push.addEventListener('click', () => {
    push.setAttribute('aria-pressed', String(push.getAttribute('aria-pressed') !== 'true'));
    render();
  });
  render();
}

// O ponto percorre a trajetória
const steps = document.querySelector('.steps');
if (steps) {
  const stops = [...steps.querySelectorAll('li')];
  const walker = document.createElement('li');
  walker.className = 'walker';
  walker.setAttribute('aria-hidden', 'true');
  steps.append(walker);
  const goTo = (li) => {
    const column = window.matchMedia('(max-width: 560px)').matches;
    walker.style.left = column ? '' : `${li.offsetLeft - 5}px`;
    walker.style.top = column ? `${li.offsetTop}px` : '';
  };
  goTo(stops[0]);
  let at = 0;
  new IntersectionObserver(([entry], io) => {
    if (!entry.isIntersecting) return;
    io.disconnect();
    const walk = () => { at += 1; goTo(stops[at]); if (at < stops.length - 1) setTimeout(walk, calm.matches ? 0 : 650); };
    setTimeout(walk, calm.matches ? 0 : 400);
  }, { threshold: 0.8 }).observe(steps);
  stops.forEach((li) => li.addEventListener('pointerenter', () => { if (at === stops.length - 1) goTo(li); }));
  steps.addEventListener('pointerleave', () => { if (at === stops.length - 1) goTo(stops[at]); });
  window.addEventListener('resize', () => goTo(stops[at]));
}

// Copiar e-mail
const copyMail = document.getElementById('copy-mail');
if (copyMail) {
  copyMail.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText('armelingu@gmail.com');
      copyMail.textContent = 'Copiado!';
    } catch {
      copyMail.textContent = 'Não copiou';
    }
    setTimeout(() => { copyMail.textContent = 'Copiar'; }, 1800);
  });
}

// Desenhos à mão: o traço aparece quando o desenho entra na tela
document.querySelectorAll('.sketch').forEach((figure) => {
  if (calm.matches) return;
  figure.classList.add('waiting');
  new IntersectionObserver(([entry], io) => {
    if (!entry.isIntersecting) return;
    io.disconnect();
    figure.classList.add('drawing');
    figure.classList.remove('waiting');
  }, { threshold: 0.15 }).observe(figure);
});
