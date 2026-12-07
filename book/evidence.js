// This page works from file://. All measurements are embedded by the book builder.
(() => {
  const lab = document.querySelector('.evidence-lab');
  if (!lab) return;
  const data = JSON.parse(lab.querySelector('script[type="application/json"]').textContent);
  const el = (tag, text) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  };
  function table(headers, rows) {
    const grid = el('table');
    const head = grid.createTHead().insertRow();
    for (const name of headers) {
      const th = el('th', name);
      th.scope = 'col';
      head.append(th);
    }
    const body = grid.createTBody();
    for (const row of rows) {
      const tr = body.insertRow();
      for (const value of row) tr.insertCell().textContent = value;
    }
    return grid;
  }

  const select = el('select');
  const chooser = el('label', '选择记录 ');
  chooser.append(select);
  const task = el('div');
  const feedback = el('p');
  feedback.setAttribute('role', 'status');
  function numeric(question, unit, assess) {
    const form = el('form');
    const label = el('label', question + ' ');
    const input = el('input');
    input.type = 'number';
    input.step = 'any';
    input.required = true;
    const quantity = el('span');
    quantity.className = 'quantity';
    quantity.append(input, document.createTextNode(' ' + unit));
    label.append(quantity);
    const button = el('button', '核对计算');
    button.type = 'submit';
    form.append(label, button);
    form.addEventListener('submit', event => {
      event.preventDefault();
      feedback.textContent = assess(input.valueAsNumber);
    });
    task.append(form);
  }

  function trace(mode) {
    const rows = data.turns[mode === 2 ? 1 : 0];
    const choices = el('div');
    const labels = ['哪一行最先给出文件里实际读到的内容？',
      '主会话在哪一行收到子智能体的报告？', '追问这一轮，哪一行能证明又执行了 Read？'];
    choices.className = 'record-choices';
    task.append(el('p', labels[mode]), choices);
    function choose(row) {
      if (!row) {
        feedback.textContent = mode === 2 ? '对。这轮只有回答和整轮结果。要证明文件现在的内容，需要一次新的 Read 及其回执。' : '这轮保留了两次 tool_result。先把它们各自的 ID 与发起调用的行连起来。';
      } else if (mode === 2) {
        feedback.textContent = '第 ' + row.line + ' 行记录的是' + (row.kind === 'result' ? '整轮结束' : '模型回答') + '。答案里再次出现编号，也可以来自会话历史。再找找有没有新的工具请求和回执。';
      } else if (row.kind === 'tool_result' && row.id === (mode === 0 ? 'call-read' : 'call-reader')) {
        feedback.textContent = mode === 0 ? '对。第 3 行请求 Read，第 4 行用相同的 call-read 返回文件内容。第 6 行属于外层委派。' : '对。第 6 行的 call-reader 连回第 1 行的 Agent。第 4 行是子任务在读取时获得的原文。';
      } else {
        feedback.textContent = row.kind === 'tool_use' ? '这行发出了请求。继续向下找 tool_result，并核对它要配给哪次调用。' :
          row.kind === 'tool_result' ? '这是另一层的回执。把 call-read 连回 Read，把 call-reader 连回 Agent，再看题目问的是哪一层。' :
          '这行记录文字或整轮结果。要给内容找来源，请定位能连回具体调用的 tool_result。';
      }
    }
    for (const row of [...rows, null]) {
      const name = row ? '第 ' + row.line + ' 行' : '本轮没有这条记录';
      const button = el('button', name);
      button.type = 'button';
      if (row) {
        button.setAttribute('aria-label', name);
        const typeAndId = el('code', [row.kind, row.id].filter(Boolean).join(' · '));
        const excerpt = el('small', row.summary);
        typeAndId.id = 'record-type-' + row.line;
        excerpt.id = 'record-excerpt-' + row.line;
        button.setAttribute('aria-describedby', typeAndId.id + ' ' + excerpt.id);
        button.append(typeAndId, excerpt);
      }
      button.addEventListener('click', () => {
        choose(row);
        button.after(feedback);
      });
      choices.append(button);
    }
  }

  function timeline(index) {
    const r = data.rows[index];
    const end = r.end * 1000;
    const first = r.first * 1000;
    const remaining = end - first;
    task.append(el('p', data.model + ' · ' + r.prompt),
      table(['客户端观测点', '距发出请求（毫秒）'], [['发出', 0], ['首次看到输出', first.toFixed(3)], ['接收结束', end.toFixed(3)]]));
    numeric('首次看到输出后，又过了多久才结束？取最近的整数。', '毫秒', answer => {
      if (answer === Math.round(remaining)) return '对。' + end.toFixed(3) + ' − ' + first.toFixed(3) + ' ≈ ' + Math.round(remaining) + ' 毫秒。这段从客户端首次看到内容开始。要测 GPU 的 prefill，还需要设备侧另两个时间点。';
      if (answer === Math.round(first)) return '你算的是从发出请求到首次看到内容。把秒表的起点移到第二行。';
      if (answer === Math.round(end)) return '这是整次请求的耗时。用户已经在第二行看见了输出。';
      return '表中三行用了同一个起点。用最后一行减去第二行，保持毫秒单位，最后再取整。';
    });
  }

  function batch(index) {
    const clients = index === 0 ? 2 : 1;
    const rows = data.rows.filter(row => row.clients === clients);
    const baseline = rows.find(row => row.profile === 'baseline');
    const candidate = rows.find(row => row.profile === 'parallel2');
    const rate = row => row.tokens / row.wall;
    const change = (rate(candidate) / rate(baseline) - 1) * 100;
    task.append(table(['配置', '客户端', '正确请求', '输出词元', '整批墙钟秒数'],
      rows.map(row => [row.profile, row.clients, row.passed + '/' + row.count, row.tokens, row.wall.toFixed(3)])));
    numeric('从 baseline 换成 parallel2，整批吞吐量变化了百分之几？降幅用负数，保留一位小数。', '%', answer => {
      if (Math.abs(answer - Number(change.toFixed(1))) < 0.0001) return '对。两行分别为 ' + rate(baseline).toFixed(2) + ' 和 ' + rate(candidate).toFixed(2) + ' 词元/秒，变化 ' + change.toFixed(1) + '%。' + (clients === 2 ? '换成一个客户端，检验这句话还成立吗？' : '本批次差异很小，只有一次观测，难以判断稳定的方向。');
      if ([rate(candidate),rate(baseline)].some(r => Math.abs(r-answer)<0.1)) return '你填的是每秒词元数。现在用候选速率除以基线速率，减 1，再换算成百分数。';
      return '先用每行的输出词元数除以该行的墙钟秒数。比较两个速率时以 baseline 为分母，保留正负号，最后再四舍五入。';
    });
  }

  const modes = {
    trace: ['追到文件原文', '找到委派回执', '切到同一会话的追问'],
    time: ['第一题 · 乘法', '第二题 · 反转字符串', '第三题 · 输出数组'],
    batch: ['两个客户端', '一个客户端']
  };
  for (const [index, name] of modes[data.kind].entries()) {
    const option = el('option', name);
    option.value = index;
    select.append(option);
  }
  function render() {
    feedback.textContent = '';
    lab.append(feedback);
    task.replaceChildren();
    ({trace, time:timeline, batch})[data.kind](Number(select.value));
  }
  select.addEventListener('change', render);
  lab.append(chooser, task, feedback);
  lab.hidden = false;
  render();
})();
