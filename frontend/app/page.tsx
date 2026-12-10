"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import type { Question, QuestionsResponse } from "@/lib/types";

type Step = "choose" | "details" | "questions" | "thanks";
type AnswerValue = number | string;

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

// Every survey screen is framed by the same welcome message (top) and privacy note (bottom).
export default function SurveyPage() {
  return (
    <>
      <WelcomeMessage />
      <SurveySteps />
      <PrivacyNote />
    </>
  );
}

function SurveySteps() {
  const [step, setStep] = useState<Step>("choose");
  const [anonymous, setAnonymous] = useState<boolean | null>(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [detailErrors, setDetailErrors] = useState<{ name?: string; email?: string }>({});

  const [data, setData] = useState<QuestionsResponse | null>(null);
  const [loadError, setLoadError] = useState("");
  const [answers, setAnswers] = useState<Record<string, AnswerValue>>({});
  const [missing, setMissing] = useState<string[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");

  useEffect(() => {
    fetch("/api/questions")
      .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then(setData)
      .catch(() => setLoadError("We couldn't load the survey. Please refresh the page or try again later."));
  }, []);

  const required = useMemo(() => data?.questions.filter((q) => q.required) ?? [], [data]);
  const answeredCount = required.filter((q) => answers[q.id] !== undefined && answers[q.id] !== "").length;

  function choose(isAnon: boolean) {
    setAnonymous(isAnon);
    setStep(isAnon ? "questions" : "details");
    if (isAnon) {
      setName("");
      setEmail("");
    }
  }

  function submitDetails(e: FormEvent) {
    e.preventDefault();
    const errs: typeof detailErrors = {};
    if (!name.trim()) errs.name = "Please enter your name.";
    if (!EMAIL_RE.test(email.trim())) errs.email = "Please enter a valid email address.";
    setDetailErrors(errs);
    if (Object.keys(errs).length === 0) setStep("questions");
  }

  async function submitSurvey(e: FormEvent) {
    e.preventDefault();
    const notAnswered = required.filter((q) => answers[q.id] === undefined || answers[q.id] === "").map((q) => q.id);
    setMissing(notAnswered);
    if (notAnswered.length) {
      document.getElementById(`q-${notAnswered[0]}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }

    setSubmitting(true);
    setSubmitError("");
    try {
      const res = await fetch("/api/responses", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          anonymous,
          name: anonymous ? null : name.trim(),
          email: anonymous ? null : email.trim(),
          answers,
        }),
      });
      if (!res.ok) throw new Error(String(res.status));
      setStep("thanks");
      window.scrollTo({ top: 0 });
    } catch {
      setSubmitError("Something went wrong sending your feedback. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  function setAnswer(id: string, value: AnswerValue) {
    setAnswers((prev) => ({ ...prev, [id]: value }));
    setMissing((prev) => prev.filter((m) => m !== id));
  }

  if (step === "thanks") {
    return (
      <section className="card center">
        <h2 className="step-title">Thank you!</h2>
        <p>Your feedback has been received and will help us shape future Routes to Roots events.</p>
      </section>
    );
  }

  if (step === "choose") {
    return (
      <section className="card">
        <h2 className="step-title">How would you like to respond?</h2>
        <div className="choice-grid">
          <button type="button" className="choice" onClick={() => choose(true)}>
            <strong>Stay anonymous</strong>
            <span>We won&apos;t ask for your name or email, and we don&apos;t record your IP address.</span>
          </button>
          <button type="button" className="choice" onClick={() => choose(false)}>
            <strong>Share my name and email</strong>
            <span>Lets us follow up on your feedback if needed. We won&apos;t use it for anything else.</span>
          </button>
        </div>
      </section>
    );
  }

  if (step === "details") {
    return (
      <section className="card">
        <button type="button" className="link-btn" onClick={() => setStep("choose")}>
          ← Back
        </button>
        <h2 className="step-title">Your details</h2>
        <form onSubmit={submitDetails} noValidate>
          <label className="field">
            <span>Name</span>
            <input
              type="text"
              value={name}
              autoComplete="name"
              autoCapitalize="words"
              enterKeyHint="next"
              maxLength={120}
              onChange={(e) => setName(e.target.value)}
              aria-invalid={!!detailErrors.name}
              aria-describedby={detailErrors.name ? "name-err" : undefined}
            />
            {detailErrors.name && <small id="name-err" className="error">{detailErrors.name}</small>}
          </label>
          <label className="field">
            <span>Email address</span>
            <input
              type="email"
              value={email}
              autoComplete="email"
              inputMode="email"
              autoCapitalize="off"
              autoCorrect="off"
              spellCheck={false}
              enterKeyHint="go"
              onChange={(e) => setEmail(e.target.value)}
              aria-invalid={!!detailErrors.email}
              aria-describedby={detailErrors.email ? "email-err" : undefined}
            />
            {detailErrors.email && <small id="email-err" className="error">{detailErrors.email}</small>}
          </label>
          <button type="submit" className="primary">Continue to questions</button>
        </form>
      </section>
    );
  }

  // step === "questions"
  return (
    <section className="card">
      <button type="button" className="link-btn" onClick={() => setStep(anonymous ? "choose" : "details")}>
        ← Back
      </button>
      <div className="status-row">
        <span className="badge">{anonymous ? "Anonymous response" : `Responding as ${name.trim()}`}</span>
        {data && (
          <span className="muted">
            {answeredCount} of {required.length} answered
          </span>
        )}
      </div>
      {data && (
        <div className="progress" aria-hidden="true">
          <div style={{ width: `${(answeredCount / Math.max(required.length, 1)) * 100}%` }} />
        </div>
      )}

      {loadError && <p className="error">{loadError}</p>}
      {!data && !loadError && <p className="muted">Loading questions…</p>}

      {data && (
        <form onSubmit={submitSurvey} noValidate>
          <p className="muted scale-hint">For each rating, choose 1 (lowest) to 5 (highest).</p>
          {data.questions.map((q, i) => (
            <QuestionBlock
              key={q.id}
              index={i + 1}
              question={q}
              value={answers[q.id]}
              invalid={missing.includes(q.id)}
              onChange={(v) => setAnswer(q.id, v)}
            />
          ))}
          {missing.length > 0 && <p className="error" role="alert">Please answer all required questions.</p>}
          {submitError && <p className="error" role="alert">{submitError}</p>}
          <button type="submit" className="primary" disabled={submitting}>
            {submitting ? "Sending…" : "Submit feedback"}
          </button>
        </form>
      )}
    </section>
  );
}

function WelcomeMessage() {
  return (
    <section className="card welcome" aria-labelledby="welcome-title">
      {/* "Event Feedback" is the main (bigger) heading; the event name sits under it as a subtitle. */}
      <h1 id="welcome-title">Event Feedback</h1>
      <p className="event-name">Routes to Roots – The Global UK Indian Story</p>
      <p>
        Thank you for joining us at Whitworth. We are truly humbled that you chose to spend the afternoon with us,
        sharing in the journeys, conversations and celebration that make up our story. Your presence made it special.
      </p>
      <p>
        We&apos;d love to hear what you thought. This short survey takes about two minutes, and every response helps us
        shape future events.
      </p>
    </section>
  );
}

function PrivacyNote() {
  return (
    <aside className="privacy-note" aria-label="How your feedback is used">
      <strong>Your privacy matters.</strong> Your responses will be seen only by the Routes to Roots committee and used
      solely to improve our future programmes. They will never be shared with anyone else, or used for marketing or
      promotion.
    </aside>
  );
}

function QuestionBlock({
  index,
  question: q,
  value,
  invalid,
  onChange,
}: {
  index: number;
  question: Question;
  value: AnswerValue | undefined;
  invalid: boolean;
  onChange: (v: AnswerValue) => void;
}) {
  const legend = (
    <legend>
      <span className="qnum">{index}.</span> {q.text}
      {!q.required && <span className="muted"> (optional)</span>}
    </legend>
  );

  if (q.type === "text") {
    return (
      <div className="question" id={`q-${q.id}`}>
        <label className="text-q">
          <span className="q-title">
            <span className="qnum">{index}.</span> {q.text}
            {!q.required && <span className="muted"> (optional)</span>}
          </span>
          <textarea
            rows={4}
            maxLength={q.max_length}
            value={(value as string) ?? ""}
            onChange={(e) => onChange(e.target.value)}
          />
        </label>
      </div>
    );
  }

  const options =
    q.type === "rating"
      ? [1, 2, 3, 4, 5].map((n) => ({ value: n, main: String(n), sub: q.labels?.[String(n)] ?? "" }))
      : [
          { value: "yes", main: "Yes", sub: "" },
          { value: "no", main: "No", sub: "" },
        ];

  return (
    <fieldset className={`question ${invalid ? "invalid" : ""}`} id={`q-${q.id}`} aria-invalid={invalid}>
      {legend}
      <div className={q.type === "rating" ? "scale" : "yesno"}>
        {options.map((o) => (
          <label key={o.value} className={`opt ${value === o.value ? "selected" : ""}`}>
            <input
              type="radio"
              name={q.id}
              value={o.value}
              checked={value === o.value}
              onChange={() => onChange(o.value)}
            />
            <span className="opt-main">{o.main}</span>
            {o.sub && <span className="opt-sub">{o.sub}</span>}
          </label>
        ))}
      </div>
      {invalid && <small className="error">Please choose an answer.</small>}
    </fieldset>
  );
}
