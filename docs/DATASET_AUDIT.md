# Formal Dataset Audit and Selection

**Milestone:** 8 — Formal Dataset Audit and Selection  
**Audit date:** 2026-12-02  
**Research group:** Mostofi Lab, UC Santa Barbara (UCSB)  
**Status:** Public documentation reviewed; dataset files have not been obtained or inspected.

## Purpose and evidence policy

This audit compares three UCSB Wi-Fi CSI datasets for an offline academic software prototype. It is based on official Mostofi Lab dataset pages and the lab's official repository index. A paper or dataset page establishes only what it explicitly documents. Details absent from those sources are marked **Unknown**; they are not inferred from plots, filenames, common CSI practice, or the project’s synthetic fixtures.

“Supports” below means the public documentation provides task-relevant measurements or labels that could make the dataset a candidate. It does not mean this project has received access, built a parser, trained a model, or demonstrated task performance.

The UCSB access request has been sent and no reply has been received. The request is not approval. No restricted dataset files were downloaded, accessed, or used for this audit. Existing synthetic recordings in this project are software fixtures only and are not real CSI.

## Candidate comparison

| Candidate | Participants / samples documented | Documented label scope | Access |
|---|---:|---|---|
| Daily Activities and Reflex | 15 participants; 37 everyday activities and 21 reflex-type motions. Total sample count: **Unknown**. | Everyday actions and reflex-type body movements. | Request by email with affiliation and intended use; materials provided upon approval. |
| Common Physical Exercises | 10 participants (8 male, 2 female); 300 data samples; 10 activities across 3 environments. | Ten named exercises. | Request by email with affiliation and intended use; materials provided upon approval. |
| Several Walks by Different Individuals (gait identification) | 18 participants; 196 samples; 7 indoor/outdoor areas. | Walking recordings by participant; exact delivered identity labels/organization: **Unknown** pending files/readme. | Request by email with affiliation and intended use; materials provided upon approval. |

