<p align="center"><img src="assets/logo.svg" alt="todo-debt" width="720"></p>

**Your TODOs have aged.**

Every codebase has that one comment: `TODO: fix this later`, written by someone who has since changed jobs, cities and possibly names. todo-debt scans your repo for `TODO`, `FIXME`, `HACK` and `XXX` markers, uses `git blame` to find who wrote each one and when, then charges interest: 2% a month, compounding, because the bank of technical debt is not kind.

![Example card](examples/todo-debt-card.svg)

## Run it

```bash
git clone https://github.com/muditgauniyaal/todo-debt
cd todo-debt
python3 todo_debt.py /path/to/repo
python3 todo_debt.py --demo   # fictional debt, no repo needed
```

Or install it:

```bash
pipx install git+https://github.com/muditgauniyaal/todo-debt
todo-debt .
```

Python 3.10+, zero dependencies. It respects your tracked files via `git ls-files`, skips `node_modules`, `vendor`, build output, binaries and lockfiles, and works on a plain folder too (ages just default to today, since there is no blame to assign).

```text
  💸 TODO-DEBT  -  5 markers, $211.17 owed

  Verdict: You have fossils. Archaeologists have been notified.

  Biggest debts:
    $   73.37  XXX   src/db.py:19  (4.5 years old, Sam)
               nobody knows why this works, do not touch
    $   73.10  FIXME src/checkout.py:142  (3.8 years old, Alex)
               race condition when two people pay at once

  Oldest: src/db.py:19, 4.5 years old. It has a family now.

  Leaderboard of shame:
    Alex                     $  107.69  (2 markers)
    Sam                      $   93.40  (2 markers)
```

Demo names and debts are fictional. Principal: TODO $10, HACK $20, XXX $25, FIXME $30. Age buckets: fresh, stale, ancient, fossil. `--markdown` for a PR comment, `--json` for machines, `--card` for a shareable SVG, `--top N` for more shame.

## Privacy

Local only. There is no server, no account, no telemetry and no network call in this tool. Nothing you run it on is uploaded, stored, logged or seen by anyone but you. The only file it ever writes is a card you explicitly ask for with `--card`.

## Tests

```bash
python3 -m unittest discover -s tests
```

## Disclaimer

Provided "as is", without warranty of any kind. This is a small open-source tool for information and entertainment; the money is fake and the interest rate is a joke, not financial advice. The author is not responsible for anything that follows from using it: not for decisions you make, conclusions you draw, blame you assign, data you lose, or outcomes of any kind. You use it entirely at your own risk. Blame the comment, be kind to the human who wrote it, they were probably on a deadline.

## Support

If this was useful or made you laugh, there is a tip jar at [ko-fi.com/muditgauniyaal](https://ko-fi.com/muditgauniyaal).

MIT. Roast responsibly.
