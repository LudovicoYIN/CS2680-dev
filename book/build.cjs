// Run with Node.js from any directory. The repository already includes markdown-it.
const fs = require('node:fs');
const path = require('node:path');
const MarkdownIt = require('../coursework/assignments/01-mads-lens/vendor/markdown-it-15.0.3.min.js');

const evidence = require('./reader/evidence.cjs');
const evidenceScript = fs.readFileSync(path.join(__dirname, 'reader/evidence.js'), 'utf8');
const root = path.resolve(__dirname, '..');
const revision = process.env.COURSEBOOK_REVISION || 'main';
const repository = process.env.GITHUB_REPOSITORY || 'LudovicoYIN/cs2680-zh';
const publicFiles = `https://github.com/${repository}/blob/${revision}/`;
const css = fs.readFileSync(path.join(__dirname, 'reader/reader.css'), 'utf8');
const chapterDirs = fs.readdirSync(__dirname, {withFileTypes: true})
  .filter(entry => entry.isDirectory() && entry.name.startsWith('chapter-'))
  .map(entry => entry.name).sort();

const printLinks = `for (const a of document.querySelectorAll('[data-print-url], [data-print-path]')) {
  const local = a.getAttribute('href');
  window.addEventListener('beforeprint', () => {
    if (a.dataset.printUrl) a.setAttribute('href', a.dataset.printUrl);
    else a.removeAttribute('href');
  });
  window.addEventListener('afterprint', () => a.setAttribute('href', local));
}`;

