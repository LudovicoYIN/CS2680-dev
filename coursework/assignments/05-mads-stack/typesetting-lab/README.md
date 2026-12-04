# 七条 LaTeX 溢出警告，要改几个词？

原题只允许用指定的同义词替换正文中的词。页边距、字号、断词规则和词表都要保持原样。原文可以成功编译，但日志里有七条 `Overfull \hbox`，其中最严重的一行超出版心 **54.68654 pt**。编译器退出码为 0 只能说明 PDF 已生成，还需要检查排版警告。

![两份实际 PDF 第 3 页同一位置，虚线标出右侧版心；原稿首行越线，修订后四行都收在边界处。](line-breaks.png)

这是两次实际编译的 PDF 第 3 页。红色虚线是宽度 2.5 英寸的版心右缘。观察原稿第一行末尾的破折号，再看修订后 “creative” 在哪一行断开。

## 从最长的溢出开始

第 7 行是正文的一个完整段落，里面有三条溢出。先看[实跑的替换表](results.json)，猜一猜哪次替换会让段落重新断行。把 `quality` 改为更长的 `characteristic` 也出现在通过的方案中。一个词变长之后，后面各行的断点也会移动，不能只靠字符数预测整段结果。

[参考程序](fit_text.py)在临时目录用同一份 `main.tex` 编译每个候选。它从日志定位超出最多的段落，按词表生成合法替换，优先减少警告条数，其次减少溢出宽度总和。逐词尝试没有改善时，再用固定随机种子尝试小组合。最终编译通过才写回 `input.tex`。这次搜索用了 **82 次编译**，在原文中替换了 **7 个词**，警告从 **7** 条变为 **0**。搜索找到了一组有效替换，最少替换数尚未验证。

## 自己编译并检查

原版任务镜像提供 `pdflatex` 和输入文件。实验机通过只读挂载补充 Linux 版可移植 Python。将下面三个路径改成自己环境中的路径，`WHEELS` 放该 Python 可用的 pytest 8.4.1 及依赖。若本机已有 Python 及相同 TeX 环境，也可把三份原始文件复制到练习目录，直接运行 `python3 fit_text.py --directory 练习目录`。

```bash
export TASK_DIR=/path/to/tasks/overfull-hbox
export PORTABLE_PYTHON=/path/to/portable_python
export WHEELS=/path/to/pytest-wheels
docker run --rm --network none \
  -v "$PWD:/lesson:ro" -v "$TASK_DIR/tests:/tests:ro" \
  -v "$PORTABLE_PYTHON:/python:ro" -v "$WHEELS:/wheels:ro" \
  --entrypoint sh alexgshaw/overfull-hbox:20251031 -ec '
    cd /app
    sha256sum main.tex synonyms.txt > /tmp/inputs
    /python/bin/python3 /lesson/fit_text.py
    pdflatex -interaction=nonstopmode -halt-on-error -no-shell-escape main.tex >/tmp/compile.log
    if grep -F "Overfull \hbox" main.log; then exit 1; fi
    sha256sum -c /tmp/inputs
    /python/bin/python3 -m pip install --target /tmp/test-env --no-index --find-links=/wheels pytest==8.4.1
    PYTHONPATH=/tmp/test-env /python/bin/python3 -m pytest -q -p no:cacheprovider /tests/test_outputs.py
  '
```

3090 主机的原版镜像里，主文件与词表的校验值均保持一致，独立编译成功，原始测试通过 **4/4**。复核时可以从替换表中撤销一项，重新编译，比较是哪一段的警告重新出现。
