# AI Engineering Book Lab — Product Requirements Document

> Delivery status (2026-07-17): this PRD records the product target as well as the submission scope. The shipped submission satisfies the deterministic six-lab learner loop, synthetic instructor aggregate view, portfolio signing, and optional evidence-grounded feedback. It does **not** yet implement the target's React/TypeScript/Monaco client, PostgreSQL persistence, Cloud Tasks/private job topology, learner identity/cohorts/assignments, author import/publish flow, configurable skill graph, or ten-developer pilot. Those requirements are future gates and must not be presented as current product behavior.

## 1. Product summary

AI Engineering Book Lab is an educational coding environment that converts AI-engineering concepts into runnable, adaptive project laboratories. A learner selects a topic and skill level, receives a scoped engineering task and starter repository, implements the solution, and obtains evidence-based feedback from tests and policy checks. Codex is used to construct and evolve the runnable labs, while optional GPT-5.6 feedback adapts instruction and explains validated results when Platform access is configured.

The hackathon submission targets the Education category. The submission provides six complete labs covering structured outputs and function calling, RAG, evaluation, tool-using agents, secure agents, and production reliability. Every lab uses the same predict–build–test–explain–transfer learning loop, isolated execution, evidence-based mastery, and adaptive GPT-5.6 feedback.

## 1.1 Track fit and one-sentence value proposition

AI Engineering Book Lab fits the Education objective because it helps developers learn through structured practice, helps instructors author reproducible projects, and gives educational organizations a transparent assessment format. Its value proposition is: **replace answer delivery with an evidence-driven loop in which learners predict, build, test, explain, and retry**. The submission shall emphasize learning behavior and demonstrated outcomes rather than present the product as another code generator.

## 2. Problem

AI-engineering tutorials often demonstrate a successful code path without measuring whether a learner can build, debug, test, and secure the system. Generic coding assistants may provide answers without preserving a learning objective or verifying that the resulting application behaves correctly. Learners need short, reproducible projects with observable outcomes and feedback tied to their own code.

## 3. Target users

The primary user is a software developer learning applied AI engineering. Secondary users include instructors, technical authors, boot camps, universities, and engineering managers assessing practical skills.

## 4. Goals and non-goals

The release shall let a learner choose a lab, open a starter workspace, run tests, submit an implementation for evaluation, receive an adaptive explanation, and retry. It shall distinguish correctness, reliability, security, and code quality. It shall demonstrate that feedback is derived from executed evidence rather than model opinion alone and shall give instructors an authoring, preview, validation, and cohort-analysis workflow.

The release will not replace a learning-management system, provide accredited assessment, execute unrestricted arbitrary workloads, cover an entire book, or autonomously grade subjective work without evidence.

## 5. Core user journey

The learner selects “Secure Tool-Using Agent” at an intermediate level. The system explains the objective and acceptance criteria, then opens a starter project containing a tool-capable agent with incomplete authorization checks. The learner edits the permitted files and runs the evaluation. Tests reveal that a protected tool can execute without approval. GPT-5.6 explains the failure in relation to the learner’s code, provides a graduated hint rather than a complete answer, and recommends the next experiment. After the learner fixes the code, the tests pass and the system generates a concise mastery report.

## 6. Functional requirements

### FR-1 Lab catalog

The application shall list six complete labs with topic, level, learning objectives, prerequisites, assessed competencies, and extension tasks. Each lab shall have passing, failing, and near-miss seeded solutions and a package contract report.

### FR-2 Adaptive lab plan

When Platform access is configured, GPT-5.6 shall adapt explanations, hints, and optional extension tasks to the learner’s stated experience while preserving the lab’s fixed acceptance tests and assessed outcomes. Deterministic mode shall provide authored level-one guidance so the keyless learning journey remains complete.

### FR-3 Runnable workspace

Each lab shall provide a versioned starter repository, permitted edit paths, sample data, dependency lock, and one command for local execution. The hosted demo may use an in-browser editor or a controlled server workspace.

### FR-4 Evidence-based evaluation

Evaluation shall run unit tests, scenario tests, and selected static or policy checks. Results shall be normalized into an evidence bundle containing command, exit status, assertions, relevant source locations, and sanitized logs.

### FR-5 GPT-5.6 feedback

When Platform access is configured, GPT-5.6 receives only public objectives and normalized evidence (not learner source/diff, scenarios, expected values, hidden checks, or reference seeds). It produces structured feedback containing achieved outcomes, unresolved outcomes, hint level, and next experiment. It cannot mark an outcome complete unless deterministic evidence supports it. The repository includes one recorded, validated feedback artifact for the secure-agent starter snapshot; it is not a claim of artifacts for every seed. The keyless judge path keeps deterministic evaluation fully functional.

