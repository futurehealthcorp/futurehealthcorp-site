---
title: Why we start with the signal
date: 2026-12-17
summary: Better models cannot recover information the hardware never measured. That is why every product we build starts with the sensor and the room it works in.
products: [carefusion-ai, smart-bed, outdoor-monitoring]
figure: signal-quality
cover: ../../assets/journal/cover-signal.jpg
coverAlt: "A consultation room in early morning light, the door half open"
---

When people talk about AI in healthcare, the conversation usually starts with the model: how large it is, what it was trained on, how well it scores. We start somewhere less glamorous. Before we decide what a product should understand, we ask what it can reliably measure, in the place where it will actually be used.

## The room decides

An exam room is not a recording studio. There is a door that opens and closes, a computer fan, a paper sheet on the couch that rustles when the patient moves, and two people who sometimes talk over each other. A ward at night has its own sounds and its own rhythms. A mountain ridge has wind, cold and a battery that has been running since dawn.

A sensor that works well on a lab bench can fail quietly in each of these places. Quietly is the problem. A model will usually still produce an answer from a poor signal, and the answer will look as confident as one produced from a good signal. The person reading it has no way to tell the difference.

So the first design question for every product is the setting. For CareFusion AI that meant a multi-microphone array designed for exam-room acoustics, so that the clinician's voice and the patient's voice can be told apart. For the Smart Bed it meant putting sensing in the bed frame and mattress platform, so that nothing has to be worn or remembered. For the outdoor devices it meant treating battery life and durability as constraints from the first sketch.

## Fewer signals, measured well

It is tempting to measure everything a device can measure. Every extra channel looks like extra insight. In practice, each one adds cost, battery drain and another way for the system to be wrong.

We would rather capture fewer signals well than many signals badly. That means choosing, for each setting, the handful of measurements that actually change what someone does next, and investing in getting those right: placement, calibration, noise handling and honest reporting of when a reading is weak.

## A signal should know how good it is

One design goal runs across all our products: every reading should carry a measure of its own quality. If the microphones could not separate two voices in a stretch of conversation, the draft note should say so. If the bed could not get a clear reading because someone was sitting on the edge, the trend should show a gap, not a guess.

This sounds like a small technical detail. It changes how people can use the output. A clinician who knows which parts of a draft are less certain knows where to look. A nurse who knows a gap is a gap does not have to wonder whether the system missed something.

## Measured, not assumed

Starting with the signal also shapes how we talk about our products. Accuracy is something to be measured, not claimed. Our aim is to compare readings against reference devices, to be open about where they fall short, and to describe each product by the stage it has actually reached. Today that stage is development, and our product pages say so.

None of this makes the models less important. It makes them more useful. A good model on a clean signal can do remarkable work. A good model on a noisy signal produces confident noise, and in health, confident noise is worse than no answer at all.

That is why the first layer of everything we build is the sensor and the room it sits in. The rest of the system is only as good as what it starts with.
