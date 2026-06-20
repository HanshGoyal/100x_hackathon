# HYPOTHESIS.md

## Track A: The Concept Check

## Move 2: Pre-committed Hypothesis

---

## The Claim

A 100x learner who can explain a systems concept in their own words and sounds correct on the surface will still reveal meaningful derivation gaps when pushed with one sharp follow-up question, more often than not.

The tool will identify the exact sentence where their explanation shifts from genuine derivation into memorized phrasing, analogy, or incomplete abstraction, and return one follow-up question that exposes that gap.

When the gap is named precisely, most learners will refine or repair their mental model on a second attempt.

---

## Kill Numbers

| Outcome                      | Number                                                                                                                                           |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| Proves me right              | **4 out of 5** learners reveal a meaningful derivation gap under one sharp follow-up, and at least **3 out of 5** improve after the gap is named |
| Means no real problem exists | **1 out of 5 or fewer** reveal any meaningful derivation gap                                                                                     |
| Kill number                  | If **2 or fewer out of 5** reveal meaningful derivation gaps, I stop defending the idea and write: **my hypothesis was wrong**                   |

---

## Falsifiable Hypothesis

If a learner can explain a systems concept correctly in their own words, they may still fail to transfer, generalize, or operationally derive that concept under a targeted follow-up.

Naming the exact gap, instead of reteaching the whole concept, is sufficient for most learners to improve their second attempt.

This hypothesis is false if:

* **Fewer than 3 out of 5** learners reveal meaningful derivation gaps despite sounding correct initially
* OR
* Learners who are shown the exact gap do not improve or refine their mental model on a second attempt

---

## Pre-committed Observations from Move 1 (4 people tested manually)

These observations are recorded before the first line of code, as part of the honest reading of what I saw.

---

### 1. Correct does not equal deep understanding

A learner can say technically accurate things without reasoning from first principles.

Two learners can arrive at the same correct answer through different mental paths:
one may sustain under pressure, while the other breaks immediately.

Surface correctness is not the signal.

**Derivation under pressure is.**

---

### 2. Vocabulary does not equal understanding, and the inverse is also true

A learner may genuinely understand a concept but lack formal technical vocabulary.

The reverse is also true:
a learner may use technical language correctly while still holding shallow mental models.

This means keyword matching is not a valid signal.

The tool must judge reasoning structure, not terminology.

---

### 3. Understanding is often context-dependent

This emerged as the strongest pattern.

Several learners could explain concepts correctly inside familiar contexts (web apps, product systems) but failed when forced into unfamiliar contexts (hardware systems, distributed systems, authorization layers).

This suggests:

> understanding often exists locally, not universally.

This is the strongest signal the tool can detect.

---

### 4. The ICP is the confident but incomplete learner

The highest value of the tool is with learners who believe they understand a concept but have hidden structural gaps.

People who know they do not know are already asking for help.

People who think they know but do not are the actual target.

---

### 5. The hardest judgment is separating vocabulary gaps from reasoning gaps

Some learners fail because they cannot articulate.

Some fail because they cannot derive.

These can look identical on the surface.

This distinction becomes the core boundary problem in Move 3.

---

## From Move 1 Data

* **People tested:** 4

* **People who sounded correct initially but revealed meaningful derivation gaps under one sharp follow-up:** **3 out of 4**

* **People who improved or refined their understanding after the exact gap was named:** **3 out of 4**

* **People who sustained strong derivation without meaningful breakdown:** **1 out of 4**

---

## What this means

The early manual sessions support the hypothesis.

Most learners sounded correct on the surface, but deeper questioning exposed boundaries in their understanding.

The strongest recurring pattern was:

> not total ignorance, but incomplete transferability.

They understood the concept in one frame, but not across systems.

This strengthens the core claim:

> A sharp follow-up question is often enough to expose the exact point where understanding stops.

The second pattern was equally important:

> once the gap was named, most learners improved.

This means the tool is not just diagnostic.

It is corrective.

---

*This file is the first commit in the repository. No code exists yet. The timestamp of this commit is the pre-commitment anchor for the hypothesis above.*
