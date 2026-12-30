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
  status: "CREDENTIALS_FOUND" | "NO_CREDENTIALS_FOUND" | "VERIFIER_UNAVAILABLE" | "VERIFICATION_ERROR" | "UNSUPPORTED_FORMAT";
  credential_present: boolean | null;
  manifest_count: number;
  validation_state: string | null;
  validation_codes: string[];
  limitations: string[];
};
type MediaStream = {
  codec_type: "audio" | "video";
  codec_name: string | null;
  width: number | null;
  height: number | null;
  sample_rate: number | null;
  channels: number | null;
};
type MediaInspection = {
  status: "INSPECTED" | "PROBE_UNAVAILABLE" | "PROBE_TIMEOUT" | "PROBE_ERROR";
  media_type: "audio" | "video";
  format_name: string | null;
  duration_seconds: number | null;
  size_bytes: number;
  sha256: string;
  streams: MediaStream[];
  limitations: string[];
};
type MediaKind = "image" | "audio" | "video";
type PrivateImageReport = { analysis_id: string; status: "REPORT_AVAILABLE" | "REPORT_CREATED"; created_at: string; expires_at: string; image: Inspection; provenance: Provenance; limitations: string[]; };
type PrivateMediaReport = { analysis_id: string; status: "REPORT_AVAILABLE" | "REPORT_CREATED"; created_at: string; expires_at: string; media_type: "audio" | "video"; media: MediaInspection; provenance?: Provenance | null; limitations: string[]; };
type PrivateReport = PrivateImageReport | PrivateMediaReport;
type CreatedImageReport = PrivateImageReport & { access_token: string };
type CreatedMediaReport = PrivateMediaReport & { access_token: string };
type ReportKind = "image" | "media";
type Language = "bn" | "en";
const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1").replace(/\/$/, "");
const MAX_BYTES: Record<MediaKind, number> = {
  image: 10 * 1024 * 1024,
  audio: 20 * 1024 * 1024,
  video: 50 * 1024 * 1024,
};
const ACCEPTED_EXTENSIONS: Record<MediaKind, string[]> = {
  image: ["jpg", "jpeg", "png", "webp"],
  audio: ["wav", "mp3", "m4a"],
  video: ["mp4", "mov", "webm"],
};
function getMediaKind(file: File | null): MediaKind | null {
  if (!file) return null;
  const extension = file.name.toLowerCase().split(".").pop() || "";
  if (ACCEPTED_EXTENSIONS.image.includes(extension)) return "image";
  if (ACCEPTED_EXTENSIONS.audio.includes(extension)) return "audio";
  if (ACCEPTED_EXTENSIONS.video.includes(extension)) return "video";
  return null;
}

