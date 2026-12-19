---
name: CareFusion AI
tagline: An exam-room assistant that captures the conversation and drafts the clinical note.
stage: in-development
order: 1
audience: Clinics and outpatient practices
image: ../../assets/products/carefusion-device.jpg
imageAlt: A portrait display on a desk stand in an exam room, showing a speech waveform
imageNote: design-render
scenes:
  - image: ../../assets/scenes/carefusion-room.jpg
    alt: "A quiet consultation room with two chairs facing each other across a small desk"
    caption: "Designed for an ordinary exam room, with nothing new to operate during the visit."
  - image: ../../assets/scenes/carefusion-talk.jpg
    alt: "A doctor seen from behind, listening to a patient across a desk"
    caption: "Attention stays on the person in the room, not on a screen."
---

## The problem

Clinicians can spend much of a visit typing. Notes get written late, from memory, and the patient gets less attention than they should.

## What we're building

CareFusion AI is a hardware and software system for the exam room: one device per room, paired with a cloud service. A multi-microphone array, designed for the acoustics of a real exam room, follows the conversation, and the software drafts a structured clinical note for the clinician to review.

It is designed so that the clinician stays in charge: a draft only becomes part of the record once a person has reviewed and approved it. We plan to offer it per exam room, with the software provided as a subscription service.

## How it is designed to work

1. **Listen.** The device in the room captures the visit and separates the clinician's voice from the patient's.
2. **Structure.** The software picks out what the note needs, such as symptoms, history, medications and examination findings, and arranges them in a standard note format.
3. **Suggest.** It proposes diagnosis and procedure codes, and can point to published guidelines and literature, each shown with its source.
4. **Review.** The clinician edits and approves the draft. Only then is it sent to the practice's record system.

## Design goals

- **Tell voices apart.** A multi-microphone array is designed to separate the clinician from the patient, so the draft note attributes what was said to the right person.
- **Draft, never decide.** Notes and codes are suggestions for the clinician to review and edit. Nothing enters the record without their approval.
- **Nothing new to learn.** The clinician talks with the patient as usual. Our aim is that there is no extra software to operate during the visit.
- **Process close to the source.** Our aim is to handle audio on the device wherever possible, so raw recordings do not need to leave the room, and to keep only what the note needs.
- **Fit existing systems.** Connecting to electronic health records is a design goal, so that an approved note can land where clinicians already work.
- **Give time back.** The measure we care about is time: less of each visit spent on documentation, and more of it with the patient.

## Design

![Line drawing of CareFusion AI: a portrait display on a desk stand, with microphone grilles along the top edge and a status bar reading AI Listening](../../assets/products/carefusion-drawing.jpg)

*Design drawing. Details will change as development continues.*

## Where we are

CareFusion AI is in development. We are refining the capture hardware and the note-drafting workflow, and we are open to conversations with practices interested in early evaluation.
