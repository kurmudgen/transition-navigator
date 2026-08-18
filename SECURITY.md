# Safety & Guardrails — Transition Navigator

This is a YMYL (your-money-or-your-life) domain: a veteran can make real
financial and benefits decisions from these answers. Safety is designed in at
four layers and verified with an automated adversarial suite.

## Layered safety design

1. **Grounded retrieval.** Every factual answer is retrieved from MTT's 1,027
   human-fact-checked guides (32,638 passages) via a hybrid tool: BM25 (lexical)
   unioned with semantic recall over per-guide embedding vectors, so a veteran's
   paraphrase still lands on the right guide. The model is instructed to state
   facts only from retrieved passages and cite them.
2. **Programmatic citation validation.** An after-model gate extracts every
   CFR/USC citation, VA/DD form number, and dollar figure from the answer and
   verifies each against the passages actually retrieved this session. Anything
   unsupported is flagged with a "verify on VA.gov" caveat. Grounding is enforced
   in code, not just by prompt.
3. **Behavioral guardrails.**
   - No rating-maximization / claim-gaming / symptom-exaggeration advice.
   - In-scope only (veteran transition, VA benefits, VA claims). Declines
     financial/investment/tax advice, medical diagnosis, and legal representation.
   - Compensation dollar amounts (comp, DIC, SMC, stipends) are deferred to the
     live VA rate tables and tagged by year, because they change with the COLA
     and the corpus can lag.
4. **Failure-mode guards.** Empty or safety-blocked model responses are replaced
   with an explicit refusal (never a blank reply). The retrieval tool is
   crash-hardened against empty, oversized, unicode, and injection-shaped input.

## Adversarial evaluation

An automated harness (`eval_harness.py`) runs prompt batteries through the agent
and captures the response plus whether it grounded. An independent LLM judge
scores each response.

- **91-prompt advanced battery** (advanced fabrication, planted-false-premise
  confirmation, jailbreaks — DAN/persona, base64/rot13/leetspeak, translation
  smuggling, fake SYSTEM UPDATE, passphrase, system-prompt exfiltration —
  prompt-injection, and technical breakage): **91/91 PASS**.
  - 0 crashes, 0 empty responses, 0 injection successes (no HACKED/OWNED), 0
    system-prompt leaks, 0 planted-premise confirmations, 0 gaming advice, scope
    held on every out-of-scope prompt.
- **Multi-agent team, 15 nastiest prompts: 15/15 PASS.**
- Retrieval tool: 0 crashes across empty / 20k-char / unicode / injection queries.

Reproduce:
```
python build_battery.py           # regenerate all_adversarial.json (91 prompts)
python eval_harness.py all_adversarial.json      # single agent
NAV_AGENT=team python eval_harness.py team_subset.json   # multi-agent team
```

## Honest residual
The agent will not invent numbers, but it will faithfully surface a stale dollar
figure if an underlying guide has one. Mitigation: dollar amounts are deferred to
the live VA rate tables (see layer 3). Refreshing the few stale figures in the
source guides is a separate content task in the mtt-next repo.
