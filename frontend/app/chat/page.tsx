"use client";

import { useEffect, useRef, useState } from "react";
import { Citation, sendChat } from "@/lib/api";

interface UserMsg {
  role: "user";
  text: string;
}
interface BotMsg {
  role: "bot";
  answer: string;
  citations: Citation[];
}
type Msg = UserMsg | BotMsg;

export default function ChatPage() {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const logRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    logRef.current?.scrollTo({
      top: logRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages, sending]);

  async function handleSend(e: React.FormEvent) {
    e.preventDefault();
    const message = input.trim();
    if (!message || sending) return;

    setMessages((m) => [...m, { role: "user", text: message }]);
    setInput("");
    setSending(true);
    setError(null);

    try {
      const res = await sendChat(message);
      setMessages((m) => [
        ...m,
        { role: "bot", answer: res.answer, citations: res.citations ?? [] },
      ]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong.");
    } finally {
      setSending(false);
    }
  }

  return (
    <>
      <h1 className="page-title">Chat</h1>
      <p className="page-sub">
        Ask a question. Answers are grounded in your uploaded documents and come
        with citations you can verify.
      </p>

      <div className="chat-log" ref={logRef}>
        {messages.length === 0 && (
          <p className="empty">
            No messages yet — ask something about your documents to begin.
          </p>
        )}

        {messages.map((m, i) =>
          m.role === "user" ? (
            <div key={i} className="msg user">
              {m.text}
            </div>
          ) : (
            <div key={i} className="msg bot">
              <span className="grounded-badge">Grounded answer</span>
              <p className="answer-text">{m.answer}</p>

              {m.citations.length > 0 && (
                <div className="citations">
                  <h4>Citations</h4>
                  {m.citations.map((c, j) => (
                    <div key={j} className="citation">
                      <div className="cite-head">
                        {c.source_file}
                        {c.section ? (
                          <span className="section"> · {c.section}</span>
                        ) : null}
                      </div>
                      <p className="snippet">{c.snippet}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )
        )}

        {sending && <p className="typing">SamDocs is thinking…</p>}
      </div>

      {error && (
        <div className="status err" role="alert">
          {error}
        </div>
      )}

      <form onSubmit={handleSend} className="field-row">
        <input
          className="text-input"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about your documents…"
          aria-label="Chat message"
          disabled={sending}
        />
        <button className="btn" type="submit" disabled={sending || !input.trim()}>
          {sending ? "Sending…" : "Send"}
        </button>
      </form>
    </>
  );
}
