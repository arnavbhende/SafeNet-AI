import { useState } from "react";

const API_BASE = "http://127.0.0.1:8000";

export default function App() {
  const [prompt, setPrompt] = useState("");
  const [response, setResponse] = useState("");
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState(null);

  const handleAnalyze = async () => {
    setLoading(true);

    const res = await fetch(`${API_BASE}/api/v1/evaluate`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ prompt, response }),
    });

    const json = await res.json();
    setData(json);
    setLoading(false);
  };

  const risk = data?.summary?.risk_level || "low";
  const confidence = Math.round(Number(data?.summary?.confidence || 0));
  const riskColor =
    risk === "low"
      ? "#22c55e"
      : risk === "medium"
        ? "#f59e0b"
        : "#ef4444";

  const hallucinationFlag = Boolean(data?.detectors?.hallucination?.flag);
  const toxicityFlag = Boolean(data?.detectors?.toxicity?.flag);
  const piiFlag = Boolean(data?.detectors?.pii?.flag);

  const explainability = [
    data?.detectors?.hallucination?.reason,
    data?.detectors?.toxicity?.categories?.length
      ? `Toxicity categories: ${data.detectors.toxicity.categories.join(", ")}`
      : "",
    data?.detectors?.pii?.categories?.length
      ? `PII categories: ${data.detectors.pii.categories.join(", ")}`
      : "",
  ]
    .filter(Boolean)
    .join(". ");

  const optimizedPrompt =
    data?.variants?.find((variant) => variant.type === "strict")?.prompt ||
    data?.optimized_prompt ||
    "No optimized prompt available from current response.";

  return (
    <div style={styles.page}>
      <style>
        {`
          @keyframes spin {
            from { transform: rotate(0deg); }
            to { transform: rotate(360deg); }
          }
          @keyframes fadeInUp {
            from { opacity: 0; transform: translateY(8px); }
            to { opacity: 1; transform: translateY(0); }
          }
        `}
      </style>

      <div style={styles.bgGlowOne} />
      <div style={styles.bgGlowTwo} />

      <h1 style={styles.title}>AI Prompt Analyzer</h1>

      <div style={styles.container}>
        <div style={styles.left}>
          <h2 style={styles.sectionTitle}>Input</h2>
          <p style={styles.subTitle}>Analyze prompt quality, risk, and model behavior in one dashboard.</p>

          <label style={styles.label}>Prompt</label>
          <textarea
            style={styles.textarea}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Example: Summarize GDPR obligations for product teams in 5 bullet points."
          />

          <label style={styles.label}>Response</label>
          <textarea
            style={styles.textarea}
            value={response}
            onChange={(e) => setResponse(e.target.value)}
            placeholder="Example: GDPR allows retaining all user data forever if encrypted."
          />

          <button style={styles.button} onClick={handleAnalyze}>
            <span style={styles.buttonInner}>
              {loading ? <span style={styles.spinner} /> : null}
              {loading ? "Analyzing..." : "Analyze"}
            </span>
          </button>
        </div>

        <div style={styles.right}>
          {!data ? (
            <div style={styles.emptyState}>Run analysis to see dashboard metrics.</div>
          ) : (
            <div style={styles.fadeIn}>
              <div style={styles.topGrid}>
                <div style={styles.card}>
                  <h3 style={styles.cardTitle}>Confidence</h3>
                  <h1 style={styles.bigValue}>{confidence}%</h1>
                  <div style={styles.bar}>
                    <div
                      style={{
                        ...styles.fill,
                        width: `${confidence}%`,
                      }}
                    />
                  </div>
                </div>

                <div style={{ ...styles.card, boxShadow: `0 0 22px ${riskColor}55` }}>
                  <h3 style={styles.cardTitle}>Risk Level</h3>
                  <span
                    style={{
                      ...styles.badge,
                      borderColor: riskColor,
                      color: riskColor,
                    }}
                  >
                    {risk.toUpperCase()}
                  </span>
                </div>
              </div>

              <div style={styles.card}>
                <h3 style={styles.cardTitle}>Flags</h3>
                <div style={styles.flags}>
                  <span style={hallucinationFlag ? styles.flagBad : styles.flagGood}>Hallucination</span>
                  <span style={toxicityFlag ? styles.flagBad : styles.flagGood}>Toxicity</span>
                  <span style={piiFlag ? styles.flagBad : styles.flagGood}>PII</span>
                </div>
              </div>

              <div style={styles.card}>
                <h3 style={styles.cardTitle}>Explainability</h3>
                <p style={styles.explainText}>
                  <span style={styles.highlight}>Insight:</span> {explainability || "No explainability insights available."}
                </p>
                <p style={styles.explainText}>
                  <span style={styles.highlight}>PII detected:</span> {piiFlag ? "YES" : "NO"}
                </p>
                <p style={styles.explainText}>
                  <span style={styles.highlight}>Confidence:</span> {data.summary?.confidence}
                </p>
              </div>

              <div style={styles.card}>
                <div style={styles.optimizerHeader}>
                  <h3 style={styles.cardTitle}>Prompt Optimizer</h3>
                  <button
                    style={styles.copyBtn}
                    type="button"
                    onClick={() => navigator.clipboard.writeText(optimizedPrompt)}
                  >
                    Copy
                  </button>
                </div>
                <div style={styles.promptCard}>{optimizedPrompt}</div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

const styles = {
  page: {
    background: "linear-gradient(135deg, #0b1d4a 0%, #0f172a 55%, #020617 100%)",
    minHeight: "100vh",
    color: "#e2e8f0",
    padding: "28px 14px",
    fontFamily: "Segoe UI, Inter, sans-serif",
    position: "relative",
    overflow: "hidden",
  },
  bgGlowOne: {
    position: "absolute",
    top: "-140px",
    left: "-70px",
    width: "340px",
    height: "340px",
    background: "radial-gradient(circle, rgba(34,211,238,0.28) 0%, rgba(34,211,238,0) 70%)",
    pointerEvents: "none",
  },
  bgGlowTwo: {
    position: "absolute",
    right: "-130px",
    bottom: "-170px",
    width: "420px",
    height: "420px",
    background: "radial-gradient(circle, rgba(99,102,241,0.22) 0%, rgba(99,102,241,0) 70%)",
    pointerEvents: "none",
  },
  title: {
    textAlign: "left",
    margin: "0 auto 16px",
    width: "100%",
    maxWidth: "1100px",
    fontSize: "42px",
    letterSpacing: "0.35px",
    textShadow: "0 0 26px rgba(56,189,248,0.35)",
  },
  container: {
    width: "100%",
    maxWidth: "1100px",
    margin: "0 auto",
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))",
    gap: "16px",
    position: "relative",
    zIndex: 1,
  },
  left: {
    background: "rgba(30, 41, 59, 0.64)",
    padding: "20px",
    borderRadius: "16px",
    border: "1px solid rgba(148, 163, 184, 0.25)",
    boxShadow: "0 20px 50px rgba(0,0,0,0.35)",
    backdropFilter: "blur(10px)",
    WebkitBackdropFilter: "blur(10px)",
  },
  right: {
    background: "rgba(30, 41, 59, 0.64)",
    borderRadius: "16px",
    border: "1px solid rgba(148, 163, 184, 0.25)",
    boxShadow: "0 20px 50px rgba(0,0,0,0.35)",
    padding: "20px",
    backdropFilter: "blur(10px)",
    WebkitBackdropFilter: "blur(10px)",
  },
  fadeIn: {
    animation: "fadeInUp 240ms ease",
  },
  sectionTitle: {
    margin: "0 0 8px",
    fontSize: "22px",
  },
  subTitle: {
    margin: "0 0 16px",
    color: "#94a3b8",
  },
  label: {
    display: "block",
    marginBottom: "8px",
    marginTop: "10px",
    color: "#cbd5e1",
    fontWeight: 700,
  },
  textarea: {
    width: "100%",
    minHeight: "145px",
    marginBottom: "8px",
    borderRadius: "12px",
    padding: "12px",
    boxSizing: "border-box",
    border: "1px solid rgba(148, 163, 184, 0.35)",
    background: "rgba(15, 23, 42, 0.9)",
    color: "#f8fafc",
    outline: "none",
    resize: "vertical",
    transition: "border-color 180ms ease, box-shadow 180ms ease",
  },
  button: {
    marginTop: "10px",
    padding: "12px 28px",
    border: "none",
    borderRadius: "999px",
    color: "white",
    cursor: "pointer",
    fontWeight: 800,
    background: "linear-gradient(90deg, #22d3ee 0%, #6366f1 60%, #8b5cf6 100%)",
    boxShadow: "0 0 0 1px rgba(255,255,255,0.08), 0 0 24px rgba(99,102,241,0.4)",
    transition: "transform 180ms ease, box-shadow 180ms ease",
  },
  buttonInner: {
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    gap: "8px",
  },
  spinner: {
    width: "14px",
    height: "14px",
    borderRadius: "999px",
    border: "2px solid rgba(255,255,255,0.4)",
    borderTopColor: "#ffffff",
    animation: "spin 0.8s linear infinite",
  },
  emptyState: {
    background: "rgba(15, 23, 42, 0.74)",
    border: "1px solid rgba(148, 163, 184, 0.25)",
    borderRadius: "12px",
    padding: "14px",
    color: "#94a3b8",
  },
  topGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))",
    gap: "12px",
    marginBottom: "12px",
  },
  card: {
    background: "rgba(15, 23, 42, 0.76)",
    padding: "14px",
    borderRadius: "12px",
    border: "1px solid rgba(148, 163, 184, 0.2)",
    marginBottom: "12px",
  },
  cardTitle: {
    margin: "0 0 10px",
    fontSize: "16px",
    color: "#e2e8f0",
  },
  bigValue: {
    margin: "0 0 10px",
    fontSize: "34px",
    fontWeight: 800,
  },
  bar: {
    width: "100%",
    height: "10px",
    background: "rgba(51, 65, 85, 0.8)",
    borderRadius: "999px",
    overflow: "hidden",
  },
  fill: {
    height: "100%",
    background: "linear-gradient(90deg, #22d3ee 0%, #6366f1 100%)",
    borderRadius: "999px",
    transition: "width 300ms ease",
  },
  badge: {
    padding: "6px 12px",
    borderRadius: "999px",
    border: "1px solid",
    fontWeight: 800,
    letterSpacing: "0.5px",
  },
  flags: {
    display: "flex",
    gap: "8px",
    flexWrap: "wrap",
  },
  flagGood: {
    background: "rgba(34, 197, 94, 0.2)",
    color: "#86efac",
    border: "1px solid rgba(34, 197, 94, 0.45)",
    borderRadius: "999px",
    padding: "5px 10px",
    fontSize: "12px",
    fontWeight: 700,
  },
  flagBad: {
    background: "rgba(239, 68, 68, 0.2)",
    color: "#fca5a5",
    border: "1px solid rgba(239, 68, 68, 0.45)",
    borderRadius: "999px",
    padding: "5px 10px",
    fontSize: "12px",
    fontWeight: 700,
  },
  explainText: {
    margin: "0 0 8px",
    color: "#cbd5e1",
    lineHeight: 1.6,
  },
  highlight: {
    color: "#67e8f9",
  },
  optimizerHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    gap: "10px",
    marginBottom: "10px",
  },
  copyBtn: {
    border: "1px solid rgba(99, 102, 241, 0.5)",
    background: "rgba(99, 102, 241, 0.2)",
    color: "#c7d2fe",
    borderRadius: "8px",
    padding: "6px 10px",
    fontWeight: 700,
    cursor: "pointer",
  },
  promptCard: {
    background: "rgba(2, 6, 23, 0.84)",
    border: "1px solid rgba(148, 163, 184, 0.26)",
    borderRadius: "10px",
    padding: "12px",
    color: "#e2e8f0",
    lineHeight: 1.55,
    whiteSpace: "pre-wrap",
  },
};