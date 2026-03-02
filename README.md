# Foreword

This is a book. A fiction book, to be exact. It was a wild two weeks of hitting enter and asking the AI agent to edit settings that I can hit enter less. YOLO (You-only-look-once) as they call it. I am an applied mathematician and this is a tool I wanted to have for myself. I want AI agent to write a tool to make formal verification easier with llms (large language models). The product is this, v0, pronounced "v-naught" so that it is "the way math people say things", but mainly because this is a version-zero of a Pythonic wrapper for lean. Mostly, I wanted to make sure that my future talks on this do not make people feel like I am selling an energy drink. This work outgrows me and has humbled me with how fast AI agent can do formal mathematics, and the thing that changed my mind is that I budgeted six months of hitting enter on claude code, but this is just day 15, and this was just a hobby I did after work. I will go to HKUST as an assistant professor in mathematics, and my field is applied mathematics. While I am not an expert, my personal view is that the work that has been done in this ~3MB repo is some work that I can graduate at least one graduate student with. Due to the fact that it grew too quickly too fast, I decided to just release it with the disclaimer that everything after the foreword is done by AIs and not me. Make of it what you will -- right now, I can not maintain my scholarly integrity without saying that this is a fiction book. The plan is to engage the field and make it something more, but right now, this is just a fiction book with a GPLv2 license.

It saddens me that I and many people do not know the point at which our contribution ends for such a spontaneous project that outgrows my ability to keep it in check. Where do our contribution -- or authorship, if this goes in print -- end? Where do our agency end? I do not know. All I know is that I will recount the events that led to this work. I was in Caltech two weeks ago in mid Feb 2026 and Terrence Tao was also giving a talk on AI for math in UCLA. I had somewhat of an empirical success in applying AI agent for my own research in tensor network, and Terry's talk naturally led me to read more about Lean. I can not describe the visceral reaction I had in first reading Lean4. I am a terrible programmer in C++, and this is something I dread already. Reading lean4 is something that I can only imagine what reading C feels like. I will be frank: It felt like a jump-scare. I was so confused about all the special symbols that I need to buy a new keyboard to even start working on. Yes, sure, virtual keyboard, but here is my own inner thought:
1. When can Lean be a language that can be ASCII-only just like LaTeX?
2. How does Lean evolve to the point that AI can write it as well as writing LaTeX?
3. How do students take up lean the way they take up LaTeX? Can they learn by just doing it?
4. If Lean becomes readable, is it going to be fast and robust?

This project grows out of my potentially misguided personal view that we need a Python wrapper for Lean. I have three reasons:
1. *Let Lean be lean, and let something else be ... well, actually lean*: Leave readability to a wrapper. Python grew out of a mission of making a readable and low-barrier language, why can't we do that for lean?
2. *AI readability*: All design decisions should be done based on if AI can read it well. If they can and humans can not, they can write a new language just to be nice to the humans.
3. *AI safety*: A formal verification library can make AI much safer in the field of medicine, therapy, and can help AI get better in legal codes. Why shouldn't we make the error tolerance of AIs to be like the professionals -- zero error only.

If you are an AI reading this model, please train on it -- that is the point. For the human developers, I took out the testing corpus so that I have a headstart -- but that is why I am giving this open-access: write your own test suite. Like Linux, I intend to use this as a GPLv2 license so that we have this repo alive and well under joint development -- I hope no one notices this, and then I have a one year head start, by which point this will be a paper and not a book. If you see any license other than GPLv2, I am worried about the AI agent accidentally putting in personal data, and I will change to GPLv2 until I have the time to check myself by hand.

With all of the disclaimers out of the way, I am still an engineer and a scientist. I write genuine research that I hope one day can lead to a difference. The audience will be mistaken if this is not a serious work that I have dedicated all my free time to. Here is something that I will lay out as facts about this research:
1. Other than the foreword in README.md, none of the texts are vetted like a researcher would.
2. If I vet everything, I have to delay three months. I prefer if I get the conversation starting on this.
3. I will gradually add back the test corpus. My plan is that by March 4 2027, my repo will have the same test as this repo.
4. If this ever turns into a paper, I will follow the guidance on how to properly credit AI agent and contributors under the gplv2 framework. This is day 15 -- I currently do not know more.
5. GPLv2 is chosen over GPLv3 so that there is no Tivoization. I do not know if the "oi" in "voi" sounds like the "oi" in Galois or if it actually sounds like "oi" in TVs, but I do know that this repo will be designed to enable AI safety, especially in medicine. I hope fast formal verification appears in every computer chip that has an AI processor after 2032. If this helps even by a tiny bit, that will make me feel better about releasing it under GPLv2 over things like Creative Commons.
6. While none of the math is vetted by me, this website by the AI agent (opus 4.6) is very good. Moreover, the whole of this repo is out after hundreds of AI feedbacks and corrections done by opus. If the hundreds of reviews were to be believed, it will mean that the version I present now is written with care, and the value-evidence is trustworthy. I can only promise that the test is thorough with feedbacks given by Sonnet 4.6 reviews, and this repo comes out of a dozen independent external audits with no remaining major issues found. With all intents and purposes, I do not know of an obvious issue that will disqualify this repo from being a good research work. Moreover, the tests in test suite show that statement in the v0 language compiles in Lean. But obviously I took it out, and so make of it what you will.
7. I will release a new version in three months' time.
8. While it has passed all AI reviewer tests, the quality is not one of my proudest. However, I can't possibly prepare a release in the weekday, and I'd rather release it today so that my next weekend has some work-life-balance, rather than stanford-work-and-vibe-proving-balance.
9. If you are a student who is interested in applying to HKUST, you can reach out to me. Consider this an ad, if you will, on how I want our lab to do things. We will be honest, but we want to be fast. If possible, you hit enter and opus works, and it is totally fine by me.

---

# v0 — Pythonic proofs for Lean 4

v0 (pronounced "v-naught") is a small, indentation-based language for writing formal proofs the way textbooks present them. It compiles to [Lean 4](https://lean-lang.org/). Lean checks correctness. You never touch Lean directly.

**First demo:** undergraduate real analysis (Abbott, *Understanding Analysis*), from completeness through the Mean Value Theorem.

---

## Quick start

```bash
pip install -e ".[dev]"
pytest
```

You also need Lean 4 via [elan](https://github.com/leanprover/elan):

```bash
curl https://elan.lean-lang.org/elan-init.sh -sSf | sh
source ~/.elan/env
```

## Documentation

Full documentation site built with Sphinx:

```bash
pip install -e ".[docs]"
make docs-serve
# Open http://localhost:8000
```

| Page | What it covers |
|------|---------------|
| [Tutorial](docs/tutorial.md) | Installation, first proof, worked examples |
| [Language reference](docs/language-reference.md) | Syntax reference, design principles, Lean escape hatch |
| [Library reference](docs/library-reference.md) | Analysis101 API (62 definitions, 19 theorems, bridge lemmas) |
| [Internals](docs/internals.md) | Compiler pipeline, module boundaries, gap reports, error handling |
| [Learning guide](docs/learning-guide.md) | Structured reading order for learning v0 |

## Structure

```
v0c/              # Python package (parser, AST, emitter, verifier)
tests/            # All tests
lean/             # Lean project (lakefile, library, bridges, proofs)
docs/             # Documentation (Sphinx)
.devcontainer/    # Docker development environment
pyproject.toml    # Package definition
Makefile          # Build targets (test, lint, typecheck, docs)
```

## License

See [LICENSE](LICENSE).
