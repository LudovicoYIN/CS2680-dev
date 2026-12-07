// Select small, inspectable slices of the archived experiments for the offline reader.
const fs = require('node:fs');
const path = require('node:path');
const assignments = path.join(__dirname, '../../coursework/assignments');

function data(file) {
  return fs.readFileSync(path.join(assignments, file), 'utf8');
}

function traceRows(turn) {
  const lines = data('01-mads-lens/results/nested-live-turn' + turn + '.jsonl').trim().split('\n');
  return lines.map((line, index) => {
    const event = JSON.parse(line);
    const block = event.message?.content[0];
    let summary = event.result || '';
    if (block?.type === 'tool_use') summary = block.name + ' · ' + (block.input.file_path || block.input.description);
    if (block?.type === 'text') summary = block.text;
    if (block?.type === 'tool_result') {
      summary = typeof block.content === 'string' ? block.content.split('\n')[0].replace(/^(\d+)\t/, '$1 │ ') : block.content.map(part => part.text).join(' ');
      if (Array.isArray(block.content)) {
        const reportLine = summary.split('\n').find(line => line.trim().startsWith('Batch identifier:'));
        if (reportLine) summary = reportLine.trim();
      }
    }
    const excerpt = summary.replace(/\s+/g, ' ').trim();
    return {line: index + 1, kind: block?.type || event.type, id: block?.id || block?.tool_use_id || '',
      summary: excerpt.length > 75 ? excerpt.slice(0, 74) + '…' : excerpt};
  });
}

function evidence(chapter) {
  if (chapter === 'chapter-01') return {kind: 'trace', turns: [traceRows(1), traceRows(2)]};
  if (chapter === 'chapter-12') {
    const source = JSON.parse(data('04-mads-serve/results/sglang-native-3090.json'));
    return {kind: 'time', model: source.advertised_model, rows: source.requests.map(row => ({
      prompt: row.prompt, first: row.first_visible_seconds, end: row.elapsed_seconds
    }))};
  }
  if (chapter === 'chapter-21') {
    const source = JSON.parse(data('04-mads-serve/results/engine-profiles-3090.json'));
    // The later baseline repetition is a separate control, outside the paired comparison.
    const paired = ['baseline', 'parallel2'].map(name => source.study.conditions.find(c => c.profile === name));
    const rows = paired
      .flatMap(c => c.measurements.map(m => ({profile:c.profile, clients:m.workers,
        tokens:m.completion_tokens, wall:m.wall_s, passed:m.correct, count:m.n})));
    return {kind: 'batch', rows};
  }
  throw Error('No reading experiment for ' + chapter);
}

module.exports = evidence;
