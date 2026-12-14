"use client";

import React, { useState } from "react";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function Dashboard() {
  const [companyName, setCompanyName] = useState("");
  const [companyUrl, setCompanyUrl] = useState("");
  const [companyId, setCompanyId] = useState<number | null>(null);
  const [industry, setIndustry] = useState("");
  const [errorMsg, setErrorMsg] = useState("");
  const [submitting, setSubmitting] = useState(false);

  // Interview state
  const [currentIndex, setCurrentIndex] = useState(0);
  const [currentQuestion, setCurrentQuestion] = useState(
    "What is your primary value proposition for students and applicants?"
  );
  const [answer, setAnswer] = useState("");
  const [interviewComplete, setInterviewComplete] = useState(false);

  // Brief state
  const [brief, setBrief] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSetup = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg("");
    setSubmitting(true);

    try {
      const res = await fetch(`${API_BASE_URL}/api/company/setup`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: companyName, url: companyUrl }),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Request failed (${res.status})`);
      }

      const data = await res.json();
      setCompanyId(data.company_id);
      setIndustry(data.industry);
      alert(
        `Company registered! ID: ${data.company_id}, Detected Industry: ${data.industry}`
      );
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "Failed to initialize company."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleAnswerSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!companyId) return;
    setErrorMsg("");
    setSubmitting(true);

    try {
      const res = await fetch(`${API_BASE_URL}/api/interview/answer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          company_id: companyId,
          question_index: currentIndex,
          user_answer: answer,
        }),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Request failed (${res.status})`);
      }

      const data = await res.json();

      if (data.completed) {
        setInterviewComplete(true);
        alert("Interview sequence completed!");
      } else {
        setCurrentIndex(data.next_question_index);
        setCurrentQuestion(data.next_question);
        setAnswer("");
      }
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "Failed to submit answer."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleGenerateBrief = async () => {
    if (!companyId) return;
    setErrorMsg("");
    setLoading(true);

    try {
      // Run pipeline steps
      const step1 = await fetch(
        `${API_BASE_URL}/api/signal-stack/generate/${companyId}`,
        { method: "POST" }
      );
      if (!step1.ok) throw new Error("Failed to generate signal stack.");

      const step2 = await fetch(
        `${API_BASE_URL}/api/crawl-and-analyze/${companyId}`,
        { method: "POST" }
      );
      if (!step2.ok) throw new Error("Failed to crawl and analyze sources.");

      const res = await fetch(
        `${API_BASE_URL}/api/brief/generate/${companyId}`,
        { method: "POST" }
      );
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || "Failed to generate brief.");
      }

      const data = await res.json();
      setBrief(data.brief_content);
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "Failed to generate brief."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-slate-950 text-slate-100 p-8 max-w-4xl mx-auto">
      <h1 className="text-3xl font-bold mb-2 text-cyan-400">
        AI Signal Stack Dashboard
      </h1>
      <p className="text-slate-400 mb-8">
        Executive Intelligence &amp; LLM Synthesis Engine
      </p>

      {errorMsg && (
        <div className="bg-red-950/60 border border-red-700 text-red-200 px-4 py-3 rounded mb-6 text-sm">
          {errorMsg}
        </div>
      )}

      {/* Step 1: Company Setup */}
      {!companyId && (
        <form
          onSubmit={handleSetup}
          className="bg-slate-900 p-6 rounded-xl border border-slate-800 mb-6"
        >
          <h2 className="text-xl font-semibold mb-4">1. Register Company</h2>
          <div className="mb-4">
            <label className="block text-sm mb-1">Company Name</label>
            <input
              type="text"
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              placeholder="e.g. MeetUniversity"
              className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-white"
              required
            />
          </div>
          <div className="mb-4">
            <label className="block text-sm mb-1">Company URL</label>
            <input
              type="text"
              value={companyUrl}
              onChange={(e) => setCompanyUrl(e.target.value)}
              placeholder="https://meetuniversity.com"
              className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-white"
              required
            />
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 px-4 py-2 rounded font-medium"
          >
            {submitting ? "Initializing..." : "Initialize Company"}
          </button>
        </form>
      )}

      {/* Step 2: Interactive Interview */}
      {companyId && !interviewComplete && (
        <div className="bg-slate-900 p-6 rounded-xl border border-slate-800 mb-6">
          <h2 className="text-xl font-semibold mb-1">
            2. Stakeholder Interview ({currentIndex + 1}/10)
          </h2>
          {industry && (
            <p className="text-xs text-slate-400 mb-3">Industry: {industry}</p>
          )}
          <p className="text-cyan-300 mb-4 font-medium">{currentQuestion}</p>
          <form onSubmit={handleAnswerSubmit}>
            <textarea
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Type your strategic answer here..."
              className="w-full bg-slate-950 border border-slate-800 rounded p-3 text-white h-28 mb-4"
              required
            />
            <button
              type="submit"
              disabled={submitting}
              className="bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 px-4 py-2 rounded font-medium"
            >
              {submitting ? "Submitting..." : "Submit Answer & Next"}
            </button>
          </form>
        </div>
      )}

      {/* Step 3: Generate Brief */}
      {companyId && interviewComplete && !brief && (
        <div className="bg-slate-900 p-6 rounded-xl border border-slate-800 mb-6 text-center">
          <h2 className="text-xl font-semibold mb-2">Interview Complete!</h2>
          <p className="text-slate-400 mb-4">
            All 10 answers recorded. Ready to synthesize signals and generate
            your executive brief.
          </p>
          <button
            onClick={handleGenerateBrief}
            disabled={loading}
            className="bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-6 py-3 rounded font-bold text-lg"
          >
            {loading
              ? "Synthesizing Live Brief with Gemini..."
              : "Generate Monday Morning Executive Brief"}
          </button>
        </div>
      )}

      {/* Step 4: Display Brief */}
      {brief && (
        <div className="bg-slate-900 p-6 rounded-xl border border-slate-800">
          <h2 className="text-2xl font-bold mb-4 text-emerald-400">
            Synthesized Executive Brief
          </h2>
          <div className="bg-slate-950 p-4 rounded border border-slate-800 whitespace-pre-wrap font-mono text-sm leading-relaxed text-slate-300">
            {brief}
          </div>
        </div>
      )}
    </main>
  );
}