# In bash, `vx` completes nothing after a `:` or a `=`: `--label env=`, `--block data=` and `--to MACHINE:` get no answer, and Tab after `--to MACHINE:` types `--`

**virtax 0.1.29**, and `main` at 3fc9a517, where I ran the tests. The lines are of `main`. 0.1.24 to 0.1.28 have the same code, by reading.

### What happens

With `source <(vx completion bash)`, as the help says, Tab completes a word such as a disk's id. It does not complete the second part of a word that has a `:` or a `=` in it. This is an interactive bash 5.2, with Tab pressed at the end of each line, against the fake API of your own completion tests:

| typed, then Tab | what stands there after | what should |
|---|---|---|
| `vx disk get d-9` | `d-91bc` | `d-91bc` |
| `vx disk list --label env=p` | `env=p` | `env=prod` |
| `vx disk list --label=env=p` | `env=p` | `env=prod` |
| `vx machine create --block data=d-7` | `data=d-7` | `data=d-7f3a` |
| `vx port route p-1 --to m-5e21:eth1` | `m-5e21:eth1` | `m-5e21:eth1:` |
| `vx port route p-1 --to m-5e21:` | `m-5e21:--` | `m-5e21:eth` |

In the last one bash is given only flags, and types what they have in common, `--`, into the word.

I expected the right column: `cli/src/completion.rs` has completers for each of these, and the tests ask bash for `--label env=` and expect `env=prod` and `env=test`.

### Why

bash splits a word at each character of `$COMP_WORDBREAKS`, and `:` and `=` are among them. `env=p` reaches the script as three words, `env`, `=` and `p`. bash also puts the answer in place of what follows the last break alone, so an answer of `env=prod` would make `env=env=prod`.

clap's script for bash passes the pieces on as they are, and `vx` uses that script unchanged (`cli/src/completion.rs`, lines 24 and 226). For zsh and PowerShell you have mended clap's script; for bash not.

Your test `names_tags_and_labels_complete_to_those_in_use` does not see it, as it runs `vx` with `env=` as one word, which bash never does.

### What I ran, and what not

A test that runs a real bash at a terminal of its own, with `script` of util-linux. It reads the script `vx completion bash` prints, types each line and a Tab, and runs the line with a function in `vx`'s place that says what it was given.

I ran bash 5.2.21 on Linux only. I did not run bash 4 or the bash 3.2 of macOS, nor zsh or fish at a terminal.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/37be525d17255b6c327e36741eebedbf0cdd55e4/evidence/found/bash-words-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/37be525d17255b6c327e36741eebedbf0cdd55e4/evidence/found/bash-words-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/37be525d17255b6c327e36741eebedbf0cdd55e4/docs/media/found/found-bash-words.png" width="100%" alt="on main Tab completes d-91bc but nothing after env=, data= or m-5e21:, and types -- after m-5e21:; with the mend the test passes">

With the mend, all 295 tests of `virtax-cli` pass.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/37be525d17255b6c327e36741eebedbf0cdd55e4/upstream/0052-vx-completes-the-parts-of-a-word-in-bash.patch), as `git am` takes it. It changes clap's bash script the way you change its zsh script: the pieces with no blank between them are joined to one word before `vx` is asked, and what stands on the line already is taken off each answer.

What it leaves: bash 3.2 keeps clap's own way, as the joining is in the part of the script for bash 4 and later. When several answers are listed, they are shown without the part typed before the `:` or `=`.