const copy = {
  bn: {
    eyebrow: "পরিবারের জন্য সহজ মিডিয়া যাচাই",
    title: "দেখুন। বুঝুন। তারপর শেয়ার করুন।",
    intro: "কোনো ছবি, অডিও বা ভিডিও নিয়ে সন্দেহ হলে, আগে তার কিছু নির্ভরযোগ্য কারিগরি তথ্য পরীক্ষা করুন।",
    uploadTitle: "ছবি, অডিও বা ভিডিও নির্বাচন করুন",
    uploadHint: "JPG/PNG/WebP · ১০ MB · WAV/MP3/M4A · ২০ MB · MP4/MOV/WebM · ৫০ MB",
    choose: "মিডিয়া নির্বাচন করুন",
    inspect: "ছবির তথ্য পরীক্ষা করুন",
    inspectMedia: "অডিও/ভিডিওর তথ্য পরীক্ষা করুন",
    mediaResult: "অডিও/ভিডিওর ফাইল-তথ্য",
    mediaDuration: "সময়",
    mediaCodec: "কোডেক",
    mediaResolution: "রেজোলিউশন",
    mediaSampleRate: "Sample rate",
    mediaChannels: "চ্যানেল",
    mediaDisclaimer: "এটি শুধু অডিও/ভিডিওর কারিগরি তথ্য দেখায়; deepfake বা AI-তৈরি কনটেন্ট শনাক্ত করে না।",
    mediaUnavailable: "এই সার্ভারে FFprobe চালু নেই।",
    mediaTimeout: "নির্ধারিত সময়ের মধ্যে ফাইল পরীক্ষা করা যায়নি।",
    mediaError: "ফাইলের কারিগরি তথ্য পড়া যায়নি।",
    invalidType: "সমর্থিত JPG, PNG, WebP, WAV, MP3, M4A, MP4, MOV বা WebM নির্বাচন করুন।",
    tooLarge: "ফাইলের আকার নির্ধারিত সীমা অতিক্রম করেছে.",
    inspecting: "পরীক্ষা হচ্ছে…",
    provenanceAction: "Content Credentials পরীক্ষা করুন", mediaProvenanceAction: "অডিও/ভিডিওর Content Credentials পরীক্ষা করুন", provenanceUnsupported: "এই মিডিয়া ফরম্যাটে C2PA যাচাই সমর্থিত নয়.",
    saveReport: "ব্যক্তিগত রিপোর্ট তৈরি করুন", savingReport: "রিপোর্ট তৈরি হচ্ছে…", reportTitle: "আপনার ব্যক্তিগত রিপোর্ট", reportKind: "রিপোর্টের ধরন", imageReport: "ছবির রিপোর্ট", mediaReport: "অডিও/ভিডিও রিপোর্ট", reportId: "রিপোর্ট আইডি", reportToken: "গোপন অ্যাক্সেস টোকেন", copyToken: "টোকেন কপি করুন", openReport: "রিপোর্ট খুলুন", deleteReport: "রিপোর্ট মুছুন", reportSaved: "রিপোর্ট তৈরি হয়েছে। টোকেনটি নিরাপদে সংরক্ষণ করুন—পরে আর দেখানো হবে না।", reportExpired: "রিপোর্টের মেয়াদ শেষ বা অ্যাক্সেস টোকেন ভুল।", reportPrivacy: "মূল মিডিয়া সংরক্ষণ করা হয় না। শুধু সীমিত কারিগরি তথ্য সর্বোচ্চ ২৪ ঘণ্টা রাখা হয়।", reportTokenHint: "পেজ রিফ্রেশ করলে টোকেন হারিয়ে যাবে। আবার খুলতে আইডি ও টোকেন লিখুন.",
    provenanceLoading: "উৎস-তথ্য পরীক্ষা হচ্ছে…",
    provenanceFound: "Content Credentials পাওয়া গেছে।",
    provenanceNone: "কোনো Content Credentials পাওয়া যায়নি। এর মানে মিডিয়াটি নকল নয়।",
    provenanceUnavailable: "C2PA verifier ইনস্টল করা নেই।",
    provenanceError: "উৎস-তথ্য নির্ভরযোগ্যভাবে পরীক্ষা করা যায়নি।",
    stateTrusted: "Verifier-এর trust policy অনুযায়ী credential trusted; মিডিয়ার দাবি সত্য প্রমাণিত হয় না।",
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
    privacy: "মূল মিডিয়া সংরক্ষণ করা হয় না। ব্যক্তিগত রিপোর্ট তৈরি করলে শুধু সীমিত কারিগরি তথ্য সর্বোচ্চ ২৪ ঘণ্টা রাখা হয়।",
    error: "মিডিয়াটি পরীক্ষা করা যায়নি। আবার চেষ্টা করুন।",
    clear: "নতুন মিডিয়া নিন",
    language: "English",
    waiting: "এখনও কোনো মিডিয়া পরীক্ষা করা হয়নি।",
    status: "ফাইল পরীক্ষা সম্পন্ন",
    unsupported: "সার্ভারের উত্তর পড়া যায়নি। API চালু আছে কি না দেখুন।",
  },
  en: {
    eyebrow: "Simple media checks for families",
    title: "Look closer. Understand. Then share.",
    intro: "If an image, audio clip or video seems suspicious, start by checking a few technical file properties.",
    uploadTitle: "Choose an image, audio or video file",
    uploadHint: "JPG/PNG/WebP · 10 MB · WAV/MP3/M4A · 20 MB · MP4/MOV/WebM · 50 MB",
    choose: "Choose media",
    inspect: "Inspect image properties",
    inspectMedia: "Inspect audio/video properties",
    mediaResult: "Audio/video file properties",
    mediaDuration: "Duration",
    mediaCodec: "Codec",
    mediaResolution: "Resolution",
    mediaSampleRate: "Sample rate",
    mediaChannels: "Channels",
    mediaDisclaimer: "This reports technical audio/video properties only; it does not detect deepfakes or AI-generated media.",
    mediaUnavailable: "FFprobe is not available on this server.",
    mediaTimeout: "The media could not be inspected within the time limit.",
    mediaError: "The technical media information could not be read.",
    invalidType: "Choose a supported JPG, PNG, WebP, WAV, MP3, M4A, MP4, MOV or WebM file.",
    tooLarge: "The file exceeds the size limit for this media type.",
    inspecting: "Inspecting…",
    provenanceAction: "Check Content Credentials", mediaProvenanceAction: "Check audio/video Content Credentials", provenanceUnsupported: "C2PA verification is not supported for this media format.",
    saveReport: "Create private report", savingReport: "Creating report…", reportTitle: "Your private report", reportKind: "Report type", imageReport: "Image report", mediaReport: "Audio/video report", reportId: "Report ID", reportToken: "Secret access token", copyToken: "Copy token", openReport: "Open report", deleteReport: "Delete report", reportSaved: "Report created. Save this token securely now—it will not be shown again.", reportExpired: "The report expired or the access token is incorrect.", reportPrivacy: "Original media is not stored. Only limited technical facts are retained for up to 24 hours.", reportTokenHint: "Refreshing this page clears the token. Enter the ID and token to reopen your report.",
    provenanceLoading: "Checking provenance…",
    provenanceFound: "Content Credentials were found.",
    provenanceNone: "No Content Credentials were found. This does not mean the media is fake.",
    provenanceUnavailable: "The optional C2PA verifier is not installed.",
    provenanceError: "The provenance information could not be reliably inspected.",
    stateTrusted: "The credential is trusted under this verifier’s trust policy; this does not prove the media’s claims are true.",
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
    privacy: "Original media is not stored. If you create a private report, only limited technical facts are retained for up to 24 hours.",
    error: "The media could not be inspected. Please try again.",
    clear: "Choose other media",
    language: "বাংলা",
    waiting: "No media has been inspected yet.",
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
  const [mediaResult, setMediaResult] = useState<MediaInspection | null>(null);
  const [provenance, setProvenance] = useState<Provenance | null>(null);
  const [mediaProvenance, setMediaProvenance] = useState<Provenance | null>(null);
  const [provenanceLoading, setProvenanceLoading] = useState(false);
  const [report, setReport] = useState<PrivateReport | null>(null);
  const [reportKind, setReportKind] = useState<ReportKind>("image");
  const [reportToken, setReportToken] = useState("");
  const [reportIdInput, setReportIdInput] = useState("");
  const [reportTokenInput, setReportTokenInput] = useState("");
  const [reportLoading, setReportLoading] = useState(false);
  const [reportNotice, setReportNotice] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const t = copy[language];

  useEffect(() => {
    if (!file || getMediaKind(file) !== "image") {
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
    setMediaResult(null);
    setProvenance(null);
    setMediaProvenance(null);
    setReport(null);
    setReportToken("");
    setReportNotice("");
    if (!next) {
      setFile(null);
      return;
    }
    const kind = getMediaKind(next);
    if (!kind) {
      setFile(null);
      setError(t.invalidType);
      return;
    }
    setReportKind(kind === "image" ? "image" : "media");
    if (next.size > MAX_BYTES[kind]) {
      setFile(null);
      setError(t.tooLarge);
      return;
    }
    setFile(next);
  }

  async function inspect() {
    if (!file || loading) return;
    const kind = getMediaKind(file);
    if (!kind) return;
    setLoading(true);
    setError("");
    setResult(null);
    setMediaResult(null);
    setMediaProvenance(null);
    const body = new FormData();
    body.append("file", file);
    try {
      const endpoint = kind === "image" ? "/analyses/image/inspect" : "/analyses/media/inspect";
      const response = await fetch(API_BASE + endpoint, { method: "POST", body });
      const payload: unknown = await response.json();
      if (!response.ok) {
        const detail = typeof payload === "object" && payload !== null && "detail" in payload
          ? String((payload as { detail: unknown }).detail)
          : t.error;
        throw new Error(detail);
      }
      if (typeof payload !== "object" || payload === null || !("status" in payload)) {
        throw new Error(t.unsupported);
      }
      if (kind === "image") {
        if (!("sha256" in payload)) throw new Error(t.unsupported);
        setResult(payload as Inspection);
      } else {
        if (!("media_type" in payload) || !("streams" in payload)) throw new Error(t.unsupported);
        setMediaResult(payload as MediaInspection);
      }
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

  async function inspectMediaProvenance() {
    if (!file || getMediaKind(file) === "image" || !getMediaKind(file) || provenanceLoading) return;
    setProvenanceLoading(true);
    setMediaProvenance(null);
    setError("");
    const body = new FormData();
    body.append("file", file);
    try {
      const response = await fetch(API_BASE + "/analyses/media/provenance", { method: "POST", body });
      const payload: unknown = await response.json();
      if (!response.ok) throw new Error(t.error);
      if (typeof payload !== "object" || payload === null || !("status" in payload)) throw new Error(t.unsupported);
      setMediaProvenance(payload as Provenance);
    } catch (err) {
      setError(err instanceof Error ? err.message : t.error);
    } finally {
      setProvenanceLoading(false);
    }
  }

  async function createPrivateReport() {
    if (!file || reportLoading) return;
    setReportLoading(true); setError(""); setReportNotice("");
    const body = new FormData(); body.append("file", file);
    try {
      const response = await fetch(API_BASE + "/analyses/image/report", { method: "POST", body });
      const payload = await response.json();
      if (!response.ok) throw new Error(typeof payload.detail === "string" ? payload.detail : t.error);
      const created = payload as CreatedImageReport;
      setReportKind("image");
      setReport(created); setReportToken(created.access_token); setReportIdInput(created.analysis_id); setReportTokenInput(created.access_token); setReportNotice(t.reportSaved);
    } catch (err) { setError(err instanceof Error ? err.message : t.error); }
    finally { setReportLoading(false); }
  }

  async function createPrivateMediaReport() {
    if (!file || getMediaKind(file) === "image" || !getMediaKind(file) || reportLoading) return;
    setReportLoading(true); setError(""); setReportNotice("");
    const body = new FormData(); body.append("file", file);
    try {
      const response = await fetch(API_BASE + "/analyses/media/report", { method: "POST", body });
      const payload = await response.json();
      if (!response.ok) throw new Error(typeof payload.detail === "string" ? payload.detail : t.error);
      const created = payload as CreatedMediaReport;
      setReport(created); setReportKind("media"); setReportToken(created.access_token); setReportIdInput(created.analysis_id); setReportTokenInput(created.access_token); setReportNotice(t.reportSaved);
    } catch (err) { setError(err instanceof Error ? err.message : t.error); }
    finally { setReportLoading(false); }
  }

  async function openPrivateReport() {
    if (!reportIdInput.trim() || !reportTokenInput.trim() || reportLoading) return;
    setReportLoading(true); setError(""); setReportNotice("");
    try {
      const reportPath = reportKind === "media" ? "/analyses/media/reports/" : "/analyses/";
      const response = await fetch(API_BASE + reportPath + encodeURIComponent(reportIdInput.trim()), { headers: { Authorization: "Bearer " + reportTokenInput.trim() } });
      const payload = await response.json();
      if (!response.ok) throw new Error(t.reportExpired);
      setReport(payload as PrivateReport); setReportToken(reportTokenInput.trim());
    } catch (err) { setError(err instanceof Error ? err.message : t.reportExpired); }
    finally { setReportLoading(false); }
  }

  async function deletePrivateReport() {
    if (!report || !reportToken || reportLoading) return;
    setReportLoading(true); setError("");
    try {
      const isMediaReport = !("image" in report);
      const reportPath = isMediaReport ? "/analyses/media/reports/" : "/analyses/";
      const response = await fetch(API_BASE + reportPath + encodeURIComponent(report.analysis_id), { method: "DELETE", headers: { Authorization: "Bearer " + reportToken } });
      if (!response.ok) throw new Error(t.reportExpired);
      setReport(null); setReportToken(""); setReportIdInput(""); setReportTokenInput("");
      setReportNotice(language === "bn" ? "রিপোর্ট মুছে ফেলা হয়েছে।" : "Report deleted.");
    } catch (err) { setError(err instanceof Error ? err.message : t.error); }
    finally { setReportLoading(false); }
  }

  function reset() {
    setFile(null);
    setResult(null);
    setMediaResult(null);
    setProvenance(null);
    setMediaProvenance(null);
    setReport(null); setReportToken(""); setReportNotice("");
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

      <section className="workspace" aria-label="Media inspection">
        <div className="upload-panel">
          <div className="section-heading">
            <span className="step-number">01</span>
            <div><h2>{t.uploadTitle}</h2><p>{t.uploadHint}</p></div>
          </div>

          <input
            ref={inputRef}
            className="file-input"
            type="file"
            accept="image/jpeg,image/png,image/webp,audio/wav,audio/mpeg,audio/mp4,video/mp4,video/quicktime,video/webm,.wav,.mp3,.m4a,.mp4,.mov,.webm"
            onChange={(event) => chooseFile(event.target.files?.[0] ?? null)}
          />

          {file && getMediaKind(file) === "image" && preview ? (
            <div className="preview-wrap">
              <img className="preview-image" src={preview} alt="Selected image preview" />
              <div className="file-caption">
                <span className="file-name">{file.name}</span>
                <span>{formatBytes(file.size, language)}</span>
              </div>
            </div>
          ) : file ? (
            <div className="media-file-card">
              <span className="media-file-icon" aria-hidden="true">{getMediaKind(file) === "audio" ? "♫" : "▶"}</span>
              <strong>{file.name}</strong>
              <span>{formatBytes(file.size, language)} · {getMediaKind(file)?.toUpperCase()}</span>
              <button className="text-button" onClick={() => inputRef.current?.click()}>{t.choose}</button>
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
              {loading ? t.inspecting : getMediaKind(file) === "image" ? t.inspect : t.inspectMedia}
              {!loading && <span aria-hidden="true">→</span>}
            </button>
            {file && getMediaKind(file) === "image" && <button className="text-button" disabled={provenanceLoading} onClick={inspectProvenance}>{provenanceLoading ? t.provenanceLoading : t.provenanceAction}</button>}
            {file && getMediaKind(file) !== "image" && <button className="text-button" disabled={provenanceLoading} onClick={inspectMediaProvenance}>{provenanceLoading ? t.provenanceLoading : t.mediaProvenanceAction}</button>}
            {file && getMediaKind(file) === "image" && <button className="text-button" disabled={reportLoading} onClick={createPrivateReport}>{reportLoading ? t.savingReport : t.saveReport}</button>}
            {file && getMediaKind(file) !== "image" && <button className="text-button" disabled={reportLoading} onClick={createPrivateMediaReport}>{reportLoading ? t.savingReport : t.saveReport}</button>}
            {file && <button className="text-button" onClick={reset}>{t.clear}</button>}
          </div>
          {error && <p className="error-message" role="alert">{error}</p>}
          {!file && !result && !mediaResult && <p className="quiet-note">{t.waiting}</p>}
        </div>

        <div className="result-panel">
          <div className="section-heading">
            <span className="step-number">02</span>
            <div><h2>{mediaResult ? t.mediaResult : t.result}</h2><p>{result || mediaResult ? t.status : " "}</p></div>
          </div>
          {mediaResult ? (
            <div className="result-content" aria-live="polite">
              <div className="status-line"><span className={mediaResult.status === "INSPECTED" ? "status-check" : "status-warning"}>{mediaResult.status === "INSPECTED" ? "✓" : "!"}</span>{mediaStatusMessage(mediaResult, t)}</div>
              <div className="facts-grid">
                <Fact label={t.format} value={mediaResult.format_name || "—"} />
                <Fact label={t.mediaDuration} value={mediaResult.duration_seconds === null ? "—" : formatDuration(mediaResult.duration_seconds, language)} />
                <Fact label={t.size} value={formatBytes(mediaResult.size_bytes, language)} />
                <Fact label={t.mediaCodec} value={mediaResult.streams.map((stream) => stream.codec_name || stream.codec_type).join(", ") || "—"} />
              </div>
              {mediaResult.streams.map((stream, index) => <div className="media-stream-card" key={index}><strong>{stream.codec_type.toUpperCase()} · {stream.codec_name || "—"}</strong>{stream.width && stream.height && <span>{t.mediaResolution}: {stream.width} × {stream.height}</span>}{stream.sample_rate && <span>{t.mediaSampleRate}: {stream.sample_rate} Hz</span>}{stream.channels && <span>{t.mediaChannels}: {stream.channels}</span>}</div>)}
              <div className="hash-block"><span className="fact-label">{t.hash}</span><code>{mediaResult.sha256}</code></div>
              <div className="limitations"><h3>{t.limitations}</h3><ul>{mediaResult.limitations.map((item, index) => <li key={index}>{item}</li>)}</ul></div>
            </div>
          ) : result ? (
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
          {mediaProvenance && <div className="provenance-result" aria-live="polite"><strong>{provenanceMessage(mediaProvenance, t)}</strong>{mediaProvenance.validation_state && <span>Validation state: {mediaProvenance.validation_state}</span>}{mediaProvenance.validation_codes.length > 0 && <small>{mediaProvenance.validation_codes.join(" · ")}</small>}<ul>{mediaProvenance.limitations.map((item, index) => <li key={index}>{item}</li>)}</ul></div>}
          <div className="private-report-box">
            <h3>{t.reportTitle}</h3><p>{t.reportPrivacy}</p>
            <label>{t.reportKind}<select value={reportKind} onChange={(event) => setReportKind(event.target.value as ReportKind)}><option value="image">{t.imageReport}</option><option value="media">{t.mediaReport}</option></select></label>
            <label>{t.reportId}<input value={reportIdInput} onChange={(event) => setReportIdInput(event.target.value)} autoComplete="off" /></label>
            <label>{t.reportToken}<input value={reportTokenInput} onChange={(event) => setReportTokenInput(event.target.value)} autoComplete="off" type="password" /></label>
            <div className="action-row"><button className="text-button" disabled={reportLoading || !reportIdInput || !reportTokenInput} onClick={openPrivateReport}>{t.openReport}</button>{report && reportToken && <button className="text-button" disabled={reportLoading} onClick={deletePrivateReport}>{t.deleteReport}</button>}</div>
            {report && <div className="private-report-details">
              <strong>{report.status}</strong>
              {"image" in report ? <>
                <span>{t.imageReport}: {report.image.format} · {t.dimensions}: {report.image.width} × {report.image.height}px</span>
                <span>{provenanceMessage(report.provenance, t)}</span>
              </> : <>
                <span>{report.media_type.toUpperCase()} · {report.media.format_name || "—"}</span>
                <span>{mediaStatusMessage(report.media, t)}</span>
                {report.provenance && <span>{provenanceMessage(report.provenance, t)}</span>}
                <span>{t.mediaDuration}: {report.media.duration_seconds === null ? "—" : formatDuration(report.media.duration_seconds, language)}</span>
              </>}
              <span>{t.reportId}: {report.analysis_id}</span>
              <span>Expires: {new Date(report.expires_at).toLocaleString(language === "bn" ? "bn-BD" : "en-US")}</span>
              {reportToken && <><small>{t.reportSaved}</small><code className="private-token">{reportToken}</code><button className="text-button" onClick={() => navigator.clipboard.writeText(reportToken)}>{t.copyToken}</button><small>{t.reportTokenHint}</small></>}
            </div>}
            {reportNotice && <p role="status">{reportNotice}</p>}
          </div>
        </div>
      </section>

      <section className="notice-grid">
        <article className="notice-card caution">
          <span className="notice-icon">!</span>
          <div><h3>{language === "bn" ? "যা এই টুল বলতে পারে না" : "What this tool cannot tell you"}</h3><p>{file && getMediaKind(file) !== "image" ? t.mediaDisclaimer : t.disclaimer}</p></div>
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

function formatDuration(seconds: number, language: Language) {
  const total = Math.max(0, Math.round(seconds));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const remaining = total % 60;
  const values = hours > 0 ? [hours, minutes, remaining] : [minutes, remaining];
  return values.map((value) => new Intl.NumberFormat(language === "bn" ? "bn-BD" : "en-US", { minimumIntegerDigits: 2 }).format(value)).join(":");
}

function mediaStatusMessage(result: MediaInspection, t: typeof copy.bn) {
  if (result.status === "PROBE_UNAVAILABLE") return t.mediaUnavailable;
  if (result.status === "PROBE_TIMEOUT") return t.mediaTimeout;
  if (result.status === "PROBE_ERROR") return t.mediaError;
  return t.status;
}

function provenanceMessage(result: Provenance, t: typeof copy.bn) {
  if (result.status === "NO_CREDENTIALS_FOUND") return t.provenanceNone;
  if (result.status === "VERIFIER_UNAVAILABLE") return t.provenanceUnavailable;
  if (result.status === "VERIFICATION_ERROR") return t.provenanceError;
  if (result.status === "UNSUPPORTED_FORMAT") return t.provenanceUnsupported;
  if (result.validation_state === "Trusted") return t.stateTrusted;
  if (result.validation_state === "Valid") return t.stateValid;
  if (result.validation_state === "Invalid") return t.stateInvalid;
  return t.provenanceFound;
}

function Fact({ label, value }: { label: string; value: string }) {
  return <div className="fact-card"><span className="fact-label">{label}</span><strong>{value}</strong></div>;
}
