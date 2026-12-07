// Run with Node.js from any directory. The repository already includes markdown-it.
const fs = require('node:fs');
const path = require('node:path');
const MarkdownIt = require('../coursework/assignments/01-mads-lens/vendor/markdown-it-15.0.3.min.js');

const root = path.resolve(__dirname, '..');
const publicFiles = 'https://github.com/LudovicoYIN/CS2680-dev/blob/v0.1.0/';
const css = fs.readFileSync(path.join(__dirname, 'reader.css'), 'utf8');
const chapterDirs = fs.readdirSync(__dirname, {withFileTypes: true})
  .filter(entry => entry.isDirectory() && entry.name.startsWith('chapter-'))
  .map(entry => entry.name).sort();

function render(directory) {
  const md = new MarkdownIt();
  const escape = md.utils.escapeHtml;
  const source = fs.readFileSync(path.join(directory, 'README.md'), 'utf8');
  const tokens = md.parse(source, {});
  const headings = [];
  md.renderer.rules.answer_open = () => '<details class="answer"><summary>参考解答</summary><p>';
  md.renderer.rules.answer_close = () => '</p></details>\n';
  let title;
  for (const [i, token] of tokens.entries()) {
    if (token.type === 'inline' && token.content.startsWith('**参考解答**　')) {
      tokens[i - 1].type = 'answer_open';
      tokens[i + 1].type = 'answer_close';
      token.children = md.parseInline(token.content.slice('**参考解答**　'.length), {})[0].children;
    }
    if (token.type !== 'heading_open') continue;
    const label = tokens[i + 1].content;
    if (token.tag === 'h1') title = label;
    if (token.tag === 'h3' && label.startsWith('章末练习')) {
      token.attrSet('id', 'practice');
      headings.push({id: 'practice', label: '章末练习'});
    }
    if (token.tag === 'h2') {
      const id = 'section-' + (headings.length + 1);
      token.attrSet('id', id);
      headings.push({id, label});
    }
  }
  for (const token of tokens.flatMap(token => token.children || [])) {
    if (token.type !== 'link_open') continue;
    const href = token.attrGet('href');
    if (/^(https?:|#)/.test(href)) continue;
    const target = path.resolve(directory, href.split('#')[0]);
    if (!fs.existsSync(target)) throw Error('Missing file: ' + target);
    const repoPath = path.relative(root, target);
    if (repoPath.startsWith('book/') && href.endsWith('README.md')) {
      token.attrSet('href', href.replace(/README\.md$/, 'index.html'));
    } else if (repoPath.startsWith('book/chapter-01/workshop/')) {
      token.attrSet('data-print-path', repoPath);
    } else if (repoPath.startsWith('doc/zh-doc/slides/')) {
      token.attrSet('data-print-url', publicFiles + repoPath);
    } else if (repoPath.startsWith('coursework/assignments/') && /\/(results|latency-exercise)\//.test(repoPath)) {
      token.attrSet('data-print-url', publicFiles + repoPath);
    } else {
      token.attrSet('href', publicFiles + repoPath);
    }
  }
  const chapter = directory !== __dirname;
  const index = chapterDirs.indexOf(path.basename(directory));
  const neighbors = chapter ? [
    [chapterDirs[index - 1], '上一章'],
    [chapterDirs[index + 1], '下一章'],
  ].filter(([name]) => name).map(([name, label]) =>
    `<a href="../${name}/index.html">${label} · ${name.slice(-2)}</a>`).join('') : '';
  const menu = headings.map(({id, label}) =>
    '<a href="#' + id + '">' + escape(label) + '</a>').join('\n');
  const html = `<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>${escape(title)}</title><style>${css}</style></head>
<body class="${chapter ? 'chapter' : 'contents'}">
<header><div class="bar"><a href="${chapter ? '../index.html' : '#main'}">CS2680 · 教材目录</a><button type="button" onclick="window.print()">打印 / 存为 PDF</button></div></header>
<div class="layout"><nav aria-label="本页目录"><strong>本页目录</strong>${menu}</nav>
<main id="main">${md.renderer.render(tokens,md.options,{})}${neighbors ? `<footer aria-label="章节翻页">${neighbors}</footer>` : ''}</main></div>
<script>
const closedAnswers = new Set();
window.addEventListener('beforeprint', () => {
  for (const answer of document.querySelectorAll('details.answer:not([open])')) {
    closedAnswers.add(answer);
    answer.open = true;
  }
});
window.addEventListener('afterprint', () => {
  for (const answer of closedAnswers) answer.open = false;
  closedAnswers.clear();
});
${source.includes('](workshop/') ? `for (const a of document.querySelectorAll('[data-print-path]')) {
  const local = a.getAttribute('href');
  window.addEventListener('beforeprint', () => a.removeAttribute('href'));
  window.addEventListener('afterprint', () => a.setAttribute('href', local));
}
` : ''}for (const a of document.querySelectorAll('[data-print-url]')) {
  const local = a.getAttribute('href');
  window.addEventListener('beforeprint', () => a.setAttribute('href', a.dataset.printUrl));
  window.addEventListener('afterprint', () => a.setAttribute('href', local));
}
</script></body></html>\n`;
  fs.writeFileSync(path.join(directory, 'index.html'), html);
}
render(__dirname);
for (const name of chapterDirs) render(path.join(__dirname, name));