function render(directory) {
  const md = new MarkdownIt();
  const escape = md.utils.escapeHtml;
  const source = fs.readFileSync(path.join(directory, 'README.md'), 'utf8');
  const tokens = md.parse(source, {});
  const headings = [];
  md.renderer.rules.answer_open = () => '<details class="answer"><summary>参考解答</summary><p>';
  md.renderer.rules.answer_close = () => '</p></details>\n';
  let title;
  let hasEvidence = false;
  md.renderer.rules.evidence = () => {
    const record = JSON.stringify(evidence(path.basename(directory))).replace(/</g, '\\u003c');
    return '<section class="evidence-lab" aria-label="用原始记录练习" hidden><script type="application/json">' + record + '</script></section>\n';
  };
  for (const [i, token] of tokens.entries()) {
    // Markdown readers use these explicit fragments; the HTML heading already owns the ID.
    if (token.type === 'inline' && /^<a id="section-\d+"><\/a>$/.test(token.content)) {
      tokens[i - 1].hidden = true;
      tokens[i + 1].hidden = true;
      token.children = [];
    }
    if (token.type === 'inline' && token.content === '<!-- reading-experiment -->') {
      tokens[i - 1].hidden = true;
      tokens[i + 1].hidden = true;
      token.type = 'evidence';
      hasEvidence = true;
    }
    if (token.type === 'inline' && token.content.startsWith('**参考解答**　')) {
      tokens[i - 1].type = 'answer_open';
      tokens[i + 1].type = 'answer_close';
      token.children = md.parseInline(token.content.slice('**参考解答**　'.length), {})[0].children;
    }
    if (token.type === 'table_open' && path.basename(directory) === 'tryout' &&
        tokens[i + 4]?.content === '题目') token.attrSet('class', 'tryout-notes');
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
      if (path.basename(directory) === 'tryout' && label === '核对自己的依据') token.attrSet('class', 'tryout-key');
      headings.push({id, label});
    }
  }
  for (const token of tokens.flatMap(token => token.children || [])) {
    if (token.type !== 'link_open') continue;
    const href = token.attrGet('href');
    if (/^(https?:|#)/.test(href)) continue;
    const target = path.resolve(directory, href.split('#')[0]);
    if (!fs.existsSync(target)) throw Error('Missing file: ' + target);
    const repoPath = path.relative(root, target).split(path.sep).join('/');
    if (repoPath.startsWith('book/') && path.basename(target) === 'README.md') {
      token.attrSet('href', href.replace(/README\.md(?=#|$)/, 'index.html'));
    } else if (/^coursework\/assignments\/[^/]+\/README\.md$/.test(repoPath)) {
      token.attrSet('href', publicFiles + repoPath);
    } else if (repoPath.startsWith('book/chapter-01/workshop/')) {
      token.attrSet('data-print-path', repoPath);
    } else if (repoPath.startsWith('doc/zh-doc/slides/')) {
      token.attrSet('data-print-url', publicFiles + repoPath + (href.includes('#') ? href.slice(href.indexOf('#')) : ''));
    } else if (repoPath.startsWith('coursework/assignments/') && /\/(results|latency-exercise)\//.test(repoPath)) {
      token.attrSet('data-print-url', publicFiles + repoPath + (href.includes('#') ? href.slice(href.indexOf('#')) : ''));
    } else {
      token.attrSet('href', publicFiles + repoPath + (href.includes('#') ? href.slice(href.indexOf('#')) : ''));
    }
  }
  const chapter = chapterDirs.includes(path.basename(directory));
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
<header><div class="bar"><a href="${directory === __dirname ? '#main' : '../index.html'}">CS2680 · 教材目录</a>${directory === __dirname ? '<a href="print.html">整本打印 / 存为 PDF</a>' : '<button type="button" onclick="window.print()">本页打印 / 存为 PDF</button>'}</div></header>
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
${printLinks}
</script>${hasEvidence ? '<script>' + evidenceScript + '</script>' : ''}</body></html>\n`;
  fs.writeFileSync(path.join(directory, 'index.html'), html);
  return printArticle(directory, md, tokens);
}

function printArticle(directory, md, tokens) {
  const id = directory === __dirname ? 'contents' : path.basename(directory);
  for (const token of tokens) {
    if (token.attrGet('id')) token.attrSet('id', id + '-' + token.attrGet('id'));
    for (const child of token.children || []) {
      const image = child.type === 'image';
      if (!image && child.type !== 'link_open') continue;
      const attr = image ? 'src' : 'href';
      const href = child.attrGet(attr);
      if (/^(?:[a-z]+:|\/\/)/i.test(href)) continue;
      const [file, fragment] = href.split('#');
      if (!file) {
        child.attrSet(attr, '#' + id + '-' + fragment);
        continue;
      }
      const relative = path.relative(__dirname, path.resolve(directory, file)).split(path.sep).join('/');
      const page = relative.match(/^(chapter-\d+|tryout)\/index\.html$/);
      if (page || relative === 'index.html') {
        const target = page ? page[1] : 'contents';
        child.attrSet(attr, '#' + target + (fragment ? '-' + fragment : ''));
      } else {
        child.attrSet(attr, relative + (fragment ? '#' + fragment : ''));
      }
    }
  }
  // Paper readers use the exercises printed alongside each interactive activity.
  md.renderer.rules.evidence = () => '';
  md.renderer.rules.answer_open = () => '<div class="answer"><strong>参考解答</strong><p>';
  md.renderer.rules.answer_close = () => '</p></div>\n';
  return '<article id="' + id + '">' + md.renderer.render(tokens, md.options, {}) + '</article>';
}

const directories = [__dirname, ...[...chapterDirs, 'tryout'].map(name => path.join(__dirname, name))];
const articles = directories.map(render);
const volumeStyle = `
.volume main{max-width:790px;margin:auto;padding:25px 20px}
.volume article + article{margin-top:3rem}
@media print{
  .volume{font-size:11pt}
  .volume main{max-width:none;margin:0;padding:0}
  .volume article + article{margin:0}
  .volume article#chapter-01,.volume article#chapter-24,.volume article#tryout{break-before:page}
  .volume article + article > h1{margin-top:10mm;border-top:3px solid #155541;padding-top:4mm;break-after:avoid}
}`;
const wholeBook = `<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>CS2680 现代 AI 系统中文实践教程 · 全书</title><style>${css}
${volumeStyle}</style></head>
<body class="volume"><header><div class="bar"><a href="index.html">返回教材目录</a><button type="button" onclick="window.print()">整本打印 / 存为 PDF</button></div></header>
<main>${articles.join('\n')}</main><script>${printLinks}</script></body></html>\n`;
fs.writeFileSync(path.join(__dirname, 'print.html'), wholeBook);
