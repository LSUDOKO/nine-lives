# The paper and the deck

| File | What it is |
| --- | --- |
| [`nine-lives.pdf`](nine-lives.pdf) | The paper: ten pages on the design, the proofs, the faults found in virtax, the limits and prior work |
| [`nine-lives-deck.pptx`](nine-lives-deck.pptx) | The deck: 17 slides, with notes for the speaker. [`nine-lives-deck.pdf`](nine-lives-deck.pdf) is the same as a PDF |
| [`fig/`](fig) | The paper's eight figures as SVG |
| [`paper.tex`](paper.tex), [`build.py`](build.py), [`deck.js`](deck.js) | Their sources |

Every number in both is from the [README](../../README.md) and the committed runs. The charts are drawn from the data in
[`evidence/`](../../evidence): the standstill and wait of each of the 4,000 deaths, the stages of 1,000 takeovers, the deaths at the 26
places, and the cost over the nine runs of the released patches.

## To build them again

```sh
python3 docs/paper/build.py     # The figures and nine-lives.pdf. Needs rsvg-convert, tectonic, Pillow, and the fonts Outfit and JetBrains Mono.
npm install pptxgenjs
PPTX_SKILL=<folder of Anthropic's pptx skill> node docs/paper/deck.js
```

The deck's PDF is made from the `.pptx` by LibreOffice, which draws it with other fonts than PowerPoint does.