### FR-6 Progressive hints

The submission provides authored conceptual, directional, and code-level hints in stages. The hosted judge profile deliberately offers a disclosed prepared packaged repair so an anonymous judge can complete the short flow; it does not represent a general learner-attempt policy.

### FR-7 Progress and mastery

The system shall record attempts, passed outcomes, hint usage, and completion. A mastery report shall distinguish functional correctness, reliability, security, and explanation quality without reducing all learning to one opaque score. The shipped no-account experience keeps draft and lab progress in a browser-local learning journal, restores a valid session-owned attempt when available, and exposes resume state in the catalog.

### FR-8 Instructor and author schema

A lab shall be defined by a human-readable manifest containing objectives, starter source, tests, allowed paths, fixtures, rubric, hints, and extension tasks. The release shall document how an author creates, validates, previews, versions, and publishes a lab.

### FR-9 Predict–build–explain–transfer loop

Every release lab shall ask the learner to make an initial prediction, implement or repair code, inspect executed evidence, explain the observed behavior, and answer one transfer question using a changed scenario. Passing code tests demonstrates implementation correctness; completion of the explanation and transfer check records separate learning evidence and does not silently alter the code score.

### FR-10 Skill graph and adaptive pathway

The platform shall map lab objectives to a versioned skill graph. Mastery evidence, failed checks, hint use, and transfer responses shall recommend the next lab or a targeted remediation exercise. Recommendations shall expose their evidence and allow the learner to choose another path. The shipped submission implements a fixed six-lab progression and evidence-reasoned retry/next-lab recommendations; a configurable skill graph remains a future gate.

### FR-11 Instructor authoring and cohort view

An instructor shall be able to create or import a lab package, run validation, preview the learner experience, publish a version, and inspect aggregated outcome, attempt, hint, and transfer metrics for a cohort. The dashboard shall avoid displaying raw learner code unless the instructor opens an individual attempt.

### FR-12 Portfolio evidence

Learners shall be able to export a completion artifact containing lab version, demonstrated outcomes, test evidence, transfer result, and project repository link. The artifact shall not claim accreditation or expose hidden tests.

## 7. Safety and integrity requirements

Hosted execution shall use isolated, time-limited workspaces with no production credentials and restricted network access. Source code and logs shall be treated as untrusted input. GPT-5.6 feedback cannot alter test outcomes. Tests and rubric versions shall be recorded with every attempt. The interface shall disclose when generated feedback is based on incomplete evidence.

## 8. Success metrics

A first-time user should be able to start a lab directly, execute evaluation with one action, locate the failing requirement, apply a change, and observe a different result. All seeded correct solutions must pass; all seeded defective and near-miss solutions must produce their labeled outcomes. Every claimed mastery outcome must cite at least one evidence item. All six labs must run from a clean checkout and pass the same package contract before submission.

The learning-impact hypothesis is that a developer using the lab can explain why a seeded failure occurs, correct it without receiving the full solution, and transfer the concept to a changed scenario. The evaluation shall measure completion rate, attempts to mastery, hint level, evidence-view usage, explanation revision, transfer performance, and learner-reported confidence. A pilot shall compare the flagship lab's pre-task prediction, post-task explanation, and transfer result. These observations shall not be described as proof of general educational effectiveness.

## 8.1 Judging-criteria proof plan

| Criterion | Evidence the submission must show | Target |
| --- | --- | --- |
| Technological Implementation | Versioned lab schema, isolated evaluator, deterministic rubric, validated GPT-5.6 feedback, six contract-tested labs, skill graph, and instructor authoring | Passing, failing, and near-miss seeds behave correctly for every lab |
| Design | A coherent objective-to-edit-to-test-to-hint-to-mastery journey | A judge completes the secure-agent lab flow without setup or instructor help |
| Potential Impact | Named developer-learner and instructor-author audiences with transparent outcome data | Show hint use, evidence progression, and a transfer check for the demo attempt |
| Quality of the Idea | Evidence controls mastery while GPT-5.6 adapts instruction; the learner must still reason and edit | Demo contrasts grounded productive struggle with answer generation |

## 8.2 Codex build-evidence requirements

The repository shall maintain `docs/codex-build-log.md` mapping Codex work to lab schema, evaluator, feedback validation, seeded solutions, contract tests, and user-interface components. Codex shall also be used to generate candidate lab defects and tests, which the author reviews against learning objectives. The primary `/feedback` session shall contain core platform implementation and at least one complete lab package with tests.

## 9. Acceptance criteria

The submission is ready when judges can complete one short lab without credentials, see a failing attempt and a passing attempt, inspect evidence behind the feedback, and understand how GPT-5.6 adapts instruction while deterministic tests control correctness. The repository must include sample labs, authoring documentation, setup, test commands, architecture, limitations, license, and a clear account of Codex and GPT-5.6 usage.

