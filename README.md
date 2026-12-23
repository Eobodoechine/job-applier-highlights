# Job applier: engineering highlights

I built a tool that finds jobs, grades how well they fit, tailors a resume, fills in the application, and checks that it was
really received. The full project is private because it holds my personal data. This repository is a small part of it that
anyone can read and run.

**The idea: AI handles judgment. Code handles anything that repeats, and code checks the result.**

```
Find          Grade         Gate             Tailor         Fill and check       Confirm
code     ->   AI      ->    code       ->    AI       ->    code           ->    code
postings      fit           can I apply?     resume         read every value     page, then inbox
                                                            back
```

## Problems worth reading about

| What went wrong | What fixed it | Code |
|---|---|---|
| 9 of 12 queued applications had another company's resume attached. Nothing raised an error. | Every file carries the job's address. No proof, no send. | [`jobident.py`](applier/jobident.py), [`urlkey.py`](applier/urlkey.py) |
| Sites hide a "Thank you" message inside the form page, so failed attempts looked successful. | Only confirmation text a person could see counts. | [`confirm_page.py`](applier/confirm_page.py) |
| Six workers called the AI at once and 45 of 110 calls were refused. | A limit that holds across processes and frees itself after a crash. | [`inflight.py`](applier/inflight.py) |
| Several workers update one state file, and a plain read-then-write loses counts. | Each worker saves only its own difference, under a lock. | [`shared_state.py`](applier/shared_state.py) |
| A made-up answer goes out with my name on it. | Every value is read back, and a required question with no answer on file stops the attempt. | [`form_filler.py`](applier/form_filler.py) |

## Run it

```bash
pip install -r requirements.txt
python -m playwright install chromium
python -m pytest -q
python demo/run_demo.py          # add --show to watch it
```

Needs macOS or Linux. The demo runs against a made-up employer on your own machine: one normal form and three that try to fool
the tool. It contacts no real company and calls no AI.

## What is original and what was simplified

- `urlkey.py` and the page-reading rules in `confirm_page.py` come from the private project with light cleanup.
- `jobident.py` is the same check, but stricter here: a file with no proof is refused.
- `inflight.py` and `shared_state.py` are the core of larger modules, made general.
- `form_filler.py`, the practice site and most of the tests were written for this repository. The private form code handles many
  more site layouts and is much longer.
- The problem numbers come from my own run logs.

I set the rules and design and built this by directing AI coding agents, mainly Claude. I check their work with tests, planted
faults and run logs.

## Other work

- [Email issue tracker](https://github.com/Eobodoechine/email-issue-tracker-kit): turns a mailbox into tracked issues on Microsoft Power Platform, with a log of what broke in live testing
- [Software engineering portfolio](https://github.com/Eobodoechine/software-engineering-portfolio): PropertyVision, TaxAhead and PasturePact
- [Loop Engineering](https://github.com/Eobodoechine/loop-engineering): AI coding agents checked by an independent verifier
- [Baton](https://github.com/Eobodoechine/baton): hands unfinished AI coding work from one session to the next
- [Voice Gate](https://github.com/Eobodoechine/voice-gate): checks a draft against writing rules

Nnamdi Obodoechine
