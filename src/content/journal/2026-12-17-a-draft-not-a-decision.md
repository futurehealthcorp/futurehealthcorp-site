---
title: A draft, not a decision
date: 2026-12-17
summary: Documentation tools can give clinicians time back, but only if the clinician stays the author of the record. Here is how we design for that.
products: [carefusion-ai]
figure: draft-review
cover: ../../assets/journal/cover-draft.jpg
coverAlt: "A wooden desk with handwritten notes and a pen in a consultation room, an examination couch behind"
---

Clinicians spend a large part of their working day on documentation. Much of it happens after the patient has left, from memory, at the end of a long day. Tools that listen to a visit and draft the note promise to give some of that time back. We are building one, CareFusion AI, and the design question we keep coming back to is simple: who is the author of the record?

Our answer is the clinician, every time. The software drafts. The clinician decides.

## Why the line matters

A clinical note is not a transcript. It is a judgement about what mattered in a conversation: which symptom is significant, which remark was a passing worry, what the examination showed. Software can help organise that material. It cannot carry responsibility for it.

If a drafting tool blurs that line, two things go wrong. Errors slip into the record because a plausible draft looks finished. And clinicians, knowing that errors can slip in, stop trusting the tool and check everything from scratch, which takes away the time it was meant to save.

## Designing the review step

So the review step is not an afterthought in CareFusion AI. It is the centre of the workflow. A draft only becomes part of the record once a person has reviewed and approved it. Several design decisions follow from that.

**The draft looks like a draft.** It should be obvious at a glance that the note is unapproved, and which parts the clinician has already checked.

**Suggestions show their source.** When the software suggests a diagnosis or procedure code, or points to a published guideline, it shows where the suggestion came from, so the clinician can judge it rather than accept it on trust.

**Uncertainty is visible.** If a stretch of conversation was hard to hear, or the speakers could not be told apart, the draft says so instead of filling the gap with a guess.

**Editing is fast.** If correcting a draft takes longer than writing the note, the tool has failed. We design for quick edits in the clinician's own words.

## Nothing new to learn during the visit

The other half of the design is what the clinician does not have to do. Our aim is that there is no extra software to operate during the visit. The clinician talks with the patient as usual, and attention stays on the person in the room rather than on a screen.

That is also why we process audio close to the source. Our aim is to handle audio on the device wherever possible, so that raw recordings do not need to leave the room, and to keep only what the note needs.

## The measure we care about

It would be easy to measure a tool like this by how much text it produces, or how often clinicians accept its drafts unchanged. Neither is the right measure. A high acceptance rate could mean the drafts are good, or that people have stopped reading them.

The measure we care about is time: less of each visit spent on documentation, and more of it with the patient, with notes that the clinician is willing to sign. CareFusion AI is in development, and that is the standard we are building it to.
