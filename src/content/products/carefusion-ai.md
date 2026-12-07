---
name: CareFusion AI
tagline: An exam-room assistant that captures the conversation and drafts the clinical note.
stage: in-development
order: 1
audience: Clinics and outpatient practices
image: ../../assets/products/carefusion-device.jpg
imageAlt: A portrait display on a desk stand in an exam room, showing a speech waveform
imageNote: design-render
---

## The problem

Clinicians can spend much of a visit typing. Notes get written late, from memory, and the patient gets less attention than they should.

## What we're building

CareFusion AI pairs a multi-microphone array, designed for the acoustics of a real exam room, with software that follows the conversation and drafts a structured clinical note for the clinician to review.

It is designed so that the clinician stays in charge: a draft only becomes part of the record once a person has reviewed and approved it.

## Design goals

- **Tell voices apart.** A multi-microphone array is designed to separate the clinician from the patient, so the draft note attributes what was said to the right person.
- **Draft, never decide.** The software aims to produce a structured note for the clinician to review and edit. Nothing enters the record without their approval.
- **Process close to the source.** Our aim is to handle audio on the device wherever possible, and to keep only what the note needs.
- **Fit existing systems.** Connecting to electronic health records is a design goal, so that an approved note can land where clinicians already work.

## Design

![Line drawing of CareFusion AI: a portrait display on a desk stand, with microphone grilles along the top edge and a status bar reading AI Listening](../../assets/products/carefusion-drawing.jpg)

*Design drawing. Details will change as development continues.*

## Where we are

CareFusion AI is in development. We are refining the capture hardware and the note-drafting workflow, and we are open to conversations with practices interested in early evaluation.