Counts and task descriptions above are reported on the [official Mostofi Lab repository index](https://web.ece.ucsb.edu/mostofi-lab/code-data.html) and the individual dataset pages cited below.

## 1. WiFi CSI Dataset of Several Normal Daily Activities as well as Several Bodily Reflexes/Unintentional Movements

**Official source:** [UCSB Mostofi Lab dataset page](https://web.ece.ucsb.edu/mostofi-lab/WiFiDailyActivitiesAndReflexDataset.html)  
**Associated paper:** M. Torun and Y. Mostofi, “Wi-Flex: Reflex Detection with Commodity WiFi,” IMWUT, 2023 (linked from the dataset page).

### Verified facts

- The page reports recordings from **15 participants**, covering **37 normal everyday activities** and **21 reflex-type body motions**.
- Examples include vacuuming, walking, eating, startle responses, reactions to jump scares, and reacting to a fast-approaching ball. The page enumerates the normal-activity set.
- The collection used **a pair of laptops equipped with Intel 5300 WLAN cards (IEEE 802.11n)** as transceivers. CSI was extracted with the Intel 5300 CSI Tool.
- Data were collected in **four distinct locations**. Public page text refers to an experiment setup figure for details.
- The page says access to the dataset, sample denoising/spectrogram scripts, demographics, and readme files is requested by email with affiliation and intended use. A link is provided **upon approval**.
- The stated license is **Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)**. The page additionally says use is for academic research, and prohibits commercial purposes, financial gain, product development, or other unauthorized use; sharing is limited to parties who agree to the terms. Citation is requested.

### Unknown or not documented on the public page

- Total number of recordings/samples, per-activity counts, repetitions, and class balance.
- Native file/container format, precise schema, sampling rate, packet timing, CSI dimensions, and whether supplied values are raw or preprocessed.
- Exact participant/recording distribution among the four locations and the full room/link geometry.
- Whether labels include continuous empty-room/no-person intervals, respiration ground truth, or pose/keypoint ground truth. The public activity list is not a substitute for those annotations.

### Task suitability (based on published scope)

- **Activity recognition:** Candidate for classifying documented activities/reflexes, subject to obtaining the actual labels, counts, and split metadata.
- **Presence detection:** Not established. Documented activity recordings do not establish explicit empty-room versus occupied labels.
- **Breathing estimation:** Not established. No respiration labels, reference sensor, or breathing-specific protocol is documented on the page.
- **Pose estimation:** Not established. No pose/keypoint annotation or pose ground truth is documented.

## 2. WiFi CSI Dataset of Common Physical Exercises (“UCSB Wi-Fi exercise dataset”)

**Official source:** [UCSB Mostofi Lab dataset page](https://web.ece.ucsb.edu/mostofi-lab/WiFiGymActivityDataset.html)  
**Associated paper:** B. Korany, C. R. Karanam, H. Cai, and Y. Mostofi, “Teaching RF to Sense without RF Training Measurements,” IMWUT, 2020 (linked from the dataset page).

### Verified facts

- The page reports **300 samples** from **10 participants** (8 male, 2 female), performing **10 activities** in **three environments**.
- The ten named activities are broad jump, forward lunge, front leg raise, jumping jack, lateral lunge, lateral squat jump, push-ups, side stepping, sit-up, and stiff-leg deadlift.
- The page clarifies that activities were repeated except broad jump, which was performed once in each place.
- Collection used **three pairs of laptops**, each equipped with an **Intel 5300 WLAN card (IEEE 802.11n)**. The pairs served as three TX-RX links, and the page says they captured velocity in three spatial dimensions using the Intel CSI Tool.
- Environments were a laboratory, the back of a classroom, and a conference room, with different dimensions/clutter.
- Access to data, denoising/spectrogram scripts, demographics, and readme files is by request to the lab with affiliation and intended use; the lab says a link follows approval.
- The stated license is **CC BY-NC 4.0**. The page also specifies academic research use, no commercial use, financial gain, product development, or unauthorized use, and constrained sharing. It requests citation.

### Unknown or not documented on the public page

- Exact number of samples per participant, activity, environment, and TX-RX link; the stated 300 total does not reveal class balance.
- Native file/container format, schema, sampling rate, packet timing, CSI dimensions, and exact meaning/units of the stated velocity capture.
- Whether activity boundaries, participant IDs, environment IDs, and link IDs are included in the released files in machine-readable form.
- Whether the data contain explicit no-person examples, breathing ground truth, or pose/keypoint annotations.

### Task suitability (based on published scope)

- **Activity recognition:** Strongest documented fit among these three for a bounded exercise-classification prototype: ten named exercise classes, repeated samples, and three documented environments. Actual labels/counts and participant grouping must be confirmed from the approved readme/files.
- **Presence detection:** Not established; no explicit empty-room class/protocol is documented.
- **Breathing estimation:** Not established; no breathing protocol or reference labels are documented.
- **Pose estimation:** Not established; no pose/keypoint ground truth is documented.

## 3. WiFi CSI Dataset of Several Walks by Different Individuals (“UCSB Wi-Fi gait identification dataset”)

**Official source:** [UCSB Mostofi Lab dataset page](https://web.ece.ucsb.edu/mostofi-lab/WiFiGaitIDDataset.html)  
**Associated paper:** B. Korany, C. R. Karanam, H. Cai, and Y. Mostofi, “XModal-ID: Using WiFi for Through-Wall Person Identification from Candidate Video Footage,” MobiCom, 2019 (linked from the dataset page).

### Verified facts

- The page reports **196 samples** of walks by **18 people** in **seven indoor/outdoor areas**.
- Participant demographics listed are 15 male and 3 female, with heights from 160 cm to 186 cm.
- Collection used **a pair of laptops equipped with Intel 5300 WLAN cards (IEEE 802.11n)** as transceivers, with CSI extracted using the Intel CSI Tool.
- Four areas had line-of-sight between transceivers and walking participants; in three areas the transceivers were behind a wall.
- The described walking protocol used straight paths toward and away from the link in six areas; the seventh used a more complex lounge-like path. The page says exact distances are not specified and points to the paper for details.
- Access to the dataset and accompanying scripts/demographics/readme is by email request with affiliation and intended use; access link follows approval.
- The stated license is **CC BY-NC 4.0**, with academic-research-only and noncommercial/product-development restrictions and constrained sharing. Citation is requested.

### Unknown or not documented on the public page

- Whether “196 samples” means files, trials, or another unit; the page does not provide a per-person/per-area breakdown.
- Native file/container format, schema, sampling rate, packet timing, CSI dimensions, and exact annotation format.
- Whether the delivered records contain stable participant IDs and suitable train/test metadata; this must be confirmed from the readme and files after approval.
- Whether no-person intervals, respiration labels/reference measurements, or pose/keypoint ground truth are present.

### Task suitability (based on published scope)

- **Activity recognition:** Limited to walking behavior as documented; it does not document a broad activity vocabulary. Treating gait identity as general activity recognition would be a task mismatch.
- **Presence detection:** Not established; no explicit unoccupied baseline is documented.
- **Breathing estimation:** Not established; no respiration protocol or ground truth is documented.
- **Pose estimation:** Not established; no pose/keypoint labels are documented.
- **Gait/person identification:** The walking-by-individual design and cited paper make this a candidate for a gait/person-identification study, but exact delivered identity labels, file organization, and permitted evaluation setup must be checked in the approved documentation.

## Recommendation

For the first academic software prototype, **select the Common Physical Exercises dataset as the provisional initial dataset, conditional on written access approval and confirmation of the readme, labels, and terms**.

The public documentation gives a defined ten-class exercise vocabulary, 300 samples, 10 participants, three environments, and a specific note about broad-jump repetition. That is a reasonably bounded starting point for demonstrating file inventory, canonical conversion, validation, segmentation, and a later leakage-aware activity-recognition baseline. Its modest participant count and unknown class balance limit what can be claimed; the three environments do not by themselves guarantee environment-independent labels or a robust evaluation split.

The daily-activities/reflex dataset is a reasonable alternative if the project's priority is broader everyday behavior and the intended class list/counts are suitable after review. Its public page reports more participants but does not state a total sample count. The gait dataset is preferable only if the research question is specifically walking/gait/person identification, not general activity recognition.

This is a documentary recommendation, not approval to access or use any dataset. Before any data acquisition or adapter implementation, confirm access approval, accepted usage terms, exact license obligations, file format, labels, participant/group identifiers, sampling/timestamp details, and storage/retention conditions. If the intended project goal is not exercise activity recognition, revisit the selection against that explicit task.

## Why one dataset does not automatically support every sensing task

A dataset's signal modality alone does not establish that it can answer every sensing question. Each task needs suitable examples, labels, reference measurements, and collection conditions:

- Activity recognition needs defined activity classes and reliable temporal or recording-level labels.
- Presence detection needs both occupied and unoccupied examples, with an explicit definition of presence and suitable coverage of room/background conditions.
- Breathing-rate estimation needs sufficiently sampled respiration-related signal plus defensible rate ground truth or reference measurements. Motion/activity labels are not breathing-rate labels.
- Pose estimation needs pose/keypoint or other spatial ground truth, plus a protocol and geometry that support the intended pose target. CSI recordings alone do not provide those labels.

Consequently, the three audited pages establish activity or walking-related collection scope but do not establish public evidence for explicit presence labels, breathing-rate ground truth, or pose annotations.

## Sources consulted

All dataset-specific facts above are taken from official UCSB Mostofi Lab pages:

1. [WiFi CSI Dataset of Several Normal Daily Activities as well as Several Bodily Reflexes/Unintentional Movements](https://web.ece.ucsb.edu/mostofi-lab/WiFiDailyActivitiesAndReflexDataset.html)
2. [WiFi CSI Dataset of Common Physical Exercises](https://web.ece.ucsb.edu/mostofi-lab/WiFiGymActivityDataset.html)
3. [WiFi CSI Dataset of Several Walks by Different Individuals](https://web.ece.ucsb.edu/mostofi-lab/WiFiGaitIDDataset.html)
4. [Mostofi Lab repository index](https://web.ece.ucsb.edu/mostofi-lab/code-data.html)

The sources were reviewed on 2026-12-02. The dataset files, request-only readmes, and linked sample scripts were not accessed.

## Audit outcome and open questions

- The public pages document participant/sample counts for the exercise and gait datasets, and participant/activity counts for daily activities/reflexes.
- Hardware, selected collection geometry, access procedure, citation, and CC BY-NC 4.0/noncommercial terms are documented to varying degrees in the pages above.
- Native file format and detailed sampling/schema information remain unknown for all three candidates until the lab supplies the materials.
- The UCSB access request remains unanswered; approval is not assumed.
- No restricted data has been downloaded or used. No synthetic project fixture was counted as dataset evidence.