## 10. Release priorities

The release priorities are the complete secure-agent learner journey, six validated lab packages, deterministic evidence and mastery, adaptive feedback, instructor authoring, cohort analytics, portfolio evidence, accessibility and isolation validation, a stable judge environment, and complete repository and submission evidence.

## 11. Hackathon demonstration

The video selects the secure-agent lab, opens the starter task, runs a seeded defective implementation, and displays the failed authorization test. It opens the evidence and requests a conceptual hint. A small code change is applied, evaluation runs again, and the mastery report records the newly demonstrated outcome. The narration explains that Codex built and tested the lab packages while GPT-5.6 adapts feedback from deterministic evidence.

The video shall show the learner problem, objectives and prediction, failing attempt and evidence, a non-answer hint, the learner change and passing rerun, mastery and transfer evidence, and the distinct roles of Codex and GPT-5.6. The recording shall display learner interaction for most of its duration.

## 12. Panel-informed product review

The named panel and public professional profiles suggest several relevant review perspectives. These are design inferences, not predictions of individual scores.

| Judge | Publicly visible perspective | Resulting product decision |
| --- | --- | --- |
| Thibault Sottiaux, Head of Product & Platform | Product/platform leadership spanning Codex and broader agent experiences | Treat labs as a versioned authoring platform while keeping the learner journey complete |
| Kath Korevec, Member of Product Staff | Developer experience and product craft across major developer platforms | Make environment setup, evaluation errors, and the edit-test loop fast and legible |
| Tara Seshan, Member of Product Staff | Building operational products and agent workflows at scale | Tie each lab to a realistic engineering task and a visible decision or behavior change |
| Leah Belsky, VP of Education | Access to AI, education programs, workforce learning, and productive learning use | Require productive struggle, progressive hints, explanation, and transfer instead of answer delivery |
| Peter Steinberger, Member of Technical Staff | Hands-on open-source agent building and high-velocity coding with agents | Use real runnable repositories and short build loops rather than simulated code exercises |

The panel review sets the priority order to: one excellent complete secure-agent demonstration, grounded hinting and transfer, effortless hosted use, authorable package format, six contract-tested labs, adaptive pathways, and instructor analytics. Catalog breadth is accepted only when every included lab is runnable and evidence-backed.

## 13. Review sources

The panel names and roles are published on the [OpenAI Build Week page](https://openai.devpost.com/). Product emphasis was informed by [Kath Korevec's description of her developer-product work](https://kathykorevec.substack.com/about), [Tara Seshan's public profile](https://www.linkedin.com/in/tarstarr), [Leah Belsky's education profile](https://asugsvsummit.com/speakers/leah-belsky), a [profile of Thibault Sottiaux's product responsibilities](https://www.wired.com/story/model-behavior-interview-with-openai-codex-lead-tibo-sottiaux), and [Peter Steinberger's discussion of building with Codex](https://www.linkedin.com/posts/romainhuet_excited-to-share-this-conversation-with-peter-activity-7432440027667812352-zL1H). The documents use these sources only to identify plausible evaluation perspectives.

## 14. Scope and release gates

| Gate | Required outcome |
| --- | --- |
| Flagship learner journey | Secure-agent lab from prediction through transfer, isolated execution, evidence mastery, and recorded GPT-5.6 feedback |
| Curriculum platform | Six runnable labs, seeded contracts, package linter, author preview, and skill graph |
| Education product | Live adaptive feedback, pathways, instructor dashboard, cohort analytics, portfolio export, hosted reset, and Docker fallback |
| Validation and submission | Developer pilot, outcome report, accessibility and isolation checks, documentation, stable demo, and video |

Every gate ends with a deployable learner experience. Unrestricted repository execution, accredited grading, multi-language sandboxes, LMS replacement, and content without contract tests remain excluded.

## 15. Separation from AgentFlight Recorder

Book Lab shall have its own repository, schemas, fixtures, interface, video, and description. Its user is a learner; its input is an editable code workspace; its core action is executing assessments and requesting progressively constrained instruction; and its output is learning evidence and mastery state. It shall not record arbitrary agent traces, reconstruct incidents, calculate attack paths, enforce runtime policy, or replay production-like executions. The secure-agent topic is one curriculum unit, not the platform's product function.

## 16. Submission release gates

The project cannot be marked submission-ready unless an anonymous judge completes the flagship failing-to-passing flow, seeded solutions match their contracts, the transfer check uses a changed scenario, deterministic evidence controls mastery, recorded GPT-5.6 feedback is labeled, the Docker path works from a clean checkout, the hosted reset works, the build log matches commits, the repository has a license, the video is published, and the Devpost entry is submitted rather than saved as a draft.
