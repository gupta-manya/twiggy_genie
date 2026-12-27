
import { useState, useRef, useEffect } from "react";
import "./App.css";

const suggestions = [
  "Find vegetarian food under ₹500",
  "Show South Indian restaurants in Bengaluru",
  "Show my cart",
  "Preview my order"
];

function App() {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "Hey there! 👋 I'm Twiggy Genie, your AI food ordering assistant. Tell me what you're craving, and I'll help you find the perfect meal!"
    }
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function sendMessage(text = input) {
    const message = text.trim();
    if (!message || loading) return;

    setMessages((prev) => [...prev, { role: "user", content: message }]);
    setInput("");
    setLoading(true);

    try {
      const history = messages.map((item) => ({
        role: item.role,
        content: item.content
      }));

      const response = await fetch("http://127.0.0.1:8001/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, history })
      });

      if (!response.ok) {
        throw new Error(`Server error: ${response.status}`);
      }

      const data = await response.json();

      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.reply || "I couldn't process that. Please try again." }
      ]);
    } catch (error) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            "I couldn't connect to the Twiggy Genie backend. Please make sure the chat server is running and try again."
        }
      ]);
      console.error(error);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">🍜</div>
          <div>
            <h2>Twiggy Genie</h2>
            <span>AI food companion</span>
          </div>
        </div>

        <button className="new-chat" onClick={() => setMessages([
          {
            role: "assistant",
            content: "Hey there! 👋 I'm Twiggy Genie. What would you like to eat today?"
          }
        ])}>
          + New conversation
        </button>

        <div className="sidebar-label">YOUR FOOD ASSISTANT</div>
        <div className="sidebar-item">✦ Discover restaurants</div>
        <div className="sidebar-item">🛒 Manage your cart</div>
        <div className="sidebar-item">📦 Order preview</div>

        <div className="sidebar-bottom">
          <div className="status-dot" />
          Ready to serve
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <h3>Your personal food genie</h3>
            <p>Discover. Choose. Order.</p>
          </div>
          <div className="online"><span /> AI ONLINE</div>
        </header>

        <section className="chat-area">
          <div className="welcome">
            <div className="welcome-icon">🥗</div>
            <h1>What's cooking today?</h1>
            <p>Cravings, budgets, dietary needs — just tell me what you want.</p>
          </div>

          <div className="messages">
            {messages.map((msg, index) => (
              <div className={`message-row ${msg.role}`} key={index}>
                {msg.role === "assistant" && <div className="avatar">🍜</div>}
                <div className="message-bubble">{msg.content}</div>
                {msg.role === "user" && <div className="user-avatar">You</div>}
              </div>
            ))}

            {loading && (
              <div className="message-row assistant">
                <div className="avatar">🍜</div>
                <div className="message-bubble typing">Twiggy is thinking...</div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          <div className="composer-section">
            <div className="suggestions">
              {suggestions.map((item) => (
                <button key={item} onClick={() => sendMessage(item)} disabled={loading}>
                  {item}
                </button>
              ))}
            </div>

            <form
              className="composer"
              onSubmit={(e) => {
                e.preventDefault();
                sendMessage();
              }}
            >
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Tell Twiggy what you're craving..."
                disabled={loading}
              />
              <button type="submit" disabled={loading || !input.trim()}>
                ➤
              </button>
            </form>
            <p className="disclaimer">
              Twiggy Genie can make mistakes. Review your order before confirming.
            </p>
          </div>
        </section>
      </main>
    </div>
  );
}

export default App;
