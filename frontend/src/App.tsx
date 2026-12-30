import { useEffect, useRef, useState } from "react";

type Inspection = {
  status: "INSPECTED";
  format: "JPEG" | "PNG" | "WEBP";
  width: number;
  height: number;
  mode: string;
  size_bytes: number;
  sha256: string;
  limitations: string[];
};

type Provenance = {
  status: "CREDENTIALS_FOUND" | "NO_CREDENTIALS_FOUND" | "VERIFIER_UNAVAILABLE" | "VERIFICATION_ERROR";
  credential_present: boolean | null;
  manifest_count: number;
  validation_state: string | null;
  validation_codes: string[];
  limitations: string[];
};
type Language = "bn" | "en";
const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1").replace(/\/$/, "");
const MAX_BYTES = 10 * 1024 * 1024;
const ACCEPTED = ["image/jpeg", "image/png", "image/webp"];

const copy = {
  bn: {
    eyebrow: "পরিবারের জন্য সহজ মিডিয়া যাচাই",
    title: "দেখুন। বুঝুন। তারপর শেয়ার করুন।",
    intro: "কোনো ছবি নিয়ে সন্দেহ হলে, আগে ছবিটির কিছু নির্ভরযোগ্য ফাইল-তথ্য পরীক্ষা করুন।",
    uploadTitle: "একটি ছবি নির্বাচন করুন",
    uploadHint: "JPG, PNG অথবা WebP · সর্বোচ্চ ১০ MB",
    choose: "ছবি নির্বাচন করুন",
    inspect: "ছবির তথ্য পরীক্ষা করুন",
    inspecting: "পরীক্ষা হচ্ছে…",
    provenanceAction: "Content Credentials পরীক্ষা করুন",
    provenanceLoading: "উৎস-তথ্য পরীক্ষা হচ্ছে…",
    provenanceFound: "Content Credentials পাওয়া গেছে।",
    provenanceNone: "কোনো Content Credentials পাওয়া যায়নি। এর মানে ছবি নকল নয়।",
    provenanceUnavailable: "C2PA verifier ইনস্টল করা নেই।",
    provenanceError: "উৎস-তথ্য নির্ভরযোগ্যভাবে পরীক্ষা করা যায়নি।",
    stateTrusted: "Verifier-এর trust policy অনুযায়ী credential trusted; ছবির দাবি সত্য প্রমাণিত হয় না।",
    stateValid: "Cryptographic validation সফল, তবে signer trusted নাও হতে পারে।",
    stateInvalid: "Credential validation ব্যর্থ হয়েছে।",
    result: "ছবির ফাইল-তথ্য",
    format: "ফরম্যাট",
    dimensions: "ছবির মাপ",
    color: "রঙের ধরন",
    size: "ফাইলের আকার",
    hash: "SHA-256 ফিঙ্গারপ্রিন্ট",
    limitations: "এই পরীক্ষার সীমাবদ্ধতা",
    disclaimer: "গুরুত্বপূর্ণ: এটি AI-তৈরি বা সম্পাদিত ছবি শনাক্ত করে না। শুধু ফাইলের কিছু তথ্য দেখায়।",
    privacy: "ছবি সার্ভারে সংরক্ষণ করা হয় না—বর্তমান API শুধু মেমোরিতে পরীক্ষা করে এবং ফলাফল ফেরত দেয়।",
    error: "ছবিটি পরীক্ষা করা যায়নি। আবার চেষ্টা করুন।",
    invalidType: "শুধু JPG, PNG বা WebP ছবি ব্যবহার করুন।",
    tooLarge: "ছবির আকার ১০ MB-এর কম হতে হবে।",
    clear: "নতুন ছবি নিন",
    language: "English",
    waiting: "এখনও কোনো ছবি পরীক্ষা করা হয়নি।",
    status: "ফাইল পরীক্ষা সম্পন্ন",
    unsupported: "সার্ভারের উত্তর পড়া যায়নি। API চালু আছে কি না দেখুন।",
  },
  en: {
    eyebrow: "Simple media checks for families",
    title: "Look closer. Understand. Then share.",
    intro: "If an image seems suspicious, start by checking a few reliable file properties.",
    uploadTitle: "Choose an image",
    uploadHint: "JPG, PNG or WebP · up to 10 MB",
    choose: "Choose image",
    inspect: "Inspect image properties",
    inspecting: "Inspecting…",
    provenanceAction: "Check Content Credentials",
    provenanceLoading: "Checking provenance…",
    provenanceFound: "Content Credentials were found.",
    provenanceNone: "No Content Credentials were found. This does not mean the image is fake.",
    provenanceUnavailable: "The optional C2PA verifier is not installed.",
    provenanceError: "The provenance information could not be reliably inspected.",
    stateTrusted: "The credential is trusted under this verifier’s trust policy; this does not prove the image’s claims are true.",
    stateValid: "Cryptographic validation passed, but the signer may not be trusted.",
    stateInvalid: "Credential validation failed.",
    result: "Image file properties",
    format: "Format",
    dimensions: "Dimensions",
    color: "Color mode",
    size: "File size",
    hash: "SHA-256 fingerprint",
    limitations: "Limits of this check",
    disclaimer: "Important: this does not detect AI-generated or manipulated images. It only reports file properties.",
    privacy: "The current API does not store the image; it inspects it in memory and returns the result.",
    error: "The image could not be inspected. Please try again.",
    invalidType: "Please use a JPG, PNG or WebP image.",
    tooLarge: "The image must be smaller than 10 MB.",
    clear: "Choose another image",
    language: "বাংলা",
    waiting: "No image has been inspected yet.",
    status: "File inspection complete",
    unsupported: "The server response could not be read. Check that the API is running.",
  },
};

