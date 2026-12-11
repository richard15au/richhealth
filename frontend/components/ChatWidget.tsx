"use client";

import { usePathname } from "next/navigation";
import { useRef, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const STARTERS = [
  "Find a dermatologist this week",
  "Do I need to fast for a blood test?",
  "Explain my lab report",
];

type Msg = { role: "user" | "assistant"; text: string; sources?: string[]; emergency?: boolean };

export default function ChatWidget() {
  const pathname = usePathname();
  const patientId = pathname.match(/^\/patients\/([^/]+)/)?.[1];
  const [open, setOpen] = useState(false);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const sessionId = useRef<number | null>(null);
  const bottom = useRef<HTMLDivElement>(null);

  const patch = (fn: (m: Msg) => Msg) =>
    setMsgs((all) => all.map((m, i) => (i === all.length - 1 ? fn(m) : m)));

  async function send(text: string) {
    if (!text.trim() || busy) return;
    setInput("");
    setBusy(true);
    setMsgs((m) => [...m, { role: "user", text }, { role: "assistant", text: "" }]);
    try {
      const res = await fetch(`${API}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: text,
          session_id: sessionId.current,
          patient_id: patientId ? Number(patientId) : null,
        }),
      });
      const reader = res.body!.getReader();
      const dec = new TextDecoder();
      let buf = "";
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const events = buf.split("\n\n");
        buf = events.pop() || "";
        for (const ev of events) {
          if (!ev.startsWith("data: ")) continue;
          const d = JSON.parse(ev.slice(6));
          if (d.type === "text") patch((m) => ({ ...m, text: m.text + d.text }));
          else if (d.type === "emergency") patch((m) => ({ ...m, emergency: true }));
          else if (d.type === "sources") patch((m) => ({ ...m, sources: d.sources }));
          else if (d.type === "error") patch((m) => ({ ...m, text: d.text }));
          else if (d.type === "done") sessionId.current = d.session_id;
        }
        bottom.current?.scrollIntoView();
      }
    } catch {
      patch((m) => ({ ...m, text: "Can't reach the RichHealth assistant right now." }));
    }
    setBusy(false);
  }

  return (
    <div className="fixed bottom-5 right-5 z-50">
      {open && (
        <div className="mb-3 flex h-[480px] w-[360px] flex-col overflow-hidden rounded-2xl border border-dark-500 bg-dark-300 shadow-xl">
          <div className="flex items-center justify-between bg-green-500 px-4 py-3 text-white">
            <b>RichHealth Assistant</b>
            <button onClick={() => setOpen(false)} aria-label="Close">✕</button>
          </div>
          <p className="px-3 pt-2 text-12-regular text-dark-600">
            I can explain terms, share clinic prep info, and help book appointments—not diagnose or prescribe.
          </p>
          <div className="flex-1 space-y-2 overflow-y-auto p-3 text-14-regular">
            {msgs.length === 0 &&
              STARTERS.map((s) => (
                <button key={s} onClick={() => send(s)} className="block w-full rounded-lg border border-dark-500 p-2 text-left hover:bg-dark-400">
                  {s}
                </button>
              ))}
            {msgs.map((m, i) => (
              <div key={i} className={m.role === "user" ? "text-right" : ""}>
                <span
                  className={`inline-block max-w-[90%] whitespace-pre-wrap rounded-xl px-3 py-2 text-left ${
                    m.emergency ? "bg-red-700 text-white" : m.role === "user" ? "bg-green-500 text-white" : "bg-dark-400"
                  }`}
                >
                  {m.text || (busy && i === msgs.length - 1 ? "…" : "")}
                </span>
                {m.sources && <p className="mt-1 text-12-regular text-dark-600">Sources: {m.sources.join(", ")}</p>}
              </div>
            ))}
            <div ref={bottom} />
          </div>
          <form
            className="flex gap-2 border-t border-dark-500 p-2"
            onSubmit={(e) => {
              e.preventDefault();
              send(input);
            }}
          >
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a question…"
              className="flex-1 rounded-lg bg-dark-400 px-3 py-2 outline-none"
            />
            <button disabled={busy} className="rounded-lg bg-green-500 px-3 text-white disabled:opacity-50">Send</button>
          </form>
        </div>
      )}
      <button onClick={() => setOpen(!open)} className="ml-auto flex size-14 items-center justify-center rounded-full bg-green-500 text-2xl text-white shadow-lg" aria-label="Open assistant">
        💬
      </button>
    </div>
  );
}
