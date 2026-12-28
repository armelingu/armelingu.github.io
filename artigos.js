// Peças interativas dos artigos. Cada bloco só roda na página que tem o elemento.
(() => {
  const still = window.matchMedia('(prefers-reduced-motion: reduce)');
  const wait = (ms) => new Promise((done) => setTimeout(done, still.matches ? 0 : ms));
  const el = (tag, text, className) => {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  };

  // Retry: dois workers disputando a mesma chave
  const race = document.getElementById('race');
  if (race) {
    const [laneA, laneB, orders] = race.querySelectorAll('ol');
    const lock = race.querySelector('input');
    const end = race.querySelector('[role="status"]');
    let run = 0;
    const play = async () => {
      const id = ++run;
      const steps = lock.checked
        ? [[laneA, 'Pega o lock'], [laneB, 'Espera o lock'], [laneA, 'Consulta: não existe'], [laneA, 'Inclui o pedido'], [orders, '000731'],
          [laneA, 'Solta o lock'], [laneB, 'Pega o lock'], [laneB, 'Consulta: já existe'], [laneB, 'Não inclui']]
        : [[laneA, 'Consulta: não existe'], [laneB, 'Consulta: não existe'], [laneA, 'Inclui o pedido'], [orders, '000731'],
          [laneB, 'Inclui o pedido'], [orders, '000732', 'dup']];
      [laneA, laneB, orders].forEach((list) => list.replaceChildren());
      end.textContent = '';
      for (const [list, text, className] of steps) {
        await wait(480);
        if (id !== run) return;
        list.append(el('li', text, className));
      }
      end.textContent = lock.checked
        ? 'Um pedido. O segundo worker só olhou depois que o primeiro terminou.'
        : 'Dois pedidos. Os dois consultaram antes de alguém gravar.';
    };
    race.querySelector('button').addEventListener('click', play);
    lock.addEventListener('change', play);
    new IntersectionObserver(([entry], io) => {
      if (entry.isIntersecting) { io.disconnect(); if (!run) play(); }
    }, { threshold: 0.6 }).observe(race);
  }

  // ETL: z-score do dia contra o histórico
  const zscore = document.getElementById('zscore');
  if (zscore) {
    const normal = [412, 388, 431, 405, 367, 442, 398, 420, 379, 409, 436, 391, 402, 425, 373, 415, 396, 440, 384, 407];
    const closing = [1384, 1512, 1297, 1441, 1356, 1478];
    const range = zscore.querySelector('input[type="range"]');
    const season = zscore.querySelector('input[type="checkbox"]');
    const presets = [...zscore.querySelectorAll('[data-value]')];
    const bars = zscore.querySelector('.bars');
    const out = zscore.querySelector('output');
    const end = zscore.querySelector('[role="status"]');
    let isClosing = false;
    const render = () => {
      const today = Number(range.value);
      const base = isClosing && season.checked ? closing : normal;
      const mean = base.reduce((a, b) => a + b, 0) / base.length;
      const sd = Math.sqrt(base.reduce((a, b) => a + (b - mean) ** 2, 0) / base.length);
      const z = (today - mean) / sd;
      const alert = Math.abs(z) > 3;
      bars.replaceChildren(...[...base, today].map((v, i) => {
        const bar = el('i', '', i === base.length ? `today${alert ? ' alert' : ''}` : '');
        bar.style.height = `${Math.max(1.5, (v / 1700) * 100)}%`;
        return bar;
      }));
      out.textContent = today.toLocaleString('pt-BR');
      const score = `z = ${z.toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })}`;
      let verdict = 'Dentro do esperado.';
      if (alert) verdict = today < mean ? 'Alerta: veio pouco demais.' : 'Alerta: veio muito mais que o normal.';
      if (alert && isClosing && !season.checked) verdict = 'Alerta falso: é só o fechamento do mês.';
      end.textContent = `${score}. ${verdict}`;
      end.dataset.state = alert ? 'bad' : 'ok';
      presets.forEach((b) => b.setAttribute('aria-pressed', String((b.dataset.closing === 'true') === isClosing && Number(b.dataset.value) === today)));
    };
    presets.forEach((b) => b.addEventListener('click', () => {
      isClosing = b.dataset.closing === 'true';
      range.value = b.dataset.value;
      render();
    }));
    range.addEventListener('input', render);
    season.addEventListener('change', render);
    render();
  }

  // RAG: o que a busca encontra e o que o modelo responde
  const rag = document.getElementById('rag');
  if (rag) {
    const answers = [
      { hits: ['item'], text: 'É o item contábil do pedido de compra, na tabela SC7.', ok: true },
      { hits: ['venc'], text: 'Na SE2, no campo E2_VENCREA.', ok: true },
      { hits: ['item', 'custo'], text: '“Ligue a SC7 à CTT010 pelo campo C7_ITEMCTA.” Parece certo, mas é invenção: a busca trouxe pedaços soltos.', ok: false },
    ];
    const joined = { hits: ['custo', 'link'], text: 'Pelo campo C7_CC, que liga a SC7 à CTT010.', ok: true };
    const questions = [...rag.querySelectorAll('[data-q]')];
    const graph = rag.querySelector('input');
    const docs = [...rag.querySelectorAll('[data-doc]')];
    const end = rag.querySelector('[role="status"]');
    let current = 0;
    const render = () => {
      const answer = current === 2 && graph.checked ? joined : answers[current];
      questions.forEach((b, i) => b.setAttribute('aria-pressed', String(i === current)));
      docs.forEach((d) => {
        if (d.dataset.doc === 'link') d.hidden = !graph.checked;
        d.classList.toggle('hit', answer.hits.includes(d.dataset.doc));
      });
      end.textContent = answer.text;
      end.dataset.state = answer.ok ? 'ok' : 'bad';
    };
    questions.forEach((b, i) => b.addEventListener('click', () => { current = i; render(); }));
    graph.addEventListener('change', render);
    render();
  }

  // Gateway: ache a linha errada
  const review = document.getElementById('review');
  if (review) {
    const rounds = [
      { code: ['def montar_pedido(pedido):', '    return {', '        "cliente": pedido.cliente,', '        "emissao": pedido.data.isoformat(),', '        "valor": f"{pedido.valor:.2f}",', '    }'],
        bad: [3], why: 'Achou. O ERP espera AAAAMMDD, sem separador. O teste passava porque nasceu com a mesma suposição.' },
      { code: ['def enviar(pedido):', '    try:', '        resposta = erp.incluir(pedido)', '        return {"status": "ok", "id": resposta.id}', '    except Exception:', '        return {"status": "sucesso parcial"}'],
        bad: [4, 5], why: 'Achou. Um timeout de verdade cairia aqui e voltaria como sucesso.' },
      { code: ['def enviar_lote(pedidos):', '    with ThreadPoolExecutor(max_workers=10) as pool:', '        respostas = pool.map(enviar, pedidos)', '    return list(respostas)'],
        bad: [1, 2], why: 'Achou. O webservice trava com várias conexões do mesmo usuário. A otimização óbvia derruba o canal.' },
    ];
    const list = review.querySelector('ol');
    const title = review.querySelector('.toy-title');
    const end = review.querySelector('[role="status"]');
    const next = review.querySelector('.toy-go');
    let at = 0;
    let misses = 0;
    const show = () => {
      const { code, bad, why } = rounds[at];
      title.textContent = `Ache a linha errada (${at + 1} de ${rounds.length})`;
      end.textContent = 'Compila e passa no teste. Clique na linha suspeita.';
      end.removeAttribute('data-state');
      next.hidden = true;
      list.replaceChildren(...code.map((line, i) => {
        const li = el('li');
        const button = el('button', line);
        button.type = 'button';
        button.addEventListener('click', () => {
          if (!next.hidden) return;
          if (!bad.includes(i)) {
            misses += 1;
            button.classList.remove('miss');
            void button.offsetWidth;
            button.classList.add('miss');
            end.textContent = 'Essa linha está certa. Tente outra.';
            return;
          }
          bad.forEach((b) => list.children[b].firstChild.classList.add('found'));
          const last = at === rounds.length - 1;
          end.textContent = last ? `${why} ${misses ? `Você errou ${misses} ${misses === 1 ? 'clique' : 'cliques'}.` : 'Nenhum clique errado!'}` : why;
          end.dataset.state = 'ok';
          next.textContent = last ? 'Jogar de novo' : 'Próximo trecho';
          next.hidden = false;
        });
        li.append(button);
        return li;
      }));
    };
    next.addEventListener('click', () => {
      at = (at + 1) % rounds.length;
      if (at === 0) misses = 0;
      show();
      list.querySelector('button').focus({ preventScroll: true });
    });
    show();
  }

  // Estêncil: limiar único e duplo, calculados aqui mesmo
  const stencil = document.getElementById('stencil');
  if (stencil) {
    const [photo, result] = stencil.querySelectorAll('canvas');
    const range = stencil.querySelector('input[type="range"]');
    const double = stencil.querySelector('input[type="checkbox"]');
    const end = stencil.querySelector('[role="status"]');
    const W = photo.width;
    const H = photo.height;
    const ctx = photo.getContext('2d', { willReadFrequently: true });

    ctx.fillStyle = '#6f7480';
    ctx.fillRect(0, 0, W, H);
    const petal = (angle, length, width, tone) => {
      ctx.save();
      ctx.translate(W / 2, H * 0.84);
      ctx.rotate(angle);
      const shade = ctx.createLinearGradient(0, 0, 0, -length);
      shade.addColorStop(0, `rgb(${tone - 62},${tone - 62},${tone - 58})`);
      shade.addColorStop(1, `rgb(${tone},${tone},${tone + 3})`);
      ctx.fillStyle = shade;
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.bezierCurveTo(-width, -length * 0.35, -width * 0.8, -length * 0.8, 0, -length);
      ctx.bezierCurveTo(width * 0.8, -length * 0.8, width, -length * 0.35, 0, 0);
      ctx.fill();
      ctx.restore();
    };
    [[-1.2, 128, 30, 176], [1.2, 128, 30, 170], [-0.82, 150, 36, 192], [0.82, 150, 36, 186], [-0.42, 166, 38, 204], [0.42, 166, 38, 199], [0, 172, 40, 214]]
      .forEach((p) => petal(...p));

    const image = ctx.getImageData(0, 0, W, H);
    let seed = 7;
    const random = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    const gray = new Float32Array(W * H);
    for (let i = 0; i < gray.length; i += 1) {
      const noise = (random() - 0.5) * 20;
      for (let c = 0; c < 3; c += 1) image.data[i * 4 + c] += noise;
      gray[i] = image.data[i * 4];
    }
    ctx.putImageData(image, 0, 0);

    const blur = (src, sigma) => {
      const r = Math.ceil(sigma * 3);
      const kernel = Array.from({ length: 2 * r + 1 }, (_, i) => Math.exp(-((i - r) ** 2) / (2 * sigma * sigma)));
      const sum = kernel.reduce((a, b) => a + b, 0);
      const pass = (input, horizontal) => {
        const output = new Float32Array(W * H);
        for (let y = 0; y < H; y += 1) {
          for (let x = 0; x < W; x += 1) {
            let total = 0;
            for (let k = -r; k <= r; k += 1) {
              const xx = horizontal ? Math.min(W - 1, Math.max(0, x + k)) : x;
              const yy = horizontal ? y : Math.min(H - 1, Math.max(0, y + k));
              total += input[yy * W + xx] * kernel[k + r];
            }
            output[y * W + x] = total / sum;
          }
        }
        return output;
      };
      return pass(pass(src, true), false);
    };
    const fine = blur(gray, 1.8);
    const wide = blur(gray, 3.4);
    const edge = fine.map((v, i) => wide[i] - v);

    const rctx = result.getContext('2d');
    const render = () => {
      const high = Number(range.value) / 10;
      const low = double.checked ? high * 0.42 : high;
      const keep = new Uint8Array(W * H);
      const stack = [];
      edge.forEach((v, i) => { if (v >= high) { keep[i] = 1; stack.push(i); } });
      while (stack.length) {
        const i = stack.pop();
        const x = i % W;
        for (let dy = -1; dy <= 1; dy += 1) {
          for (let dx = -1; dx <= 1; dx += 1) {
            const j = i + dy * W + dx;
            if (x + dx < 0 || x + dx >= W || j < 0 || j >= keep.length || keep[j] || edge[j] < low) continue;
            keep[j] = 1;
            stack.push(j);
          }
        }
      }
      const data = rctx.createImageData(W, H);
      keep.forEach((on, i) => {
        const tone = on ? 20 : 255;
        data.data.set([tone, tone, on ? 31 : 255, 255], i * 4);
      });
      rctx.putImageData(data, 0, 0);
      end.textContent = double.checked
        ? 'Limiar duplo: a linha fraca fica quando encosta em uma forte.'
        : 'Limiar único: baixo demais traz ruído, alto demais corta o contorno.';
    };
    range.addEventListener('input', render);
    double.addEventListener('change', render);
    render();
  }
})();