function formatBytes(bytes: number, language: Language) {
  return new Intl.NumberFormat(language === "bn" ? "bn-BD" : "en-US", {
    maximumFractionDigits: 2,
  }).format(bytes / 1024) + " KB";
}

export default function App() {
  const [language, setLanguage] = useState<Language>("bn");
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [result, setResult] = useState<Inspection | null>(null);
  const [provenance, setProvenance] = useState<Provenance | null>(null);
  const [provenanceLoading, setProvenanceLoading] = useState(false);\n  const [provenance, setProvenance] = useState<Provenance | null>(null);\n  const [provenanceLoading, setProvenanceLoading] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const t = copy[language];

  useEffect(() => {
    if (!file) {
      setPreview("");
      return;
    }
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  function chooseFile(next: File | null) {
    setError("");
    setResult(null);
    setProvenance(null);
    if (!next) {
      setFile(null);
      return;
    }
    if (!ACCEPTED.includes(next.type)) {
      setFile(null);
      setError(t.invalidType);
      return;
    }
    if (next.size > MAX_BYTES) {
      setFile(null);
      setError(t.tooLarge);
      return;
    }
    setFile(next);
  }

  async function inspect() {
    if (!file || loading) return;
    setLoading(true);
    setError("");
    setResult(null);
    const body = new FormData();
    body.append("file", file);
    try {
      const response = await fetch(`${API_BASE}/analyses/image/inspect`, {
        method: "POST",
        body,
      });
      const payload: unknown = await response.json();
      if (!response.ok) {
        const detail = typeof payload === "object" && payload !== null && "detail" in payload
          ? String((payload as { detail: unknown }).detail)
          : t.error;
        throw new Error(detail);
      }
      if (typeof payload !== "object" || payload === null || !("sha256" in payload)) {
        throw new Error(t.unsupported);
      }
      setResult(payload as Inspection);
    } catch (err) {
      setError(err instanceof Error ? err.message : t.error);
    } finally {
      setLoading(false);
    }
  }

  async function inspectProvenance() {
    if (!file || provenanceLoading) return;
    setProvenanceLoading(true);
    setProvenance(null);
    setError("");
    const body = new FormData();
    body.append("file", file);
    try {
      const response = await fetch(`${API_BASE}/analyses/image/provenance`, {
        method: "POST",
        body,
      });
      const payload: unknown = await response.json();
      if (!response.ok) throw new Error(t.error);
      if (typeof payload !== "object" || payload === null || !("status" in payload)) {
        throw new Error(t.unsupported);
      }
      setProvenance(payload as Provenance);
    } catch (err) {
      setError(err instanceof Error ? err.message : t.error);
    } finally {
      setProvenanceLoading(false);
    }
  }

  function reset() {
    setFile(null);
    setResult(null);
    setProvenance(null);
    setError("");
    if (inputRef.current) inputRef.current.value = "";
  }

  return (
    <main className="page-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="TruthLens home">
          <span className="brand-mark">T</span>
          <span>TruthLens</span>
        </a>
        <button className="language-button" onClick={() => setLanguage(language === "bn" ? "en" : "bn")}>
          {t.language}
        </button>
      </header>

      <section className="hero">
        <div className="hero-copy">
          <p className="eyebrow"><span className="eyebrow-dot" />{t.eyebrow}</p>
          <h1>{t.title}</h1>
          <p className="intro">{t.intro}</p>
        </div>
        <div className="hero-orbit" aria-hidden="true">
          <div className="orbit-ring ring-one" />
          <div className="orbit-ring ring-two" />
          <div className="orbit-core"><span>TL</span><i /></div>
        </div>
      </section>

      <section className="workspace" aria-label="Image inspection">
        <div className="upload-panel">
          <div className="section-heading">
            <span className="step-number">01</span>
            <div><h2>{t.uploadTitle}</h2><p>{t.uploadHint}</p></div>
          </div>

          <input
            ref={inputRef}
            className="file-input"
            type="file"
            accept="image/jpeg,image/png,image/webp"
            onChange={(event) => chooseFile(event.target.files?.[0] ?? null)}
          />

          {file && preview ? (
            <div className="preview-wrap">
              <img className="preview-image" src={preview} alt="Selected image preview" />
              <div className="file-caption">
                <span className="file-name">{file.name}</span>
                <span>{formatBytes(file.size, language)}</span>
              </div>
            </div>
          ) : (
            <button className="dropzone" onClick={() => inputRef.current?.click()}>
              <span className="upload-icon" aria-hidden="true">↑</span>
              <strong>{t.choose}</strong>
              <span>{t.uploadHint}</span>
            </button>
          )}

          <div className="action-row">
            <button className="primary-button" disabled={!file || loading} onClick={inspect}>
              {loading ? t.inspecting : t.inspect}
              {!loading && <span aria-hidden="true">→</span>}
            </button>
            {file && <button className="text-button" disabled={provenanceLoading} onClick={inspectProvenance}>{provenanceLoading ? t.provenanceLoading : t.provenanceAction}</button>}
            {file && <button className="text-button" onClick={reset}>{t.clear}</button>}
          </div>
          {error && <p className="error-message" role="alert">{error}</p>}
          {!file && !result && <p className="quiet-note">{t.waiting}</p>}
        </div>

        <div className="result-panel">
          <div className="section-heading">
            <span className="step-number">02</span>
            <div><h2>{t.result}</h2><p>{result ? t.status : " "}</p></div>
          </div>
          {result ? (
            <div className="result-content" aria-live="polite">
              <div className="status-line"><span className="status-check">✓</span>{t.status}</div>
              <div className="facts-grid">
                <Fact label={t.format} value={result.format} />
                <Fact label={t.dimensions} value={`${result.width} × ${result.height} px`} />
                <Fact label={t.color} value={result.mode} />
                <Fact label={t.size} value={formatBytes(result.size_bytes, language)} />
              </div>
              <div className="hash-block">
                <span className="fact-label">{t.hash}</span>
                <code>{result.sha256}</code>
              </div>
              <div className="limitations">
                <h3>{t.limitations}</h3>
                <ul>{result.limitations.map((item, index) => <li key={index}>{item}</li>)}</ul>
              </div>
            </div>
          ) : (
            <div className="empty-result">
              <div className="empty-symbol">⌁</div>
              <p>{t.waiting}</p>
              <span>—</span>
            </div>
          )}
          {provenance && <div className="provenance-result" aria-live="polite"><strong>{provenanceMessage(provenance, t)}</strong>{provenance.validation_state && <span>Validation state: {provenance.validation_state}</span>}{provenance.validation_codes.length > 0 && <small>{provenance.validation_codes.join(" · ")}</small>}<ul>{provenance.limitations.map((item, index) => <li key={index}>{item}</li>)}</ul></div>}
        </div>
      </section>

      <section className="notice-grid">
        <article className="notice-card caution">
          <span className="notice-icon">!</span>
          <div><h3>{language === "bn" ? "যা এই টুল বলতে পারে না" : "What this tool cannot tell you"}</h3><p>{t.disclaimer}</p></div>
        </article>
        <article className="notice-card privacy">
          <span className="notice-icon">◇</span>
          <div><h3>{language === "bn" ? "আপনার গোপনীয়তা" : "Your privacy"}</h3><p>{t.privacy}</p></div>
        </article>
      </section>

      <footer className="footer">
        <span>TruthLens <span className="footer-dot">·</span> Evidence, not assumptions.</span>
        <span>{language === "bn" ? "বাংলাদেশের পরিবারের জন্য তৈরি" : "Made for families in Bangladesh"}</span>
      </footer>
    </main>
  );
}

function provenanceMessage(result: Provenance, t: typeof copy.bn) {\n  if (result.status === "NO_CREDENTIALS_FOUND") return t.provenanceNone;\n  if (result.status === "VERIFIER_UNAVAILABLE") return t.provenanceUnavailable;\n  if (result.status === "VERIFICATION_ERROR") return t.provenanceError;\n  if (result.validation_state === "Trusted") return t.stateTrusted;\n  if (result.validation_state === "Valid") return t.stateValid;\n  if (result.validation_state === "Invalid") return t.stateInvalid;\n  return t.provenanceFound;\n}\n\nfunction Fact({ label, value }: { label: string; value: string }) {
  return <div className="fact-card"><span className="fact-label">{label}</span><strong>{value}</strong></div>;
}
